# 第 4 章 NULL【必考】

> **一句話重點**：`NULL` 不是 0、也不是空字串，而是「**不知道**」；任何和 `NULL` 的比較結果都是「不知道」，而 `WHERE` 只留下「確定成立」的列，所以判斷 `NULL` 一定要用 `IS NULL`。練習資料裡的 `NULL`：Henry 的 `salary`、Mike 的 `dept_id`、Alice 的 `manager_id`、RAG Chatbot 的 `lead_id`。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 4.1 | [IS NULL / IS NOT NULL](#41-is-null--is-not-null必考) | 【必考】 | 判斷 `NULL` 唯一正確的寫法；`= NULL` 永遠 0 列 |
| 4.2 | [三值邏輯：為什麼 = NULL 篩不出東西](#42-三值邏輯為什麼--null-篩不出東西必考) | 【必考】 | 和 `NULL` 比較是 UNKNOWN，`WHERE` 只留 TRUE；`<>` 也會排除 `NULL` |
| 4.3 | [COUNT(\*) vs COUNT(欄位)](#43-count-vs-count欄位必考) | 【必考】 | `COUNT(*)` 算所有列，`COUNT(欄位)` 只算非 `NULL` |
| 4.4 | [聚合函式如何對待 NULL](#44-聚合函式如何對待-null必考) | 【必考】 | 跳過 `NULL`，分母也不算；沒有任何值時回傳 `NULL`，只有 `COUNT` 回傳 0 |
| 4.5 | [COALESCE](#45-coalesce必考) | 【必考】 | 回傳第一個非 `NULL` 的值；包在 `SUM` 外面 |
| 4.6 | [NOT IN 遇到 NULL](#46-not-in-遇到-null必考) | 【必考】 | 子查詢有一個 `NULL` 就 0 列，改用 `NOT EXISTS` |
| 4.7 | [IS DISTINCT FROM / NULLIF](#47-is-distinct-from--nullif加分) | 【加分】 | `NULL` 安全的比較；`x / NULLIF(y, 0)` 避免除以 0 |

---

## 4.1 IS NULL / IS NOT NULL【必考】

### 題目

找出薪水還沒設定（`NULL`）的員工。

### 解法

```sql
SELECT name, salary FROM employees WHERE salary IS NULL;
```

<!-- output -->
| name | salary |
|---|---|
| Henry Tsai | NULL |

（1 列）
<!-- /output -->

<details>
<summary>說明</summary>

`IS NULL` / `IS NOT NULL` 是判斷 `NULL` 唯一正確的寫法，原因見 4.2。排序時 `NULL` 放在哪裡各資料庫不同（SQLite 當成最小值），見 [dialects.md](../dialects.md#7-null-在排序中的位置)。

</details>

<details>
<summary>常見錯誤</summary>

**用 `= NULL` 判斷 `NULL`**

```sql
SELECT name FROM employees WHERE salary = NULL;
```

<!-- output -->
| name |
|---|

（0 列）
<!-- /output -->

不會報錯，但回傳 0 列：`salary = NULL` 對每一列都是 UNKNOWN。

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼判斷一個值是不是 NULL？**

IS NULL 和 IS NOT NULL 是判斷一個值是不是 NULL 的唯一正確寫法。因為 NULL 代表不知道，用等號比較不會得到 TRUE。例如要找還沒設定薪水的員工，要寫 WHERE 薪水 IS NULL。

</details>

---

## 4.2 三值邏輯：為什麼 = NULL 篩不出東西【必考】

### 題目

面試官：為什麼 `WHERE 欄位 = NULL` 查不到資料？

### 口答

用等於 NULL 篩不出東西，是因為 SQL 是三值邏輯，除了 TRUE 和 FALSE 還有 UNKNOWN。任何值和 NULL 比較都是 UNKNOWN，連 NULL 等於 NULL 也是，而 WHERE 只留下 TRUE 的列。所以 WHERE 薪水等於 NULL 不會報錯，但永遠回傳零列。

### 示範

**和 `NULL` 比較或運算**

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

**`AND` / `OR` 碰到 UNKNOWN**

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

<details>
<summary>說明</summary>

SQL 的條件有三種結果：**TRUE**、**FALSE**、**UNKNOWN**（不知道）。和 `NULL` 做比較或運算，結果幾乎都是 `NULL`（UNKNOWN）。「不知道的值」等於「不知道的值」嗎？還是不知道。`WHERE` 只留下 **TRUE** 的列，FALSE 和 UNKNOWN 都被丟掉。

`AND` / `OR` 碰到 UNKNOWN 時，只要結果已經確定就不受影響。SQLite 用 1 / 0 表示 TRUE / FALSE。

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

</details>

<details>
<summary>常見錯誤</summary>

**`<>` 會把 `NULL` 的列一起排除**

題目：「找出不是由 Bob（emp_id 2）直接管理的員工。」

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

Alice 不見了：Alice 沒有主管（`manager_id` 是 `NULL`），當然也「不是由 Bob 管理」，但 `NULL <> 2` 是 UNKNOWN。要把 `NULL` 的情況明確加回來：`WHERE manager_id <> 2 OR manager_id IS NULL`。

</details>

<details>
<summary>追問</summary>

- 追問：`NOT (salary > 100000)` 會選到 Henry 嗎？→ 不會。`salary > 100000` 是 UNKNOWN，`NOT UNKNOWN` 還是 UNKNOWN。
- 追問：要比較兩個可能都是 `NULL` 的欄位是否「相同」怎麼寫？→ 見 4.7。

</details>

---

## 4.3 COUNT(*) vs COUNT(欄位)【必考】

### 題目

一個查詢算出：員工總數、有薪水資料的人數、有部門的人數、有幾個不同的部門。

### 解法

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

<details>
<summary>說明</summary>

| 寫法 | 算什麼 | 這裡的結果 |
|---|---|---|
| `COUNT(*)` | 所有列，不看內容 | 13 |
| `COUNT(salary)` | `salary` 不是 `NULL` 的列（Henry 不算） | 12 |
| `COUNT(dept_id)` | `dept_id` 不是 `NULL` 的列（Mike 不算） | 12 |
| `COUNT(DISTINCT dept_id)` | 不同的非 `NULL` 值有幾種 | 4 |

沒有部門的人數就是 `COUNT(*) - COUNT(dept_id)`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：COUNT 星號和 COUNT 欄位差在哪？**

COUNT 星號是算所有的列，COUNT 某個欄位只算那個欄位不是 NULL 的列。差別在有沒有 NULL，所以兩個數字不一樣時通常代表有缺值。例如十三個員工裡有一個人薪水是 NULL，COUNT 星號是十三，COUNT 薪水是十二。

- 追問：LEFT JOIN 之後要算右表的筆數，該用哪個？→ `COUNT(右表.主鍵)`。沒有配對的列是 LEFT JOIN 補出來的，右表欄位全是 `NULL`，`COUNT(*)` 會把它算成 1（例如沒有員工的 Legal 會變成 1 人）。

</details>

---

## 4.4 聚合函式如何對待 NULL【必考】

### 題目

算出全公司的平均薪水，分別用「排除 `NULL`」和「`NULL` 當 0」兩種定義；再看沒有員工的 Legal 部門，`SUM`、`AVG`、`MAX`、`COUNT` 會回傳什麼。

### 解法

**兩種平均**

```sql
SELECT AVG(salary)              AS avg_skip_null,
       AVG(COALESCE(salary, 0)) AS coalesce_zero
FROM employees;
```

<!-- output -->
| avg_skip_null | coalesce_zero |
|---|---|
| 97916.6666666667 | 90384.6153846154 |

（1 列）
<!-- /output -->

**沒有任何值時**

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

<details>
<summary>先問清楚</summary>

`NULL` 要排除還是當 0，取決於業務定義：Henry 的薪水「還沒設定」→ 排除（`AVG`，分母是 12）；如果 `NULL` 代表「沒有領錢」→ 當 0（分母是 13）。沒得問時，說出「我假設 `NULL` 要排除」會加分。

</details>

<details>
<summary>說明</summary>

- 除了 `COUNT(*)`，聚合函式都**跳過 `NULL`**，`AVG` 的分母也不算它。
- 一列都沒有、或全部都是 `NULL` 時，`SUM` / `AVG` / `MAX` / `MIN` 回傳 `NULL`，只有 `COUNT` 回傳 0。報表要顯示 0 就包 `COALESCE`（4.5）。

</details>

<details>
<summary>常見錯誤</summary>

**自己算平均，分母用了 `COUNT(*)`**

```sql
SELECT 1.0 * SUM(salary) / COUNT(*) AS avg_salary FROM employees;
```

<!-- output -->
| avg_salary |
|---|
| 90384.6153846154 |

（1 列）
<!-- /output -->

分子不含 Henry（`SUM` 跳過 `NULL`），分母卻含 Henry（`COUNT(*)` 算所有列），結果等於「`NULL` 當 0」的平均，不是 `AVG`。直接用 `AVG`，或分母改成 `COUNT(salary)`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：聚合函式怎麼處理 NULL？**

除了 COUNT 星號以外，聚合函式都會直接跳過 NULL。所以 AVG 的分母只算有值的列，如果一個值都沒有，SUM 和 AVG 會回傳 NULL，不是零。例如沒有員工的部門，薪水加總是 NULL，報表上要用 COALESCE 包起來顯示零。

</details>

---

## 4.5 COALESCE【必考】

### 題目

列出 Henry、Lily、Mike（`emp_id` 7、11、12）的姓名、薪水、部門名稱，薪水是 `NULL` 顯示 0、沒有部門顯示 `(none)`；再列出每個部門的薪水總額，沒有員工的部門顯示 0。

### 解法

**給 `NULL` 一個預設值**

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

**聚合結果沒有資料時顯示 0**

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

<details>
<summary>說明</summary>

- `COALESCE(a, b, c, ...)` 回傳第一個不是 `NULL` 的值，最常用來「給 `NULL` 一個預設值」。
- Legal 的 `raw_sum` 是 `NULL`（沒有任何值可以加），報表上通常要顯示 0。`COALESCE` 要包在 `SUM` **外面**。
- 各資料庫還有自己的兩參數版本：SQLite / MySQL 的 `IFNULL`、SQL Server 的 `ISNULL(a, b)`。`COALESCE` 是標準 SQL，到處都能用，見 [dialects.md](../dialects.md#4-null-相關函式)。

</details>

<details>
<summary>常見錯誤</summary>

**字串串接遇到 `NULL`，整串變 `NULL`**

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

Mike 沒有部門，整個 `label` 變成 `NULL`，連名字都不見了。串接前先 `COALESCE`：`e.name || ' - ' || COALESCE(d.dept_name, '(none)')`。各資料庫的 `CONCAT()` 對 `NULL` 的處理不一樣（MySQL 回傳 `NULL`，PostgreSQL / SQL Server 當成空字串），見 [dialects.md](../dialects.md#2-字串串接)。

</details>

<details>
<summary>口答與追問</summary>

**面試官：COALESCE 是做什麼的？**

COALESCE 會回傳參數裡第一個不是 NULL 的值，最常用來給 NULL 一個預設值。它是標準 SQL，每個資料庫都能用，比各家的 IFNULL 或 ISNULL 通用。例如 LEFT JOIN 之後沒有部門的員工，可以用 COALESCE 把部門名稱顯示成無。

</details>

---

## 4.6 NOT IN 遇到 NULL【必考】

### 題目

用 `NOT IN` 找出沒有員工的部門，結果對嗎？怎麼改？

### 解法

**改用 `NOT EXISTS`（推薦）**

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

**在子查詢裡排除 `NULL`**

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

<details>
<summary>說明</summary>

`x NOT IN (1, 2, NULL)` 展開後是 `x <> 1 AND x <> 2 AND x <> NULL`。最後一項永遠是 UNKNOWN，整個 `AND` 不可能是 TRUE → **一列都選不到**。

`IN` 沒事：`1 IN (1, 2, NULL)` 是 `1 = 1 OR ...`，有一個 TRUE 就成立。問題只出在 `NOT IN`：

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

排除 `NULL` 的寫法要記得每次都加；`NOT EXISTS` 只問「有沒有配對的列」，根本不會遇到這個問題（[第 5 章](05-subquery-cte.md)）。

</details>

<details>
<summary>常見錯誤</summary>

**`NOT IN` 的子查詢裡有 `NULL`**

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

</details>

<details>
<summary>口答與追問</summary>

**面試官：NOT IN 遇到 NULL 會怎樣？**

NOT IN 的子查詢只要出現一個 NULL，整個查詢就會回傳零列。因為 NOT IN 是一串不等於用 AND 接起來，和 NULL 比的那一項是 UNKNOWN，整串就不可能成立。所以找沒有員工的部門，我會用 NOT EXISTS，或先在子查詢排除 NULL。

- 追問：子查詢的欄位如果有 `NOT NULL` 約束，`NOT IN` 就安全嗎？→ 是，但之後 schema 改了就會出錯，`NOT EXISTS` 比較穩。

</details>

---

## 4.7 IS DISTINCT FROM / NULLIF【加分】

### 題目

比較兩個可能是 `NULL` 的值「是否不同」，以及在除數可能是 0 時避免除以 0。

### 解法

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

<details>
<summary>說明</summary>

| 寫法 | 作用 |
|---|---|
| `a IS DISTINCT FROM b` | 把 `NULL` 當成一般值來比：`NULL IS DISTINCT FROM NULL` 是 FALSE。SQLite 3.39.0+ 支援，SQLite 也可以寫成 `a IS NOT b` |
| `a IS NOT DISTINCT FROM b` | 「`NULL` 安全」的等於。SQLite 也可以寫成 `a IS b` |
| `NULLIF(a, b)` | `a = b` 時回傳 `NULL`，否則回傳 `a`。常用在 `x / NULLIF(y, 0)` 避免除以 0 |

</details>

<details>
<summary>追問</summary>

- 追問：要比較兩個可能都是 `NULL` 的欄位是否「相同」，不支援 `IS NOT DISTINCT FROM` 時怎麼寫？→ `(a = b OR (a IS NULL AND b IS NULL))`。
- 追問：`salary IS DISTINCT FROM 90000` 會包含 Henry 嗎？→ 會，`NULL` 和 90000 被當成「不同」。

</details>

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

**3.** 計算每個部門「薪水還沒設定」的人數和比例（%，取到小數點後一位）。

<details>
<summary>答案</summary>

```sql
SELECT dept_id,
       COUNT(*)                                                 AS headcount,
       COUNT(*) - COUNT(salary)                                 AS missing,
       ROUND(100.0 * (COUNT(*) - COUNT(salary)) / COUNT(*), 1)  AS missing_pct
FROM employees
GROUP BY dept_id
ORDER BY dept_id;
```

<!-- output -->
| dept_id | headcount | missing | missing_pct |
|---|---|---|---|
| NULL | 1 | 0 | 0.0 |
| 1 | 4 | 0 | 0.0 |
| 2 | 3 | 1 | 33.3 |
| 3 | 4 | 0 | 0.0 |
| 4 | 1 | 0 | 0.0 |

（5 列）
<!-- /output -->

`COUNT(*) - COUNT(salary)` 就是缺值的人數；乘 `100.0` 避免整數除法變成 0。也可以寫成 `SUM(CASE WHEN salary IS NULL THEN 1 ELSE 0 END)`，結果一樣、意圖更明確。要包含沒有員工的部門，就從 `departments` `LEFT JOIN`，分母改成 `COUNT(e.emp_id)`，並用 `NULLIF(COUNT(e.emp_id), 0)` 處理分母是 0。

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

第一個不含 Henry（薪水不知道，所以無法確定「不是 120000」）。用「全部人數減掉 120000 的人數」算，會把 Henry 算進去，兩種寫法的答案就不一樣。題意不清楚時，先和面試官確認 `NULL` 要怎麼算。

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
