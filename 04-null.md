# 第 4 章 NULL

> `NULL` 是「**不知道**」，不是 0，也不是空字串。和 `NULL` 比較，結果也是不知道，`WHERE` 不會留下；`NULL` 參與運算，結果還是 `NULL`，要用 `COALESCE` 補預設值。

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

## 4.2 `NULL` 參與運算，結果還是 `NULL`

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
