# 第 2 章 Aggregate function 與 GROUP BY

> Aggregate function 把很多列算成一個值，除了 `COUNT(*)`，都會**跳過 `NULL`**。`GROUP BY` 把列分組，每組壓成**一列**；`WHERE` 在分組**前**篩列，`HAVING` 在分組**後**篩組。記住**執行順序**，就知道每個 clause 能用什麼。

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

## 2.1 `COUNT(*)`、`COUNT(欄位)`、`COUNT(DISTINCT)`

**`COUNT(*)` 算列數；`COUNT(欄位)` 只算那一欄不是 `NULL` 的列；`COUNT(DISTINCT 欄位)` 算有幾個不同的值，一樣不算 `NULL`。`SUM`、`AVG`、`MAX`、`MIN` 也都會跳過 `NULL`。**

全公司的人數、有薪水資料的人數、員工分布在幾個部門：

```sql
SELECT COUNT(*) AS all_rows,
       COUNT(salary) AS has_salary,
       COUNT(DISTINCT dept_id) AS depts
FROM employees;
```

<!-- output -->
| all_rows | has_salary | depts |
|---|---|---|
| 13 | 12 | 4 |

（1 列）
<!-- /output -->

Henry 的薪水是 `NULL`，`COUNT(salary)` 不算他；Mike 沒有部門，`COUNT(DISTINCT dept_id)` 也不算他。`COUNT(1)` 和 `COUNT(*)` 結果一樣，都是算列數。

`AVG` 的分母也不算 `NULL`：Data 的平均薪水是 (110000 + 125000) / 2 = 117500，Henry 不算在內。

## 2.2 `GROUP BY` 之後，`SELECT` 只能放分組欄位和 aggregate function

**`GROUP BY` 把分組欄位相同的列放成一組，每組只產生一列。所以 `SELECT` 只能放分組欄位，和 `COUNT`、`SUM`、`AVG`、`MAX`、`MIN` 這些 aggregate function。**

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

最常見的錯：想順便列出最高薪的是誰，寫成 `SELECT dept_id, name, MAX(salary) FROM employees GROUP BY dept_id`。一組有好幾個人，不知道 `name` 要顯示誰，所以會報錯：`column "employees.name" must appear in the GROUP BY clause or be used in an aggregate function`。要列出每組最高的是誰，用 [7.3 的 `RANK()`](07-window-functions.md#73-每組前-n-名)。

## 2.3 `WHERE` 篩列，`HAVING` 篩組

**`WHERE` 在分組前篩列，決定哪些列參加計算；`HAVING` 在分組後篩組，可以用 aggregate function 當條件。**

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

最常見的錯：把 aggregate function 的條件寫在 `WHERE`：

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

## 2.4 執行順序

**SQL 從 `SELECT` 開始寫，但執行的順序是 FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT。每一步只看得到前面步驟的結果。**

| 執行順序 | Clause | 說明 |
|:---:|---|---|
| 1 | `FROM` / `JOIN` | 決定資料從哪來 |
| 2 | `WHERE` | 還沒分組、還沒算出 alias：不能用 aggregate function，也不能用 `SELECT` 的 alias |
| 3 | `GROUP BY` | 分組 |
| 4 | `HAVING` | 已經分組，可以用 aggregate function |
| 5 | `SELECT` | 這時才算出 alias |
| 6 | `ORDER BY` | 可以用 `SELECT` 的 alias |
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

`ORDER BY` 在 `SELECT` 之後，所以能用 alias `total_salary`。

最常見的錯：在 `WHERE` 用 `SELECT` 的 alias，例如 `SELECT name, salary * 12 AS annual FROM employees WHERE annual > 1400000`，會報錯：`column "annual" does not exist`。改法是在 `WHERE` 把 expression 再寫一次：`WHERE salary * 12 > 1400000`。
