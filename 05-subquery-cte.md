# 第 5 章 Subquery 與 CTE

> Subquery 是**先算出一個中間結果，再拿來用**；CTE（`WITH`）是幫 subquery 取名字，讓查詢由上往下、一步一步讀。只是要篩選時用 `IN` / `EXISTS`，不要用 JOIN。

本章的範例查這三張表，用到的欄位如下：

```sql
SELECT emp_id, name, dept_id, salary FROM employees;
```

<!-- output -->
| emp_id | name | dept_id | salary |
|---|---|---|---|
| 1 | Alice Chen | 1 | 150000 |
| 2 | Bob Lin | 1 | 120000 |
| 3 | Carol Wu | 1 | 120000 |
| 4 | David Lee | 1 | 95000 |
| 5 | Frank Huang | 2 | 110000 |
| 6 | Grace Liu | 2 | 125000 |
| 7 | Henry Tsai | 2 | NULL |
| 8 | Ivy Chang | 3 | 90000 |
| 9 | Jack Wang | 3 | 90000 |
| 10 | Kevin Yang | 3 | 70000 |
| 11 | Lily Hsu | 4 | 75000 |
| 12 | Mike Kuo | NULL | 60000 |
| 13 | Kevin Yang | 3 | 70000 |

（13 列）
<!-- /output -->

```sql
SELECT dept_id, dept_name FROM departments;
```

<!-- output -->
| dept_id | dept_name |
|---|---|
| 1 | Engineering |
| 2 | Data |
| 3 | Sales |
| 4 | HR |
| 5 | Legal |

（5 列）
<!-- /output -->

```sql
SELECT project_name, dept_id FROM projects;
```

<!-- output -->
| project_name | dept_id |
|---|---|
| Search Revamp | 1 |
| Mobile App | 1 |
| Churn Model | 2 |
| RAG Chatbot | 2 |
| Q4 Campaign | 3 |

（5 列）
<!-- /output -->

## 5.1 先算出一個值再比

**`WHERE` 不能直接寫 `salary > AVG(salary)`，因為 `WHERE` 執行時還沒算 aggregate function。用 subquery 先把平均算成一個值，再拿每個人和它比。**

薪水高於全公司平均的員工：

```sql
SELECT name, salary
FROM employees
WHERE salary > (SELECT AVG(salary) FROM employees);
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Bob Lin | 120000 |
| Carol Wu | 120000 |
| Frank Huang | 110000 |
| Grace Liu | 125000 |

（5 列）
<!-- /output -->

最常見的錯：subquery 回傳了不只一列。例如想找「比 Data 部門每個人都高」的人，寫成 `WHERE salary > (SELECT salary FROM employees WHERE dept_id = 2)`，會報錯：`more than one row returned by a subquery used as an expression`。拿一個值去和好幾個值比，要先想清楚是比哪一個：比每個人都高，就和最大值比，`(SELECT MAX(salary) FROM employees WHERE dept_id = 2)`，結果只有 Alice。

## 5.2 `IN` 和 `EXISTS`

**`IN` 看值在不在 subquery 回傳的清單裡；`EXISTS` 看 subquery 有沒有回傳任何一列，所以習慣寫 `SELECT 1`。**

至少有一個專案的部門，兩種寫法結果一樣：

```sql
SELECT dept_name
FROM departments
WHERE dept_id IN (SELECT dept_id FROM projects);
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |
| Sales |

（3 列）
<!-- /output -->

```sql
SELECT d.dept_name
FROM departments d
WHERE EXISTS (SELECT 1 FROM projects p WHERE p.dept_id = d.dept_id);
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |
| Sales |

（3 列）
<!-- /output -->

否定版要找「沒有」的資料時，用 `NOT EXISTS`，不要用 `NOT IN`，原因見 [4.4](04-null.md#44-not-in-遇到-null一列都選不到)。

最常見的錯：用 JOIN 來篩選。一個部門有幾個專案，就會出現幾次：

```sql
SELECT d.dept_name
FROM departments d
JOIN projects p ON p.dept_id = d.dept_id;
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Engineering |
| Data |
| Data |
| Sales |

（5 列）
<!-- /output -->

只是要篩選、結果不需要另一張表的欄位時，用 `IN` 或 `EXISTS`，每個部門最多出現一次。

## 5.3 Correlated subquery

**Subquery 裡引用了外層的欄位，就是 correlated subquery：外層的每一列，都用自己的值算一次 subquery。內外層要各取 alias。**

薪水高於**自己部門**平均的員工：

```sql
SELECT e.name, e.dept_id, e.salary
FROM employees e
WHERE e.salary > (
    SELECT AVG(e2.salary)
    FROM employees e2
    WHERE e2.dept_id = e.dept_id
);
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Alice Chen | 1 | 150000 |
| Grace Liu | 2 | 125000 |
| Ivy Chang | 3 | 90000 |
| Jack Wang | 3 | 90000 |

（4 列）
<!-- /output -->

`e2.dept_id = e.dept_id` 用的是外層這個員工的部門，所以 Alice 和 Engineering 的平均比，Ivy 和 Sales 的平均比。

最常見的錯：內外層沒取 alias。不會報錯，但結果不對：

```sql
SELECT name, dept_id, salary
FROM employees
WHERE salary > (
    SELECT AVG(salary)
    FROM employees
    WHERE dept_id = dept_id
);
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Alice Chen | 1 | 150000 |
| Bob Lin | 1 | 120000 |
| Carol Wu | 1 | 120000 |
| Frank Huang | 2 | 110000 |
| Grace Liu | 2 | 125000 |

（5 列）
<!-- /output -->

Subquery 裡的 `dept_id = dept_id` 兩邊都被當成內層的欄位，變成「自己等於自己」，等於沒有條件，比的是全公司平均。Ivy、Jack 不見了，結果和 5.1 一樣。

## 5.4 CTE：幫 subquery 取名字

**`WITH 名字 AS (subquery)` 先幫 subquery 取名字，後面就能像一張表一樣使用，還能用好幾次。查詢由上往下讀，一段是一個步驟。**

人數最多的部門（同樣多的都要列）要用兩次「每個部門的人數」：一次拿來篩選，一次拿來算最大值。用 `FROM` 裡的 subquery，同一段要寫兩次：

```sql
SELECT dept_id, headcount
FROM (SELECT dept_id, COUNT(*) AS headcount FROM employees GROUP BY dept_id) t
WHERE headcount = (
    SELECT MAX(headcount)
    FROM (SELECT dept_id, COUNT(*) AS headcount FROM employees GROUP BY dept_id) t2
);
```

<!-- output -->
| dept_id | headcount |
|---|---|
| 1 | 4 |
| 3 | 4 |

（2 列）
<!-- /output -->

用 CTE，先取名 `dept_count`，後面直接用兩次：

```sql
WITH dept_count AS (
    SELECT dept_id, COUNT(*) AS headcount
    FROM employees
    GROUP BY dept_id
)
SELECT dept_id, headcount
FROM dept_count
WHERE headcount = (SELECT MAX(headcount) FROM dept_count);
```

<!-- output -->
| dept_id | headcount |
|---|---|
| 1 | 4 |
| 3 | 4 |

（2 列）
<!-- /output -->

結果一樣，但 CTE 版本先講「每個部門幾個人」，再講「挑出最多的」，由上往下讀就懂；要改人數的算法，也只要改一個地方。
