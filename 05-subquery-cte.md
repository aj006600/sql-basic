# 第 5 章 Subquery 與 CTE

> Subquery 是**先算出一個中間結果，再拿來用**；CTE（`WITH`）是幫 subquery 取名字，讓查詢由上往下、一步一步讀。找「沒有」的資料用 `NOT EXISTS`；one-to-many 的 JOIN 要**先 aggregate 再 JOIN**。

本章的範例查這三張表，用到的欄位如下：

```sql
SELECT emp_id, name, dept_id, manager_id, salary FROM employees;
```

<!-- output -->
| emp_id | name | dept_id | manager_id | salary |
|---|---|---|---|---|
| 1 | Alice Chen | 1 | NULL | 150000 |
| 2 | Bob Lin | 1 | 1 | 120000 |
| 3 | Carol Wu | 1 | 2 | 120000 |
| 4 | David Lee | 1 | 2 | 95000 |
| 5 | Frank Huang | 2 | 1 | 110000 |
| 6 | Grace Liu | 2 | 5 | 125000 |
| 7 | Henry Tsai | 2 | 5 | NULL |
| 8 | Ivy Chang | 3 | 1 | 90000 |
| 9 | Jack Wang | 3 | 8 | 90000 |
| 10 | Kevin Yang | 3 | 8 | 70000 |
| 11 | Lily Hsu | 4 | 1 | 75000 |
| 12 | Mike Kuo | NULL | 2 | 60000 |
| 13 | Kevin Yang | 3 | 8 | 70000 |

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
SELECT project_name, dept_id, budget FROM projects;
```

<!-- output -->
| project_name | dept_id | budget |
|---|---|---|
| Search Revamp | 1 | 500000 |
| Mobile App | 1 | 300000 |
| Churn Model | 2 | 200000 |
| RAG Chatbot | 2 | 350000 |
| Q4 Campaign | 3 | 150000 |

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

## 5.2 Correlated subquery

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

## 5.3 `IN` 和 `EXISTS`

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

`EXISTS` 的 subquery 用到了外層的 `d.dept_id`，就是 5.2 的 correlated subquery。

最常見的錯：找「沒有」的資料時用 `NOT IN`，而 subquery 的結果裡有 `NULL`。例如從沒擔任主管的員工：

```sql
SELECT name
FROM employees
WHERE emp_id NOT IN (SELECT manager_id FROM employees);
```

<!-- output -->
| name |
|---|

（0 列）
<!-- /output -->

一列都選不到。Alice 沒有主管，subquery 的結果裡有她的 `NULL`。`x NOT IN (1, 2, NULL)` 等於 `x <> 1 AND x <> 2 AND x <> NULL`，和 `NULL` 比較永遠是「不知道」（[4.1](04-null.md#41-判斷-null-要用-is-null)），整個條件不可能成立。

改法：用 `NOT EXISTS`，它只看有沒有配對的列，不受 `NULL` 影響：

```sql
SELECT e.name
FROM employees e
WHERE NOT EXISTS (SELECT 1 FROM employees m WHERE m.manager_id = e.emp_id);
```

<!-- output -->
| name |
|---|
| Carol Wu |
| David Lee |
| Grace Liu |
| Henry Tsai |
| Jack Wang |
| Kevin Yang |
| Lily Hsu |
| Mike Kuo |
| Kevin Yang |

（9 列）
<!-- /output -->

另一種改法是在 subquery 裡排除 `NULL`：`SELECT manager_id FROM employees WHERE manager_id IS NOT NULL`。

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

## 5.5 One-to-many JOIN：先 aggregate 再 JOIN

**One-to-many JOIN 時，one 那邊的每一列會複製成 many 那邊的筆數；同時接兩個 one-to-many，筆數會相乘，之後的 `COUNT`、`SUM` 就算多了。改法是先各自 aggregate，再 JOIN。**

每個部門的人數和專案總預算，直接把員工和專案都接上部門：

```sql
SELECT d.dept_name, COUNT(*) AS headcount, SUM(p.budget) AS total_budget
FROM departments d
JOIN employees e ON e.dept_id = d.dept_id
JOIN projects p ON p.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount | total_budget |
|---|---|---|
| Engineering | 8 | 3200000 |
| Data | 6 | 1650000 |
| Sales | 4 | 600000 |

（3 列）
<!-- /output -->

Engineering 實際上是 4 個人、2 個專案、總預算 800000，但每個人都配上 2 個專案，變成 4 × 2 = 8 列：人數變成 8，預算被加了 4 次。

改法：用 CTE 先把員工、專案各自 aggregate 成「一個部門一列」，再 JOIN。多個 CTE 用逗號接起來：

```sql
WITH dept_count AS (
    SELECT dept_id, COUNT(*) AS headcount
    FROM employees
    GROUP BY dept_id
),
dept_budget AS (
    SELECT dept_id, SUM(budget) AS total_budget
    FROM projects
    GROUP BY dept_id
)
SELECT d.dept_name, c.headcount, b.total_budget
FROM departments d
JOIN dept_count c ON c.dept_id = d.dept_id
JOIN dept_budget b ON b.dept_id = d.dept_id
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount | total_budget |
|---|---|---|
| Engineering | 4 | 800000 |
| Data | 3 | 550000 |
| Sales | 4 | 150000 |

（3 列）
<!-- /output -->
