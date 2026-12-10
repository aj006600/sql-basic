# 第 4 章 NULL【必考】

> **一句話重點**：`NULL` 不是 0、也不是空字串，而是「**不知道**」；任何和 `NULL` 的比較結果都是「不知道」，而 `WHERE` 只留下「確定成立」的列，所以判斷 `NULL` 一定要用 `IS NULL`。

| 考點 | 優先級 |
|---|---|
| `IS NULL` / `IS NOT NULL` | 【必考】 |
| 為什麼 `= NULL` 篩不出東西（三值邏輯） | 【必考】 |
| `COUNT(*)` vs `COUNT(欄位)` | 【必考】 |
| 聚合函式如何對待 `NULL` | 【必考】 |
| `COALESCE` | 【必考】 |
| `NOT IN` 遇到 `NULL` 的陷阱 | 【必考】 |
| `IS DISTINCT FROM`、`NULLIF` | 【加分】 |

練習資料裡的 `NULL`：Henry 的 `salary`、Mike 的 `dept_id`、Alice 的 `manager_id`、RAG Chatbot 的 `lead_id`。

---

## 語法與最小範例

### 三值邏輯：為什麼 `= NULL` 篩不出東西【必考】

SQL 的條件有三種結果：**TRUE**、**FALSE**、**UNKNOWN**（不知道）。和 `NULL` 做比較或運算，結果幾乎都是 `NULL`（UNKNOWN）：

```sql
SELECT NULL = NULL      AS null_eq_null,
       NULL <> NULL     AS null_ne_null,
       NULL IS NULL     AS null_is_null,
       1 + NULL         AS plus_null,
       'a' || NULL      AS concat_null;
```

<!-- output -->
| null_eq_null | null_ne_null | null_is_null | plus_null | concat_null |
|---|---|---|---|---|
| NULL | NULL | 1 | NULL | NULL |

（1 列）
<!-- /output -->

「不知道的值」等於「不知道的值」嗎？還是不知道。`WHERE` 只留下 **TRUE** 的列，FALSE 和 UNKNOWN 都被丟掉，所以 `WHERE salary = NULL` 永遠是 0 列。

`AND` / `OR` 碰到 UNKNOWN 時，只要結果已經確定就不受影響：

```sql
SELECT (1 = 0) AND NULL AS false_and_null,   -- FALSE AND 任何東西 = FALSE
       (1 = 1) OR  NULL AS true_or_null,     -- TRUE  OR  任何東西 = TRUE
       (1 = 1) AND NULL AS true_and_null;    -- 結果取決於 NULL → UNKNOWN
```

<!-- output -->
| false_and_null | true_or_null | true_and_null |
|---|---|---|
| 0 | 1 | NULL |

（1 列）
<!-- /output -->

SQLite 用 1 / 0 表示 TRUE / FALSE。

| `AND` | TRUE | FALSE | UNKNOWN |
|---|---|---|---|
| **TRUE** | TRUE | FALSE | UNKNOWN |
| **FALSE** | FALSE | FALSE | FALSE |
| **UNKNOWN** | UNKNOWN | FALSE | UNKNOWN |

| `OR` | TRUE | FALSE | UNKNOWN |
|---|---|---|---|
| **TRUE** | TRUE | TRUE | TRUE |
| **FALSE** | TRUE | FALSE | UNKNOWN |
| **UNKNOWN** | TRUE | UNKNOWN | UNKNOWN |

`NOT UNKNOWN` 還是 UNKNOWN。

### IS NULL / IS NOT NULL【必考】

```sql
SELECT name, salary FROM employees WHERE salary IS NULL;
```

<!-- output -->
| name | salary |
|---|---|
| Henry Tsai | NULL |

（1 列）
<!-- /output -->

```sql
SELECT name, manager_id FROM employees WHERE manager_id IS NULL;
```

<!-- output -->
| name | manager_id |
|---|---|
| Alice Chen | NULL |

（1 列）
<!-- /output -->

### COUNT(*) vs COUNT(欄位)【必考】

```sql
SELECT COUNT(*)                AS all_rows,
       COUNT(salary)           AS has_salary,
       COUNT(dept_id)          AS has_dept,
       COUNT(DISTINCT dept_id) AS distinct_depts
FROM employees;
```

<!-- output -->
| all_rows | has_salary | has_dept | distinct_depts |
|---|---|---|---|
| 13 | 12 | 12 | 4 |

（1 列）
<!-- /output -->

| 寫法 | 算什麼 | 這裡的結果 |
|---|---|---|
| `COUNT(*)` | 所有列，不看內容 | 13 |
| `COUNT(salary)` | `salary` 不是 `NULL` 的列（Henry 不算） | 12 |
| `COUNT(dept_id)` | `dept_id` 不是 `NULL` 的列（Mike 不算） | 12 |
| `COUNT(DISTINCT dept_id)` | 不同的非 `NULL` 值有幾種 | 4 |

### 聚合函式如何對待 NULL【必考】

除了 `COUNT(*)`，聚合函式都**跳過 `NULL`**。所以「平均」的分母是 12（有薪水的人），不是 13：

```sql
SELECT AVG(salary)                      AS avg_skip_null,
       1.0 * SUM(salary) / COUNT(*)     AS null_as_zero,
       AVG(COALESCE(salary, 0))         AS coalesce_zero
FROM employees;
```

<!-- output -->
| avg_skip_null | null_as_zero | coalesce_zero |
|---|---|---|
| 97916.6666666667 | 90384.6153846154 | 90384.6153846154 |

（1 列）
<!-- /output -->

兩種都可能是對的，取決於業務定義：Henry 的薪水「還沒設定」→ 排除（`AVG`）；如果 `NULL` 代表「沒有領錢」→ 當 0。面試時說出「我假設 `NULL` 要排除」會加分。

一列都沒有、或全部都是 `NULL` 時，`SUM` / `AVG` / `MAX` / `MIN` 回傳 `NULL`，只有 `COUNT` 回傳 0：

```sql
SELECT SUM(salary)   AS total,
       AVG(salary)   AS average,
       MAX(salary)   AS highest,
       COUNT(salary) AS cnt
FROM employees
WHERE dept_id = 5;   -- Legal 沒有員工
```

<!-- output -->
| total | average | highest | cnt |
|---|---|---|---|
| NULL | NULL | NULL | 0 |

（1 列）
<!-- /output -->

### COALESCE【必考】

`COALESCE(a, b, c, ...)` 回傳第一個不是 `NULL` 的值。最常用來「給 `NULL` 一個預設值」：

```sql
SELECT e.name,
       COALESCE(e.salary, 0)          AS salary,
       COALESCE(d.dept_name, '(none)') AS dept_name
FROM employees e
LEFT JOIN departments d ON e.dept_id = d.dept_id
WHERE e.emp_id IN (7, 11, 12);
```

<!-- output -->
| name | salary | dept_name |
|---|---|---|
| Henry Tsai | 0 | Data |
| Lily Hsu | 75000 | HR |
| Mike Kuo | 60000 | (none) |

（3 列）
<!-- /output -->

各資料庫還有自己的兩參數版本：SQLite / MySQL 的 `IFNULL`、SQL Server 的 `ISNULL(a, b)`。`COALESCE` 是標準 SQL，到處都能用，見 [dialects.md](../dialects.md)。

### NOT IN 遇到 NULL【必考】

`x NOT IN (1, 2, NULL)` 展開後是 `x <> 1 AND x <> 2 AND x <> NULL`。最後一項永遠是 UNKNOWN，整個 `AND` 不可能是 TRUE → **一列都選不到**。

```sql
SELECT 5 NOT IN (1, 2)       AS without_null,
       5 NOT IN (1, 2, NULL) AS with_null,
       1 IN (1, 2, NULL)     AS in_with_null;
```

<!-- output -->
| without_null | with_null | in_with_null |
|---|---|---|
| 1 | NULL | 1 |

（1 列）
<!-- /output -->

`IN` 沒事：`1 IN (1, 2, NULL)` 是 `1 = 1 OR ...`，有一個 TRUE 就成立。問題只出在 `NOT IN`。實際的例子在陷阱 3。

### IS DISTINCT FROM / NULLIF【加分】

| 寫法 | 作用 |
|---|---|
| `a IS DISTINCT FROM b` | 把 `NULL` 當成一般值來比：`NULL IS DISTINCT FROM NULL` 是 FALSE。SQLite 3.39.0+ 支援，SQLite 也可以寫成 `a IS NOT b` |
| `a IS NOT DISTINCT FROM b` | 「`NULL` 安全」的等於。SQLite 也可以寫成 `a IS b` |
| `NULLIF(a, b)` | `a = b` 時回傳 `NULL`，否則回傳 `a`。常用在 `x / NULLIF(y, 0)` 避免除以 0 |

```sql
SELECT NULL IS DISTINCT FROM NULL AS null_vs_null,
       NULL IS DISTINCT FROM 1    AS null_vs_one,
       10 / NULLIF(0, 0)          AS safe_divide;
```

<!-- output -->
| null_vs_null | null_vs_one | safe_divide |
|---|---|---|
| 0 | 1 | NULL |

（1 列）
<!-- /output -->

---

## 實際執行的例子

### 例 1：薪水資料完整度報告

```sql
SELECT d.dept_name,
       COUNT(e.emp_id)                   AS headcount,
       COUNT(e.salary)                   AS with_salary,
       COUNT(e.emp_id) - COUNT(e.salary) AS missing_salary
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount | with_salary | missing_salary |
|---|---|---|---|
| Engineering | 4 | 4 | 0 |
| Data | 3 | 2 | 1 |
| Sales | 4 | 4 | 0 |
| HR | 1 | 1 | 0 |
| Legal | 0 | 0 | 0 |

（5 列）
<!-- /output -->

### 例 2：每個部門的薪水總額，沒有資料顯示 0

```sql
SELECT d.dept_name,
       SUM(e.salary)              AS raw_sum,
       COALESCE(SUM(e.salary), 0) AS total_salary
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | raw_sum | total_salary |
|---|---|---|
| Engineering | 485000 | 485000 |
| Data | 235000 | 235000 |
| Sales | 320000 | 320000 |
| HR | 75000 | 75000 |
| Legal | NULL | 0 |

（5 列）
<!-- /output -->

Legal 的 `raw_sum` 是 `NULL`（沒有任何值可以加），報表上通常要顯示 0。注意 `COALESCE` 包在 `SUM` **外面**。

### 例 3：NULL 在排序時的位置

```sql
SELECT name, salary
FROM employees
WHERE dept_id = 2
ORDER BY salary DESC;
```

<!-- output -->
| name | salary |
|---|---|
| Grace Liu | 125000 |
| Frank Huang | 110000 |
| Henry Tsai | NULL |

（3 列）
<!-- /output -->

SQLite 把 `NULL` 當成最小值：`ASC` 排最前面、`DESC` 排最後面。PostgreSQL 剛好相反（當成最大值）。想明確指定可以寫 `ORDER BY salary DESC NULLS FIRST`（SQLite 3.30.0+、PostgreSQL 支援；MySQL、SQL Server 的語法沒有），見 [dialects.md](../dialects.md)。

---

## 常見陷阱

### 陷阱 1：用 `= NULL` 判斷 NULL

❌

```sql
SELECT name FROM employees WHERE salary = NULL;
```

<!-- output -->
| name |
|---|

（0 列）
<!-- /output -->

不會報錯，但回傳 0 列：`salary = NULL` 對每一列都是 UNKNOWN。

✅

```sql
SELECT name FROM employees WHERE salary IS NULL;
```

<!-- output -->
| name |
|---|
| Henry Tsai |

（1 列）
<!-- /output -->

### 陷阱 2：`<>` 會把 NULL 的列一起排除

題目：「找出不是由 Bob（emp_id 2）直接管理的員工。」

❌

```sql
SELECT name, manager_id FROM employees WHERE manager_id <> 2;
```

<!-- output -->
| name | manager_id |
|---|---|
| Bob Lin | 1 |
| Frank Huang | 1 |
| Grace Liu | 5 |
| Henry Tsai | 5 |
| Ivy Chang | 1 |
| Jack Wang | 8 |
| Kevin Yang | 8 |
| Lily Hsu | 1 |
| Kevin Yang | 8 |

（9 列）
<!-- /output -->

Alice 不見了：她沒有主管（`manager_id` 是 `NULL`），當然也「不是由 Bob 管理」，但 `NULL <> 2` 是 UNKNOWN。

✅ 把 `NULL` 的情況明確加回來：

```sql
SELECT name, manager_id
FROM employees
WHERE manager_id <> 2 OR manager_id IS NULL;
```

<!-- output -->
| name | manager_id |
|---|---|
| Alice Chen | NULL |
| Bob Lin | 1 |
| Frank Huang | 1 |
| Grace Liu | 5 |
| Henry Tsai | 5 |
| Ivy Chang | 1 |
| Jack Wang | 8 |
| Kevin Yang | 8 |
| Lily Hsu | 1 |
| Kevin Yang | 8 |

（10 列）
<!-- /output -->

### 陷阱 3：NOT IN 的子查詢裡有 NULL

題目：「找出沒有員工的部門。」

❌

```sql
SELECT dept_name
FROM departments
WHERE dept_id NOT IN (SELECT dept_id FROM employees);
```

<!-- output -->
| dept_name |
|---|

（0 列）
<!-- /output -->

回傳 0 列，Legal 沒有出現。子查詢的結果裡有 Mike 的 `NULL`，整個 `NOT IN` 不可能成立。

✅ 寫法一：改用 `NOT EXISTS`（推薦，不怕 `NULL`，第 5 章）：

```sql
SELECT d.dept_name
FROM departments d
WHERE NOT EXISTS (SELECT 1 FROM employees e WHERE e.dept_id = d.dept_id);
```

<!-- output -->
| dept_name |
|---|
| Legal |

（1 列）
<!-- /output -->

✅ 寫法二：在子查詢裡排除 `NULL`：

```sql
SELECT dept_name
FROM departments
WHERE dept_id NOT IN (SELECT dept_id FROM employees WHERE dept_id IS NOT NULL);
```

<!-- output -->
| dept_name |
|---|
| Legal |

（1 列）
<!-- /output -->

寫法二要記得每次都加，寫法一則根本不會遇到這個問題。

### 陷阱 4：自己算平均，分母用了 COUNT(*)

❌ 想算平均薪水：

```sql
SELECT 1.0 * SUM(salary) / COUNT(*) AS avg_salary FROM employees;
```

<!-- output -->
| avg_salary |
|---|
| 90384.6153846154 |

（1 列）
<!-- /output -->

分子不含 Henry（`SUM` 跳過 `NULL`），分母卻含 Henry（`COUNT(*)` 算所有列），兩邊口徑不一致。

✅ 直接用 `AVG`，或分母改成 `COUNT(salary)`：

```sql
SELECT AVG(salary)                          AS avg_salary,
       1.0 * SUM(salary) / COUNT(salary)    AS same_thing
FROM employees;
```

<!-- output -->
| avg_salary | same_thing |
|---|---|
| 97916.6666666667 | 97916.6666666667 |

（1 列）
<!-- /output -->

### 陷阱 5：字串串接遇到 NULL，整串變 NULL

❌

```sql
SELECT e.name || ' - ' || d.dept_name AS label
FROM employees e
LEFT JOIN departments d ON e.dept_id = d.dept_id
WHERE e.emp_id IN (11, 12);
```

<!-- output -->
| label |
|---|
| Lily Hsu - HR |
| NULL |

（2 列）
<!-- /output -->

Mike 沒有部門，整個 `label` 變成 `NULL`，連名字都不見了。

✅ 串接前先 `COALESCE`：

```sql
SELECT e.name || ' - ' || COALESCE(d.dept_name, '(none)') AS label
FROM employees e
LEFT JOIN departments d ON e.dept_id = d.dept_id
WHERE e.emp_id IN (11, 12);
```

<!-- output -->
| label |
|---|
| Lily Hsu - HR |
| Mike Kuo - (none) |

（2 列）
<!-- /output -->

各資料庫的 `CONCAT()` 對 `NULL` 的處理不一樣（MySQL 回傳 `NULL`，PostgreSQL / SQL Server 當成空字串），見 [dialects.md](../dialects.md)。

---

## 面試追問鏈

**Q1：為什麼 `WHERE col = NULL` 查不到資料？**

答：`NULL` 代表「不知道」，和它比較的結果是 UNKNOWN，而 `WHERE` 只保留結果是 TRUE 的列。要用 `IS NULL`。

- 追問：`NULL = NULL` 的結果是什麼？→ 也是 UNKNOWN（`NULL`），不是 TRUE。
- 追問：要比較兩個可能都是 `NULL` 的欄位是否「相同」怎麼寫？→ `a IS NOT DISTINCT FROM b`（標準 SQL、PostgreSQL、SQLite 3.39+），或通用寫法 `(a = b OR (a IS NULL AND b IS NULL))`。
- 追問：`NOT (salary > 100000)` 會選到 Henry 嗎？→ 不會。`salary > 100000` 是 UNKNOWN，`NOT UNKNOWN` 還是 UNKNOWN。

**Q2：`COUNT(*)` 和 `COUNT(欄位)` 差在哪？**

答：`COUNT(*)` 算所有列；`COUNT(欄位)` 只算該欄不是 `NULL` 的列。

- 追問：`COUNT(DISTINCT 欄位)` 會把 `NULL` 算成一種嗎？→ 不會，`NULL` 被跳過。
- 追問：LEFT JOIN 之後要算右表的筆數，該用哪個？→ `COUNT(右表.主鍵)`。`COUNT(*)` 會把補出來的 `NULL` 列算成 1。

**Q3：`NOT IN` 碰到 `NULL` 會發生什麼事？**

答：只要清單或子查詢結果裡有一個 `NULL`，`NOT IN` 對每一列都不會是 TRUE，結果是 0 列。

- 追問：為什麼？→ `x NOT IN (a, NULL)` 等於 `x <> a AND x <> NULL`，後者是 UNKNOWN，整個 `AND` 最好也只是 UNKNOWN。
- 追問：`IN` 會有同樣的問題嗎？→ 不會。`IN` 是一串 `OR`，只要有一個相等就是 TRUE。
- 追問：怎麼避免？→ 用 `NOT EXISTS`，或在子查詢加 `WHERE 欄位 IS NOT NULL`。

**Q4：聚合函式怎麼處理 `NULL`？**

答：`COUNT(*)` 以外的聚合函式都會跳過 `NULL`；如果沒有任何非 `NULL` 的值，`SUM` / `AVG` / `MAX` / `MIN` 回傳 `NULL`，`COUNT` 回傳 0。

- 追問：`AVG` 的分母包含 `NULL` 的列嗎？→ 不包含。如果業務上 `NULL` 要當 0，寫 `AVG(COALESCE(x, 0))`。
- 追問：報表上 `SUM` 是 `NULL` 想顯示 0？→ `COALESCE(SUM(x), 0)`，`COALESCE` 包在外面。

---

## 20 秒口答

先看面試官的問題，自己講一次、控制在 20 秒內，再對照下面的回答。

面試官：怎麼判斷一個值是不是 NULL？

IS NULL 和 IS NOT NULL 是判斷一個值是不是 NULL 的唯一正確寫法。因為 NULL 代表不知道，用等號比較不會得到 TRUE。例如要找還沒設定薪水的員工，要寫 WHERE 薪水 IS NULL。

面試官：為什麼 WHERE 欄位等於 NULL 查不到資料？

用等於 NULL 篩不出東西，是因為 SQL 是三值邏輯，除了 TRUE 和 FALSE 還有 UNKNOWN。任何值和 NULL 比較都是 UNKNOWN，連 NULL 等於 NULL 也是，而 WHERE 只留下 TRUE 的列。所以 WHERE 薪水等於 NULL 不會報錯，但永遠回傳零列。

面試官：COUNT 星號和 COUNT 欄位差在哪？

COUNT 星號是算所有的列，COUNT 某個欄位只算那個欄位不是 NULL 的列。差別在有沒有 NULL，所以兩個數字不一樣時通常代表有缺值。例如十三個員工裡有一個人薪水是 NULL，COUNT 星號是十三，COUNT 薪水是十二。

面試官：聚合函式怎麼處理 NULL？

除了 COUNT 星號以外，聚合函式都會直接跳過 NULL。所以 AVG 的分母只算有值的列，如果一個值都沒有，SUM 和 AVG 會回傳 NULL，不是零。例如沒有員工的部門，薪水加總是 NULL，報表上要用 COALESCE 包起來顯示零。

面試官：COALESCE 是做什麼的？

COALESCE 會回傳參數裡第一個不是 NULL 的值，最常用來給 NULL 一個預設值。它是標準 SQL，每個資料庫都能用，比各家的 IFNULL 或 ISNULL 通用。例如 LEFT JOIN 之後沒有部門的員工，可以用 COALESCE 把部門名稱顯示成無。

面試官：NOT IN 遇到 NULL 會怎樣？

NOT IN 的子查詢只要出現一個 NULL，整個查詢就會回傳零列。因為 NOT IN 是一串不等於用 AND 接起來，和 NULL 比的那一項是 UNKNOWN，整串就不可能成立。所以找沒有員工的部門，我會用 NOT EXISTS，或先在子查詢排除 NULL。

---

## 練習題

**1.** 找出沒有主管的員工。

<details>
<summary>答案</summary>

```sql
SELECT emp_id, name FROM employees WHERE manager_id IS NULL;
```

<!-- output -->
| emp_id | name |
|---|---|
| 1 | Alice Chen |

（1 列）
<!-- /output -->

</details>

**2.** 列出 Data 部門（`dept_id = 2`）所有員工的姓名和薪水，薪水是 `NULL` 的顯示 0。

<details>
<summary>答案</summary>

```sql
SELECT name, COALESCE(salary, 0) AS salary
FROM employees
WHERE dept_id = 2;
```

<!-- output -->
| name | salary |
|---|---|
| Frank Huang | 110000 |
| Grace Liu | 125000 |
| Henry Tsai | 0 |

（3 列）
<!-- /output -->

</details>

**3.** 一個查詢算出：員工總數、有部門的人數、沒有部門的人數、有幾個不同的部門。

<details>
<summary>答案</summary>

```sql
SELECT COUNT(*)                  AS total,
       COUNT(dept_id)            AS with_dept,
       COUNT(*) - COUNT(dept_id) AS without_dept,
       COUNT(DISTINCT dept_id)   AS distinct_depts
FROM employees;
```

<!-- output -->
| total | with_dept | without_dept | distinct_depts |
|---|---|---|---|
| 13 | 12 | 1 | 4 |

（1 列）
<!-- /output -->

</details>

**4.** 找出薪水「不是 120000」的員工人數。Henry 應該算進去嗎？寫出「算進去」和「不算進去」兩種版本。

<details>
<summary>答案</summary>

```sql
SELECT COUNT(*) AS not_120k_known
FROM employees
WHERE salary <> 120000;
```

<!-- output -->
| not_120k_known |
|---|
| 10 |

（1 列）
<!-- /output -->

```sql
SELECT COUNT(*) AS not_120k_or_unknown
FROM employees
WHERE salary <> 120000 OR salary IS NULL;
```

<!-- output -->
| not_120k_or_unknown |
|---|
| 11 |

（1 列）
<!-- /output -->

第一個不含 Henry（他的薪水不知道，所以無法確定「不是 120000」）。題意不清楚時，先和面試官確認 `NULL` 要怎麼算。

</details>

**5.** 用 `NOT IN` 寫「沒有負責任何專案的員工」。結果對嗎？為什麼？再改成正確的寫法。

<details>
<summary>答案</summary>

直覺寫法：

```sql
SELECT name FROM employees
WHERE emp_id NOT IN (SELECT lead_id FROM projects);
```

<!-- output -->
| name |
|---|

（0 列）
<!-- /output -->

0 列。RAG Chatbot 的 `lead_id` 是 `NULL`，`NOT IN` 的清單裡有 `NULL`，就一列都選不到。

正確寫法：

```sql
SELECT e.name
FROM employees e
WHERE NOT EXISTS (SELECT 1 FROM projects p WHERE p.lead_id = e.emp_id)
ORDER BY e.emp_id;
```

<!-- output -->
| name |
|---|
| Alice Chen |
| David Lee |
| Frank Huang |
| Henry Tsai |
| Jack Wang |
| Kevin Yang |
| Lily Hsu |
| Mike Kuo |
| Kevin Yang |

（9 列）
<!-- /output -->

</details>

---

[← 上一章：JOIN](03-join.md) · [回目錄](../README.md) · [下一章：子查詢與 CTE →](05-subquery-cte.md)
