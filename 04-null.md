# 第 4 章 NULL

> `NULL` 是「**不知道**」，不是 0，也不是空字串。和 `NULL` 比較，結果也是不知道，`WHERE` 不會留下；aggregate function 則會**跳過** `NULL`。

本章的範例查這兩張表，用到的欄位如下：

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

## 4.1 判斷 `NULL` 要用 `IS NULL`

**和 `NULL` 比較（`=`、`<>`、`>`），結果都是「不知道」，而 `WHERE` 只留下確定成立的列。所以判斷 `NULL` 要用 `IS NULL`、`IS NOT NULL`。**

薪水還沒設定的員工：

```sql
SELECT name
FROM employees
WHERE salary IS NULL;
```

<!-- output -->
| name |
|---|
| Henry Tsai |

（1 列）
<!-- /output -->

最常見的錯是寫成 `= NULL`。不會報錯，但一列都選不到：

```sql
SELECT name
FROM employees
WHERE salary = NULL;
```

<!-- output -->
| name |
|---|

（0 列）
<!-- /output -->

`<>` 也一樣：`WHERE salary <> 120000` 不會選到 Henry，因為他的薪水不知道，不能說「不是 120000」。要包含他，就加上 `OR salary IS NULL`。

## 4.2 `COUNT(*)` 和 `COUNT(欄位)`

**`COUNT(*)` 算列數；`COUNT(欄位)` 只算那一欄不是 `NULL` 的列。`SUM`、`AVG`、`MAX`、`MIN` 也都會跳過 `NULL`。**

每個部門的人數，沒有員工的 Legal 也要列出來：

```sql
SELECT d.dept_name, COUNT(*) AS count_star, COUNT(e.emp_id) AS headcount
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | count_star | headcount |
|---|---|---|
| Engineering | 4 | 4 |
| Data | 3 | 3 |
| Sales | 4 | 4 |
| HR | 1 | 1 |
| Legal | 1 | 0 |

（5 列）
<!-- /output -->

最常見的錯就是 `count_star` 這一欄：Legal 沒有員工，但 `LEFT JOIN` 會留下一列補 `NULL` 的列，`COUNT(*)` 把它算成 1 人。`LEFT JOIN` 之後要算右表的筆數，用 `COUNT(右表的 primary key)`。

`AVG` 的分母也不算 `NULL`：Data 的平均薪水是 (110000 + 125000) / 2 = 117500，Henry 不算在內。

## 4.3 `NULL` 參與運算，結果還是 `NULL`

**`NULL` 加減乘除任何值，結果都是 `NULL`。`COALESCE(a, b)` 回傳第一個不是 `NULL` 的值，用來補預設值。**

Data 部門每個人的年薪：

```sql
SELECT name, salary * 12 AS annual, COALESCE(salary, 0) * 12 AS annual_or_0
FROM employees
WHERE dept_id = 2;
```

<!-- output -->
| name | annual | annual_or_0 |
|---|---|---|
| Frank Huang | 1320000 | 1320000 |
| Grace Liu | 1500000 | 1500000 |
| Henry Tsai | NULL | 0 |

（3 列）
<!-- /output -->

Henry 的薪水是 `NULL`，`salary * 12` 也是 `NULL`；先用 `COALESCE` 補成 0 再算，才有數字。

Aggregate function 沒有任何值可以算時，也會回傳 `NULL`：沒有員工的 Legal，`SUM(salary)` 是 `NULL`，不是 0。報表要顯示 0，就寫 `COALESCE(SUM(salary), 0)`。

## 4.4 `NOT IN` 遇到 `NULL`，一列都選不到

**`NOT IN` 的清單裡只要有一個 `NULL`，就一列都選不到。Subquery 的結果可能有 `NULL` 時，改用 `NOT EXISTS`。**

從沒擔任主管的員工：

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

Alice 沒有主管，subquery 的結果裡有她的 `NULL`。`x NOT IN (1, 2, NULL)` 等於 `x <> 1 AND x <> 2 AND x <> NULL`，最後一項永遠是「不知道」，整個條件不可能成立。

改法：`NOT EXISTS` 只看有沒有配對的列，不受 `NULL` 影響：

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
