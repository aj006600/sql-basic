# 第 6 章 CASE WHEN 與 UNION

> `CASE WHEN` 是 SQL 的 if-else，**由上往下**取第一個成立的結果；包在 `SUM` 裡，一次 `GROUP BY` 就能算好幾種條件的數量。`UNION` 會**去掉重複**的列，`UNION ALL` 不會。

本章的範例查這兩張表，用到的欄位如下：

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
SELECT project_name, lead_id FROM projects;
```

<!-- output -->
| project_name | lead_id |
|---|---|
| Search Revamp | 2 |
| Mobile App | 3 |
| Churn Model | 6 |
| RAG Chatbot | NULL |
| Q4 Campaign | 8 |

（5 列）
<!-- /output -->

## 6.1 `CASE WHEN` 取第一個成立的條件

**`CASE WHEN` 由上往下檢查，回傳第一個成立的結果，後面的條件就不看了；都不成立就回傳 `ELSE`，沒寫 `ELSE` 是 `NULL`。**

Engineering 和 Sales 的員工依薪水分級：

```sql
SELECT name, salary,
       CASE
           WHEN salary >= 120000 THEN 'A'
           WHEN salary >= 90000  THEN 'B'
           ELSE 'C'
       END AS band
FROM employees
WHERE dept_id IN (1, 3);
```

<!-- output -->
| name | salary | band |
|---|---|---|
| Alice Chen | 150000 | A |
| Bob Lin | 120000 | A |
| Carol Wu | 120000 | A |
| David Lee | 95000 | B |
| Ivy Chang | 90000 | B |
| Jack Wang | 90000 | B |
| Kevin Yang | 70000 | C |
| Kevin Yang | 70000 | C |

（8 列）
<!-- /output -->

Alice 的 150000 兩個條件都成立，但第一個成立的是 `A`。

最常見的錯：寬鬆的條件放在前面：

```sql
SELECT name, salary,
       CASE
           WHEN salary >= 90000  THEN 'B'
           WHEN salary >= 120000 THEN 'A'
           ELSE 'C'
       END AS band
FROM employees
WHERE dept_id = 1;
```

<!-- output -->
| name | salary | band |
|---|---|---|
| Alice Chen | 150000 | B |
| Bob Lin | 120000 | B |
| Carol Wu | 120000 | B |
| David Lee | 95000 | B |

（4 列）
<!-- /output -->

沒有人拿到 `A`：Alice 的 150000 先碰到 `>= 90000` 就停了。嚴格的條件要放前面。

## 6.2 條件計數：`SUM(CASE ...)`

**`CASE` 放進 aggregate function 裡，一次 `GROUP BY` 就能算好幾種條件的數量。`SUM(CASE WHEN 條件 THEN 1 ELSE 0 END)`：成立算 1、不成立算 0，加起來就是個數。**

每個部門的人數，和薪水 10 萬以上的人數：

```sql
SELECT dept_id,
       COUNT(*) AS headcount,
       SUM(CASE WHEN salary >= 100000 THEN 1 ELSE 0 END) AS high_earners
FROM employees
GROUP BY dept_id;
```

<!-- output -->
| dept_id | headcount | high_earners |
|---|---|---|
| NULL | 1 | 0 |
| 1 | 4 | 3 |
| 2 | 3 | 2 |
| 3 | 4 | 0 |
| 4 | 1 | 0 |

（5 列）
<!-- /output -->

最常見的錯：把 `SUM` 換成 `COUNT`，卻留著 `ELSE 0`：

```sql
SELECT COUNT(CASE WHEN salary >= 100000 THEN 1 ELSE 0 END) AS high_earners
FROM employees;
```

<!-- output -->
| high_earners |
|---|
| 13 |

（1 列）
<!-- /output -->

全部 13 個人都被算進去了：`0` 不是 `NULL`，`COUNT` 照樣算。用 `COUNT` 就不要寫 `ELSE`（不成立時是 `NULL`，`COUNT` 會跳過）；寫了 `ELSE 0` 就用 `SUM`。

## 6.3 `UNION` 和 `UNION ALL`

**`UNION` 把兩個查詢的結果上下接起來，並去掉重複的列；`UNION ALL` 全部保留，也比較快。要加總或計數時，一定用 `UNION ALL`。**

薪水 12 萬以上的人，加上專案負責人，合成一份名單：

```sql
SELECT name FROM employees WHERE salary >= 120000
UNION
SELECT e.name FROM employees e JOIN projects p ON p.lead_id = e.emp_id;
```

<!-- output -->
| name |
|---|
| Alice Chen |
| Bob Lin |
| Carol Wu |
| Grace Liu |
| Ivy Chang |

（5 列）
<!-- /output -->

Bob、Carol、Grace 兩邊都有，`UNION` 只留一次；改成 `UNION ALL`，他們會各出現兩次，共 8 列。

最常見的錯：該用 `UNION ALL` 的地方用了 `UNION`。例如把 Engineering 和 Sales 的薪水接起來再加總：

```sql
SELECT SUM(salary) AS total
FROM (
    SELECT salary FROM employees WHERE dept_id = 1
    UNION
    SELECT salary FROM employees WHERE dept_id = 3
) t;
```

<!-- output -->
| total |
|---|
| 525000 |

（1 列）
<!-- /output -->

正確答案是 805000（485000 + 320000）。Bob 和 Carol 的 120000、Ivy 和 Jack 的 90000、兩個 Kevin 的 70000，金額相同就被 `UNION` 當成重複刪掉了。改成 `UNION ALL` 就對了。
