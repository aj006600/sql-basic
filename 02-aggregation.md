# 第 2 章 聚合與分組

> `GROUP BY` 把列分組，每組壓成**一列**；`WHERE` 在分組**前**篩列，`HAVING` 在分組**後**篩組。記住**執行順序**，就知道每個子句能用什麼。

本章的範例都查 `employees` 這張表，用到的欄位如下：

```sql
SELECT emp_id, name, email, dept_id, salary FROM employees;
```

<!-- output -->
| emp_id | name | email | dept_id | salary |
|---|---|---|---|---|
| 1 | Alice Chen | alice.chen@corp.com | 1 | 150000 |
| 2 | Bob Lin | bob.lin@corp.com | 1 | 120000 |
| 3 | Carol Wu | carol.wu@corp.com | 1 | 120000 |
| 4 | David Lee | david.lee@corp.com | 1 | 95000 |
| 5 | Frank Huang | frank.huang@corp.com | 2 | 110000 |
| 6 | Grace Liu | grace.liu@corp.com | 2 | 125000 |
| 7 | Henry Tsai | henry.tsai@corp.com | 2 | NULL |
| 8 | Ivy Chang | ivy.chang@corp.com | 3 | 90000 |
| 9 | Jack Wang | jack.wang@corp.com | 3 | 90000 |
| 10 | Kevin Yang | kevin.yang@corp.com | 3 | 70000 |
| 11 | Lily Hsu | lily.hsu@corp.com | 4 | 75000 |
| 12 | Mike Kuo | mike.kuo@corp.com | NULL | 60000 |
| 13 | Kevin Yang | kevin.yang@corp.com | 3 | 70000 |

（13 列）
<!-- /output -->

## 2.1 `GROUP BY` 之後，`SELECT` 只能放分組欄位和聚合函式

**`GROUP BY` 把分組欄位相同的列放成一組，每組只產生一列。所以 `SELECT` 只能放分組欄位，和 `COUNT`、`SUM`、`AVG`、`MAX`、`MIN` 這些聚合函式。**

每個部門的人數和最高薪：

```sql
SELECT dept_id, COUNT(*) AS headcount, MAX(salary) AS highest
FROM employees
GROUP BY dept_id;
```

<!-- output -->
| dept_id | headcount | highest |
|---|---|---|
| NULL | 1 | 60000 |
| 1 | 4 | 150000 |
| 2 | 3 | 125000 |
| 3 | 4 | 90000 |
| 4 | 1 | 75000 |

（5 列）
<!-- /output -->

沒有部門的 Mike 自成一組（`dept_id` 是 `NULL`）。

最常見的錯：想順便列出最高薪的是誰，在 `SELECT` 加了 `name`：

```sql
SELECT dept_id, name, MAX(salary) AS highest
FROM employees
GROUP BY dept_id;
```

<!-- output -->
| dept_id | name | highest |
|---|---|---|
| NULL | Mike Kuo | 60000 |
| 1 | Alice Chen | 150000 |
| 2 | Grace Liu | 125000 |
| 3 | Ivy Chang | 90000 |
| 4 | Lily Hsu | 75000 |

（5 列）
<!-- /output -->

SQLite 能跑，`name` 取自最高薪的那一列，但 Sales 的 Ivy 和 Jack 同樣是 90000，只會出現一個。一組有好幾個人，`name` 要顯示誰沒有定義，所以 PostgreSQL、MySQL 都直接報錯，PostgreSQL 的訊息是 `column "employees.name" must appear in the GROUP BY clause or be used in an aggregate function`。要列出每組最高的是誰，用第 7 章的 `RANK()`。

## 2.2 `WHERE` 篩列，`HAVING` 篩組

**`WHERE` 在分組前篩列，決定哪些列參加計算；`HAVING` 在分組後篩組，可以用聚合函式當條件。**

找出重複的 email（同一個人被匯入了兩次）：

```sql
SELECT email, COUNT(*) AS n
FROM employees
GROUP BY email
HAVING COUNT(*) > 1;
```

<!-- output -->
| email | n |
|---|---|
| kevin.yang@corp.com | 2 |

（1 列）
<!-- /output -->

最常見的錯：把聚合條件寫在 `WHERE`：

<!-- verify: error -->

```sql
SELECT email, COUNT(*) AS n
FROM employees
WHERE COUNT(*) > 1
GROUP BY email;
```

<!-- output -->
```text
Error: misuse of aggregate: COUNT()
```
<!-- /output -->

`WHERE` 執行時還沒分組，還沒有「每組幾列」可以算。

## 2.3 執行順序

**SQL 從 `SELECT` 開始寫，但執行的順序是 FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT。每一步只看得到前面步驟的結果。**

| 執行順序 | 子句 | 說明 |
|:---:|---|---|
| 1 | `FROM` / `JOIN` | 決定資料從哪來 |
| 2 | `WHERE` | 還沒分組、還沒算出別名：不能用聚合函式，也不能用 `SELECT` 的別名 |
| 3 | `GROUP BY` | 分組 |
| 4 | `HAVING` | 已經分組，可以用聚合函式 |
| 5 | `SELECT` | 這時才算出別名 |
| 6 | `ORDER BY` | 可以用 `SELECT` 的別名 |
| 7 | `LIMIT` | 排好序才取前 n 列 |

每個部門的薪水總額，由高到低：

```sql
SELECT dept_id, SUM(salary) AS total_salary
FROM employees
GROUP BY dept_id
ORDER BY total_salary DESC;
```

<!-- output -->
| dept_id | total_salary |
|---|---|
| 1 | 485000 |
| 3 | 320000 |
| 2 | 235000 |
| 4 | 75000 |
| NULL | 60000 |

（5 列）
<!-- /output -->

`ORDER BY` 在 `SELECT` 之後，所以能用別名 `total_salary`。

最常見的錯：在 `WHERE` 用 `SELECT` 的別名，例如 `SELECT name, salary * 12 AS annual FROM employees WHERE annual > 1400000`。PostgreSQL、MySQL 都會報錯，PostgreSQL 的訊息是 `column "annual" does not exist`；SQLite 是例外，能跑，所以在 SQLite 練習時不會發現。改法是在 `WHERE` 把運算式再寫一次：`WHERE salary * 12 > 1400000`。
