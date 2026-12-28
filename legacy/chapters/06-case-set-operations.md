# 第 6 章 CASE WHEN 與集合運算【常考】

> **一句話重點**：`CASE WHEN` 是 SQL 的 if-else，用來分級、自訂排序，搭配聚合函式就能「一次算出好幾種條件的數量」；`UNION` 把兩個查詢的結果**上下**疊起來，`UNION ALL` 不去重複、比較快。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 6.1 | [CASE WHEN 分級](#61-case-when-分級常考) | 【常考】 | 由上往下回傳第一個成立的；嚴格的條件放前面，`NULL` 先處理 |
| 6.2 | [CASE 搭配聚合：條件計數](#62-case-搭配聚合條件計數常考) | 【常考】 | `SUM(CASE ... THEN 1 ELSE 0 END)` 或 `COUNT(CASE ... THEN 1 END)`，不能 `COUNT(... ELSE 0)` |
| 6.3 | [UNION vs UNION ALL](#63-union-vs-union-all常考) | 【常考】 | `UNION` 去重、`UNION ALL` 全留；要加總或計數一定用 `UNION ALL` |
| 6.4 | [FILTER、INTERSECT / EXCEPT](#64-filterintersect--except加分) | 【加分】 | `FILTER` 是條件聚合的標準寫法；`INTERSECT` 取交集、`EXCEPT` 取差集 |

---

## 6.1 CASE WHEN 分級【常考】

### 題目

依薪水把每位員工分級：12 萬以上是 `A`、9 萬以上是 `B`、其他有薪水的是 `C`，薪水還沒設定的是 `unknown`。

### 解法

```sql
SELECT name,
       salary,
       CASE
           WHEN salary >= 120000 THEN 'A'
           WHEN salary >= 90000  THEN 'B'
           WHEN salary IS NOT NULL THEN 'C'
           ELSE 'unknown'
       END AS salary_band
FROM employees
ORDER BY emp_id;
```

<!-- output -->
| name | salary | salary_band |
|---|---|---|
| Alice Chen | 150000 | A |
| Bob Lin | 120000 | A |
| Carol Wu | 120000 | A |
| David Lee | 95000 | B |
| Frank Huang | 110000 | B |
| Grace Liu | 125000 | A |
| Henry Tsai | NULL | unknown |
| Ivy Chang | 90000 | B |
| Jack Wang | 90000 | B |
| Kevin Yang | 70000 | C |
| Lily Hsu | 75000 | C |
| Mike Kuo | 60000 | C |
| Kevin Yang | 70000 | C |

（13 列）
<!-- /output -->

<details>
<summary>說明</summary>

```text
CASE
    WHEN 條件1 THEN 結果1     -- 由上往下檢查，第一個成立的就回傳，後面不看
    WHEN 條件2 THEN 結果2
    ELSE 其他結果             -- 沒有 ELSE 時，全部不成立就回傳 NULL
END
```

- 順序很重要：Alice（150000）同時滿足 `>= 120000` 和 `>= 90000`，但第一個成立的是 `A`。
- Henry 的薪水是 `NULL`，前三個條件都是 UNKNOWN，落到 `ELSE`。
- `CASE` 是一個**運算式**，凡是能放值的地方都能用：`SELECT`、`WHERE`、`ORDER BY`、`GROUP BY`、聚合函式裡面。

另一種「簡單 CASE」寫法：拿一個值和多個常數比較（只能比相等）：

```sql
SELECT dept_name,
       CASE location
           WHEN 'Taipei' THEN 'North'
           WHEN 'Taichung' THEN 'Central'
           ELSE 'South'
       END AS region
FROM departments;
```

<!-- output -->
| dept_name | region |
|---|---|
| Engineering | North |
| Data | North |
| Sales | Central |
| HR | South |
| Legal | North |

（5 列）
<!-- /output -->

放在 `ORDER BY` 裡就是自訂排序，例如讓 HR 排第一、Legal 排最後，其他依名稱：

```sql
SELECT dept_name
FROM departments
ORDER BY CASE dept_name
             WHEN 'HR' THEN 0
             WHEN 'Legal' THEN 2
             ELSE 1
         END,
         dept_name;
```

<!-- output -->
| dept_name |
|---|
| HR |
| Data |
| Engineering |
| Sales |
| Legal |

（5 列）
<!-- /output -->

</details>

<details>
<summary>常見錯誤</summary>

**條件順序寫反**

範圍大的條件寫在前面：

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

沒有人拿到 `A`：Alice 的 150000 先碰到 `>= 90000` 就停了。範圍小（嚴格）的條件要放前面。

**`NULL` 掉進 `ELSE`**

兩分法：

```sql
SELECT name, salary,
       CASE WHEN salary < 100000 THEN 'low' ELSE 'high' END AS level
FROM employees
WHERE dept_id = 2;
```

<!-- output -->
| name | salary | level |
|---|---|---|
| Frank Huang | 110000 | high |
| Grace Liu | 125000 | high |
| Henry Tsai | NULL | high |

（3 列）
<!-- /output -->

Henry 的薪水不知道，卻被歸成 `high`：`NULL < 100000` 是 UNKNOWN，不算成立，就落到 `ELSE`。要先處理 `NULL`，把 `WHEN salary IS NULL THEN 'unknown'` 放在第一個。

</details>

<details>
<summary>口答與追問</summary>

**面試官：CASE WHEN 怎麼運作？**

CASE WHEN 是 SQL 的 if else，由上往下檢查，回傳第一個成立的結果，都不成立就回傳 ELSE，沒寫 ELSE 就是 NULL。所以分級時最嚴格的條件放最前面，NULL 也要單獨處理。例如十二萬以上是 A，九萬以上是 B。

</details>

---

## 6.2 CASE 搭配聚合：條件計數【常考】

### 題目

每個部門一列，算出總人數、薪水 10 萬以上的人數、2021 年（含）以後到職的人數。

### 解法

```sql
SELECT dept_id,
       COUNT(*)                                             AS headcount,
       SUM(CASE WHEN salary >= 100000 THEN 1 ELSE 0 END)     AS high_earners,
       COUNT(CASE WHEN hire_date >= '2021-01-01' THEN 1 END) AS hired_since_2021
FROM employees
WHERE dept_id IS NOT NULL
GROUP BY dept_id;
```

<!-- output -->
| dept_id | headcount | high_earners | hired_since_2021 |
|---|---|---|---|
| 1 | 4 | 3 | 1 |
| 2 | 3 | 2 | 1 |
| 3 | 4 | 0 | 3 |
| 4 | 1 | 0 | 0 |

（4 列）
<!-- /output -->

<details>
<summary>說明</summary>

一個 `GROUP BY` 同時算出好幾種條件的數量，不用跑好幾次查詢：

| 寫法 | 怎麼運作 |
|---|---|
| `SUM(CASE WHEN 條件 THEN 1 ELSE 0 END)` | 成立算 1、不成立算 0，加起來就是個數 |
| `COUNT(CASE WHEN 條件 THEN 1 END)` | 不成立時 `CASE` 回傳 `NULL`，`COUNT` 跳過 `NULL` |
| `SUM(CASE WHEN 條件 THEN salary ELSE 0 END)` | 條件加總：只加符合條件的金額 |

**列轉欄（pivot）**：每一個要變成欄位的值寫一個條件聚合，例如每個薪資級距一個 `COUNT(CASE WHEN ... THEN 1 END)`（練習 5）。

</details>

<details>
<summary>常見錯誤</summary>

**`COUNT(CASE ... ELSE 0 END)`**

想數高薪的人：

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

得到 13，全部的人都被算進去：`0` 不是 `NULL`，`COUNT` 照樣算。`COUNT` 要搭配「不寫 `ELSE`」，`SUM` 才搭配 `ELSE 0`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼在一次 GROUP BY 裡算出好幾種條件的數量？**

CASE 搭配聚合函式就是條件計數，一次 GROUP BY 就能算出好幾種條件的數量。常見寫法是 SUM 裡放 CASE，成立給一、不成立給零；或 COUNT 裡放 CASE 但不寫 ELSE。例如每個部門一列，同時算出總人數和薪水十萬以上的人數。

- 追問：`SUM(... ELSE 0)` 和 `COUNT(... 沒有 ELSE)` 完全一樣嗎？→ 有資料時結果一樣；一列都沒有時 `SUM` 是 `NULL`、`COUNT` 是 0。

</details>

---

## 6.3 UNION vs UNION ALL【常考】

### 題目

把「薪水 12 萬以上的人」和「專案負責人」合成一份名單：先列出全部並標示原因，再改成只列不重複的名字。

### 解法

**`UNION ALL`：全部保留**

```sql
SELECT name, 'high salary' AS reason FROM employees WHERE salary >= 120000
UNION ALL
SELECT e.name, 'project lead' FROM employees e JOIN projects p ON p.lead_id = e.emp_id;
```

<!-- output -->
| name | reason |
|---|---|
| Alice Chen | high salary |
| Bob Lin | high salary |
| Carol Wu | high salary |
| Grace Liu | high salary |
| Bob Lin | project lead |
| Carol Wu | project lead |
| Grace Liu | project lead |
| Ivy Chang | project lead |

（8 列）
<!-- /output -->

**`UNION`：去掉重複**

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

<details>
<summary>說明</summary>

Bob、Carol、Grace 兩邊都符合，`UNION ALL` 讓他們各出現兩次，`UNION` 只留一次。

| | `UNION` | `UNION ALL` |
|---|---|---|
| 重複列 | 去掉（整列完全相同才算重複） | 全部保留 |
| 成本 | 要排序或雜湊來去重，比較慢 | 直接接起來，比較快 |
| 什麼時候用 | 確定要去重 | 預設用這個：兩邊不會重疊、或重複本身有意義 |

規則：

- 兩邊的**欄位數要一樣**，型別要相容；按**位置**對應，不是按名稱。
- 結果的欄名取自**第一個** `SELECT`。
- `ORDER BY` 只能寫在最後面一次，排的是整個結果。

</details>

<details>
<summary>常見錯誤</summary>

**該用 `UNION ALL` 的地方用了 `UNION`**

題目：「Engineering 和 Sales 的薪水總額。」先把兩個部門的薪水 `UNION` 起來再加總：

```sql
SELECT SUM(salary) AS total
FROM (
    SELECT salary FROM employees WHERE dept_id = 1
    UNION
    SELECT salary FROM employees WHERE dept_id = 3
);
```

<!-- output -->
| total |
|---|
| 525000 |

（1 列）
<!-- /output -->

正確答案是 805000（485000 + 320000），這裡少了很多：Bob 和 Carol 的 120000、Ivy 和 Jack 的 90000、兩個 Kevin 的 70000，相同的金額都被 `UNION` 當成重複刪掉了。要加總、要計數時，用 `UNION ALL`。

**在 `UNION` 的每一段都寫 `ORDER BY`**

<!-- verify: error -->
```sql
SELECT name FROM employees WHERE dept_id = 1 ORDER BY name
UNION ALL
SELECT name FROM employees WHERE dept_id = 4;
```

<!-- output -->
```text
Error: ORDER BY clause should come after UNION ALL not before
```
<!-- /output -->

`ORDER BY` 只寫在最後，排序整個結果。

</details>

<details>
<summary>口答與追問</summary>

**面試官：UNION 和 UNION ALL 差在哪？**

UNION 和 UNION ALL 都是把兩個查詢的結果上下接起來，差別是 UNION 會去掉重複的列，UNION ALL 全部保留。UNION 要額外排序或雜湊去重，所以比較慢，之後要加總的話還會算錯。所以我預設用 UNION ALL，確定要去重才用 UNION。

</details>

---

## 6.4 FILTER、INTERSECT / EXCEPT【加分】

### 題目

用 `FILTER` 算出每個部門薪水 10 萬以上的人數；用 `EXCEPT` 找出「有帶人、但沒負責專案」的主管 id。

### 解法

**FILTER**

```sql
SELECT dept_id,
       COUNT(*) FILTER (WHERE salary >= 100000) AS high_earners
FROM employees
WHERE dept_id IS NOT NULL
GROUP BY dept_id;
```

<!-- output -->
| dept_id | high_earners |
|---|---|
| 1 | 3 |
| 2 | 2 |
| 3 | 0 |
| 4 | 0 |

（4 列）
<!-- /output -->

**EXCEPT**

```sql
SELECT manager_id FROM employees WHERE manager_id IS NOT NULL
EXCEPT
SELECT lead_id FROM projects WHERE lead_id IS NOT NULL;
```

<!-- output -->
| manager_id |
|---|
| 1 |
| 5 |

（2 列）
<!-- /output -->

<details>
<summary>說明</summary>

- `FILTER` 是條件聚合的標準 SQL 寫法，比 `CASE` 簡潔。SQLite 3.30.0+、PostgreSQL 支援；不支援的資料庫就用 6.2 的 `CASE`。
- `INTERSECT`（兩邊都有）和 `EXCEPT`（左邊有、右邊沒有）也是集合運算，和 `UNION` 一樣會去重複。

</details>

---

## 練習題

**1.** 以 2025-01-01 為基準，把員工分成「滿 5 年」、「2 到 5 年」、「未滿 2 年」三組，統計各組人數，依年資由長到短排列。

<details>
<summary>答案</summary>

```sql
SELECT CASE
           WHEN hire_date <= date('2025-01-01', '-5 years') THEN '5+ years'
           WHEN hire_date <= date('2025-01-01', '-2 years') THEN '2-5 years'
           ELSE '< 2 years'
       END AS tenure,
       COUNT(*) AS headcount
FROM employees
GROUP BY tenure
ORDER BY MIN(hire_date);
```

<!-- output -->
| tenure | headcount |
|---|---|
| 5+ years | 4 |
| 2-5 years | 5 |
| < 2 years | 4 |

（3 列）
<!-- /output -->

- 條件由嚴到寬排列（先判斷滿 5 年）。`hire_date` 是 `NOT NULL`，不用擔心 `NULL` 掉進 `ELSE`。
- `date(..., '-5 years')` 是 SQLite 的日期計算，其他資料庫是 `DATEADD` / `INTERVAL`（[dialects.md](../dialects.md#3-日期函式)）。
- `ORDER BY MIN(hire_date)` 讓組別依年資排序，而不是依字母。
- `GROUP BY tenure` 用了 `SELECT` 的別名：SQLite、MySQL、PostgreSQL 可以，SQL Server 不行，要把整個 `CASE` 再寫一次（[dialects.md](../dialects.md#9-select-別名能用在哪裡)）。

</details>

**2.** 每個部門薪水 10 萬以上的人，佔「有薪水資料的人」的百分比（取到小數點後一位）。

<details>
<summary>答案</summary>

```sql
SELECT dept_id,
       COUNT(salary) AS with_salary,
       ROUND(100.0 * SUM(CASE WHEN salary >= 100000 THEN 1 ELSE 0 END) / COUNT(salary), 1) AS pct_100k
FROM employees
WHERE dept_id IS NOT NULL
GROUP BY dept_id;
```

<!-- output -->
| dept_id | with_salary | pct_100k |
|---|---|---|
| 1 | 4 | 75.0 |
| 2 | 2 | 100.0 |
| 3 | 4 | 0.0 |
| 4 | 1 | 0.0 |

（4 列）
<!-- /output -->

分母用 `COUNT(salary)`：Henry 的薪水不知道，不應該算成「不是高薪」。`100.0` 避免整數除法。

</details>

**3.** 把「部門名稱」和「專案名稱」合成一欄 `name`，再加一欄 `type` 標示是 `department` 還是 `project`，依 `type`、`name` 排序。

<details>
<summary>答案</summary>

```sql
SELECT dept_name AS name, 'department' AS type FROM departments
UNION ALL
SELECT project_name, 'project' FROM projects
ORDER BY type, name;
```

<!-- output -->
| name | type |
|---|---|
| Data | department |
| Engineering | department |
| HR | department |
| Legal | department |
| Sales | department |
| Churn Model | project |
| Mobile App | project |
| Q4 Campaign | project |
| RAG Chatbot | project |
| Search Revamp | project |

（10 列）
<!-- /output -->

兩邊不可能重複（`type` 不同），用 `UNION ALL` 就好。

</details>

**4.** 列出每個部門的人數（含沒有員工的部門），最後再加一列 `Total`，顯示有部門的員工總數。

<details>
<summary>答案</summary>

```sql
SELECT dept_name, headcount
FROM (
    SELECT 0 AS is_total, d.dept_id, d.dept_name, COUNT(e.emp_id) AS headcount
    FROM departments d
    LEFT JOIN employees e ON e.dept_id = d.dept_id
    GROUP BY d.dept_id, d.dept_name
    UNION ALL
    SELECT 1, NULL, 'Total', COUNT(*)
    FROM employees
    WHERE dept_id IS NOT NULL
) AS t
ORDER BY is_total, dept_id;
```

<!-- output -->
| dept_name | headcount |
|---|---|
| Engineering | 4 |
| Data | 3 |
| Sales | 4 |
| HR | 1 |
| Legal | 0 |
| Total | 12 |

（6 列）
<!-- /output -->

用 `UNION ALL` 把明細和合計疊起來，兩邊欄位數、型別對齊；排序用的 `is_total` 確保合計在最後，`ORDER BY` 寫在最外層。有些資料庫支援 `GROUP BY ROLLUP` 自動產生小計列，SQLite 沒有，所以自己用 `UNION ALL` 加。合計直接從原表算，也能順便驗證明細加起來對不對（4 + 3 + 4 + 1 + 0 = 12）。

</details>

**5.** 做一張列轉欄的報表：每個部門（顯示部門名稱，包含沒有員工的部門）一列，欄位是各薪資級距的人數：`A`（12 萬以上）、`B`（9 萬到 12 萬）、`C`（9 萬以下）、`unknown`（未設定）。

<details>
<summary>答案</summary>

```sql
SELECT d.dept_name,
       COUNT(CASE WHEN e.salary >= 120000 THEN 1 END)                         AS band_a,
       COUNT(CASE WHEN e.salary >= 90000 AND e.salary < 120000 THEN 1 END)    AS band_b,
       COUNT(CASE WHEN e.salary < 90000 THEN 1 END)                           AS band_c,
       COUNT(CASE WHEN e.emp_id IS NOT NULL AND e.salary IS NULL THEN 1 END)  AS band_unknown
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | band_a | band_b | band_c | band_unknown |
|---|---|---|---|---|
| Engineering | 3 | 1 | 0 | 0 |
| Data | 1 | 1 | 0 | 1 |
| Sales | 0 | 2 | 2 | 0 |
| HR | 0 | 0 | 1 | 0 |
| Legal | 0 | 0 | 0 | 0 |

（5 列）
<!-- /output -->

`band_unknown` 要加上 `e.emp_id IS NOT NULL`：Legal 那一列是 LEFT JOIN 補出來的，`e.salary` 也是 `NULL`，但它不是「薪水未設定的員工」。

</details>

---

[← 上一章：子查詢與 CTE](05-subquery-cte.md) · [回目錄](../README.md) · [下一章：視窗函式 →](07-window-functions.md)
