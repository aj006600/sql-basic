# 第 7 章 Window function

> Window function 像 `GROUP BY` 一樣看一群列來計算，但**不會把列壓成一列**：每一列都留著，旁邊多一欄結果。排名、每組前 N 名都靠它。

本章的範例都查 `employees` 這張表，用到的欄位如下：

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

## 7.1 Window function 是什麼

**`function() OVER (PARTITION BY 分組欄位)` 對每一組計算，但每一列都保留，結果放在旁邊多出來的一欄。**

**為什麼要用**：想在每個人旁邊放上自己部門的平均薪水，拿來比較。`GROUP BY` 做不到，一個部門只剩一列，名字不見了：

```sql
SELECT dept_id, AVG(salary) AS dept_avg
FROM employees
WHERE dept_id IN (1, 2)
GROUP BY dept_id;
```

<!-- output -->
| dept_id | dept_avg |
|---|---|
| 1 | 121250.0 |
| 2 | 117500.0 |

（2 列）
<!-- /output -->

Window function 保留每個人，旁邊多一欄部門平均：

```sql
SELECT name, dept_id, salary,
       AVG(salary) OVER (PARTITION BY dept_id) AS dept_avg
FROM employees
WHERE dept_id IN (1, 2);
```

<!-- output -->
| name | dept_id | salary | dept_avg |
|---|---|---|---|
| Alice Chen | 1 | 150000 | 121250.0 |
| Bob Lin | 1 | 120000 | 121250.0 |
| Carol Wu | 1 | 120000 | 121250.0 |
| David Lee | 1 | 95000 | 121250.0 |
| Frank Huang | 2 | 110000 | 117500.0 |
| Grace Liu | 2 | 125000 | 117500.0 |
| Henry Tsai | 2 | NULL | 117500.0 |

（7 列）
<!-- /output -->

省略 `PARTITION BY`，整個結果就是同一組：`AVG(salary) OVER ()` 是全公司的平均。

## 7.2 `ROW_NUMBER`、`RANK`、`DENSE_RANK`

**三個都依 `OVER (ORDER BY ...)` 的順序編號，差別只在同分：`ROW_NUMBER` 硬給不同號碼；`RANK` 同分同號，後面跳號；`DENSE_RANK` 同分同號，不跳號。**

Engineering 的薪水排名，Bob 和 Carol 同樣是 120000：

```sql
SELECT name, salary,
       ROW_NUMBER() OVER (ORDER BY salary DESC) AS row_num,
       RANK()       OVER (ORDER BY salary DESC) AS rnk,
       DENSE_RANK() OVER (ORDER BY salary DESC) AS dense_rnk
FROM employees
WHERE dept_id = 1;
```

<!-- output -->
| name | salary | row_num | rnk | dense_rnk |
|---|---|---|---|---|
| Alice Chen | 150000 | 1 | 1 | 1 |
| Bob Lin | 120000 | 2 | 2 | 2 |
| Carol Wu | 120000 | 3 | 2 | 2 |
| David Lee | 95000 | 4 | 4 | 3 |

（4 列）
<!-- /output -->

`ROW_NUMBER` 遇到同分，誰拿 2、誰拿 3 沒有保證。

最常見的錯：「第 3 高的薪水」用 `ROW_NUMBER() = 3`，會拿到 Carol 的 120000。「第 N 高的薪水」指的是第 N 個**不同**的薪水，要用 `DENSE_RANK() = 3`，是 95000；`RANK` 則沒有第 3 名。

## 7.3 每組前 N 名

**Window function 不能放在 `WHERE`。要篩排名，先在 CTE 裡算好，外層再用 `WHERE` 篩。**

Engineering 和 Sales 各自薪水前 2 名，同分都要列：

```sql
WITH ranked AS (
    SELECT name, dept_id, salary,
           RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
    FROM employees
    WHERE dept_id IN (1, 3)
)
SELECT name, dept_id, salary, rnk
FROM ranked
WHERE rnk <= 2;
```

<!-- output -->
| name | dept_id | salary | rnk |
|---|---|---|---|
| Alice Chen | 1 | 150000 | 1 |
| Bob Lin | 1 | 120000 | 2 |
| Carol Wu | 1 | 120000 | 2 |
| Ivy Chang | 3 | 90000 | 1 |
| Jack Wang | 3 | 90000 | 1 |

（5 列）
<!-- /output -->

`PARTITION BY dept_id` 讓每個部門各自從 1 開始排。同分都要列出來所以用 `RANK`；換成 `ROW_NUMBER`，Bob 和 Carol 只會留一個。

最常見的錯：直接把排名寫在 `WHERE`：

<!-- verify: error -->

```sql
SELECT name, dept_id, salary
FROM employees
WHERE RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) <= 2;
```

<!-- output -->
```text
Error: misuse of window function RANK()
```
<!-- /output -->

Window function 在 `SELECT` 那一步才算，`WHERE` 執行時還沒有排名（[2.4 的執行順序](02-aggregation.md#24-執行順序)）。
