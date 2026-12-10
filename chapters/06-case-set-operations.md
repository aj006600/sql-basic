# 第 6 章 CASE WHEN 與集合運算【常考】

> **一句話重點**：`CASE WHEN` 是 SQL 的 if-else，用來分級、自訂排序，搭配聚合函式就能「一次算出好幾種條件的數量」；`UNION` 把兩個查詢的結果**上下**疊起來，`UNION ALL` 不去重複、比較快。

| 考點 | 優先級 |
|---|---|
| `CASE WHEN` 分級 | 【常考】 |
| `CASE` 搭配聚合做條件計數（含列轉欄） | 【常考】 |
| `UNION` vs `UNION ALL` | 【常考】 |
| `FILTER`、`INTERSECT` / `EXCEPT` | 【加分】 |

---

## 語法與最小範例

### CASE WHEN 分級【常考】

```text
CASE
    WHEN 條件1 THEN 結果1     -- 由上往下檢查，第一個成立的就回傳，後面不看
    WHEN 條件2 THEN 結果2
    ELSE 其他結果             -- 沒有 ELSE 時，全部不成立就回傳 NULL
END
```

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

- 順序很重要：Alice（150000）同時滿足 `>= 120000` 和 `>= 90000`，但第一個成立的是 `A`。
- Henry 的薪水是 `NULL`，前三個條件都是 UNKNOWN，落到 `ELSE`。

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

`CASE` 是一個**運算式**，凡是能放值的地方都能用：`SELECT`、`WHERE`、`ORDER BY`、`GROUP BY`、聚合函式裡面。

### CASE 搭配聚合：條件計數【常考】

一個 `GROUP BY` 同時算出好幾種條件的數量，不用跑好幾次查詢：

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

| 寫法 | 怎麼運作 |
|---|---|
| `SUM(CASE WHEN 條件 THEN 1 ELSE 0 END)` | 成立算 1、不成立算 0，加起來就是個數 |
| `COUNT(CASE WHEN 條件 THEN 1 END)` | 不成立時 `CASE` 回傳 `NULL`，`COUNT` 跳過 `NULL` |
| `SUM(CASE WHEN 條件 THEN salary ELSE 0 END)` | 條件加總：只加符合條件的金額 |

**列轉欄（pivot）**：把「每個部門 × 每段到職年份」的人數攤成欄位：

```sql
SELECT dept_id,
       COUNT(CASE WHEN hire_date <  '2020-01-01' THEN 1 END)                              AS before_2020,
       COUNT(CASE WHEN hire_date >= '2020-01-01' AND hire_date < '2022-01-01' THEN 1 END) AS y2020_2021,
       COUNT(CASE WHEN hire_date >= '2022-01-01' THEN 1 END)                              AS since_2022
FROM employees
GROUP BY dept_id;
```

<!-- output -->
| dept_id | before_2020 | y2020_2021 | since_2022 |
|---|---|---|---|
| NULL | 0 | 0 | 1 |
| 1 | 2 | 2 | 0 |
| 2 | 1 | 1 | 1 |
| 3 | 1 | 1 | 2 |
| 4 | 0 | 1 | 0 |

（5 列）
<!-- /output -->

### UNION vs UNION ALL【常考】

把兩個查詢的結果上下接起來。「薪水 12 萬以上的人」和「專案負責人」合成一份名單：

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

`UNION ALL` 全部保留：Bob、Carol、Grace 兩邊都符合，各出現兩次。只要名字、不要重複，用 `UNION`：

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

| | `UNION` | `UNION ALL` |
|---|---|---|
| 重複列 | 去掉（整列完全相同才算重複） | 全部保留 |
| 成本 | 要排序或雜湊來去重，比較慢 | 直接接起來，比較快 |
| 什麼時候用 | 確定要去重 | 預設用這個：兩邊不會重疊、或重複本身有意義 |

規則：

- 兩邊的**欄位數要一樣**，型別要相容；按**位置**對應，不是按名稱。
- 結果的欄名取自**第一個** `SELECT`。
- `ORDER BY` 只能寫在最後面一次，排的是整個結果。

### FILTER、INTERSECT / EXCEPT【加分】

`FILTER` 是條件聚合的標準 SQL 寫法，比 `CASE` 簡潔。SQLite 3.30.0+、PostgreSQL 支援；不支援的資料庫就用 `CASE`：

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

`INTERSECT`（兩邊都有）和 `EXCEPT`（左邊有、右邊沒有）也是集合運算，同樣會去重複。「有帶人、但沒負責專案的主管」：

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

---

## 實際執行的例子

### 例 1：薪資級距分布

```sql
SELECT CASE
           WHEN salary >= 120000 THEN 'A: 120k+'
           WHEN salary >= 90000  THEN 'B: 90k-120k'
           WHEN salary IS NOT NULL THEN 'C: <90k'
           ELSE 'D: unknown'
       END AS band,
       COUNT(*) AS headcount
FROM employees
GROUP BY band
ORDER BY band;
```

<!-- output -->
| band | headcount |
|---|---|
| A: 120k+ | 4 |
| B: 90k-120k | 4 |
| C: <90k | 4 |
| D: unknown | 1 |

（4 列）
<!-- /output -->

`GROUP BY band` 用了 `SELECT` 的別名：SQLite、MySQL、PostgreSQL 可以，SQL Server 不行，要把整個 `CASE` 再寫一次（見 [dialects.md](../dialects.md)）。

### 例 2：自訂排序

讓 HR 排第一、Legal 排最後，其他依名稱：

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

### 例 3：每個部門高薪者的比例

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

---

## 常見陷阱

### 陷阱 1：CASE 的條件順序寫反

❌ 範圍大的條件寫在前面：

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

沒有人拿到 `A`：Alice 的 150000 先碰到 `>= 90000` 就停了。

✅ 範圍小（嚴格）的條件放前面，見上面「分級」的範例。

### 陷阱 2：NULL 掉進 ELSE

❌ 兩分法：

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

Henry 的薪水不知道，卻被歸成 `high`：`NULL < 100000` 是 UNKNOWN，不算成立，就落到 `ELSE`。

✅ 先處理 `NULL`：

```sql
SELECT name, salary,
       CASE
           WHEN salary IS NULL   THEN 'unknown'
           WHEN salary < 100000  THEN 'low'
           ELSE 'high'
       END AS level
FROM employees
WHERE dept_id = 2;
```

<!-- output -->
| name | salary | level |
|---|---|---|
| Frank Huang | 110000 | high |
| Grace Liu | 125000 | high |
| Henry Tsai | NULL | unknown |

（3 列）
<!-- /output -->

### 陷阱 3：`COUNT(CASE ... ELSE 0 END)`

❌ 想數高薪的人：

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

得到 13，全部的人都被算進去：`0` 不是 `NULL`，`COUNT` 照樣算。

✅ `COUNT` 搭配「不寫 `ELSE`」，或 `SUM` 搭配 `ELSE 0`：

```sql
SELECT COUNT(CASE WHEN salary >= 100000 THEN 1 END)      AS with_count,
       SUM(CASE WHEN salary >= 100000 THEN 1 ELSE 0 END) AS with_sum
FROM employees;
```

<!-- output -->
| with_count | with_sum |
|---|---|
| 5 | 5 |

（1 列）
<!-- /output -->

### 陷阱 4：該用 UNION ALL 的地方用了 UNION

題目：「Engineering 和 Sales 的薪水總額。」

❌ 先把兩個部門的薪水 `UNION` 起來再加總：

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

正確答案是 805000（485000 + 320000），這裡少了很多：Bob 和 Carol 的 120000、Ivy 和 Jack 的 90000、兩個 Kevin 的 70000，相同的金額都被 `UNION` 當成重複刪掉了。

✅ 要加總、要計數時，用 `UNION ALL`：

```sql
SELECT SUM(salary) AS total
FROM (
    SELECT salary FROM employees WHERE dept_id = 1
    UNION ALL
    SELECT salary FROM employees WHERE dept_id = 3
);
```

<!-- output -->
| total |
|---|
| 805000 |

（1 列）
<!-- /output -->

### 陷阱 5：在 UNION 的每一段都寫 ORDER BY

❌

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

✅ `ORDER BY` 只寫在最後，排序整個結果：

```sql
SELECT name FROM employees WHERE dept_id = 1
UNION ALL
SELECT name FROM employees WHERE dept_id = 4
ORDER BY name;
```

<!-- output -->
| name |
|---|
| Alice Chen |
| Bob Lin |
| Carol Wu |
| David Lee |
| Lily Hsu |

（5 列）
<!-- /output -->

---

## 面試追問鏈

**Q1：`CASE WHEN` 怎麼用？**

答：由上往下檢查 `WHEN` 的條件，回傳第一個成立的 `THEN`；都不成立就回傳 `ELSE`，沒寫 `ELSE` 就是 `NULL`。

- 追問：沒有 `ELSE` 會怎樣？→ 回傳 `NULL`。這在 `COUNT(CASE WHEN ... THEN 1 END)` 是刻意利用的特性。
- 追問：`CASE` 可以放在哪裡？→ 它是運算式，`SELECT`、`WHERE`、`GROUP BY`、`ORDER BY`、聚合函式裡面都可以。
- 追問：`NULL` 會落到哪一個分支？→ 和 `NULL` 比較是 UNKNOWN，不算成立，最後落到 `ELSE`。要單獨處理就把 `WHEN x IS NULL` 放第一個。

**Q2：怎麼一次算出「總人數」和「高薪人數」？**

答：條件聚合：`COUNT(*)` 和 `SUM(CASE WHEN salary >= 100000 THEN 1 ELSE 0 END)` 放在同一個 `SELECT`。

- 追問：`SUM(... ELSE 0)` 和 `COUNT(... 沒有 ELSE)` 一樣嗎？→ 結果一樣（沒有資料時 `SUM` 是 `NULL`、`COUNT` 是 0）；但 `COUNT(... ELSE 0)` 是錯的，會算到所有列。
- 追問：有更簡潔的寫法嗎？→ 標準 SQL 的 `COUNT(*) FILTER (WHERE ...)`，PostgreSQL 和 SQLite 3.30.0+ 支援。
- 追問：怎麼做列轉欄（pivot）？→ 每一個要變成欄位的值寫一個條件聚合，例如每個年份一個 `COUNT(CASE WHEN year = ... THEN 1 END)`。

**Q3：`UNION` 和 `UNION ALL` 差在哪？**

答：`UNION` 會去掉重複列，`UNION ALL` 全部保留。

- 追問：哪個比較快？為什麼？→ `UNION ALL`，因為 `UNION` 要額外排序或雜湊來找重複。
- 追問：兩邊的欄位有什麼規定？→ 欄位數要相同、型別相容，按位置對應；結果的欄名用第一個 `SELECT` 的。
- 追問：什麼時候一定要用 `UNION ALL`？→ 之後要加總或計數、或重複的列本身有意義時，例如兩張交易表合併後算總金額。

---

## 20 秒口答

先看面試官的問題，自己講一次、控制在 20 秒內，再對照下面的回答。

面試官：CASE WHEN 怎麼運作？

CASE WHEN 是 SQL 的 if else，由上往下檢查，回傳第一個成立的結果，都不成立就回傳 ELSE，沒寫 ELSE 就是 NULL。所以分級時最嚴格的條件放最前面，NULL 也要單獨處理。例如十二萬以上是 A，九萬以上是 B。

面試官：怎麼在一次 GROUP BY 裡算出好幾種條件的數量？

CASE 搭配聚合函式就是條件計數，一次 GROUP BY 就能算出好幾種條件的數量。常見寫法是 SUM 裡放 CASE，成立給一、不成立給零；或 COUNT 裡放 CASE 但不寫 ELSE。例如每個部門一列，同時算出總人數和薪水十萬以上的人數。

面試官：UNION 和 UNION ALL 差在哪？

UNION 和 UNION ALL 都是把兩個查詢的結果上下接起來，差別是 UNION 會去掉重複的列，UNION ALL 全部保留。UNION 要額外排序或雜湊去重，所以比較慢，之後要加總的話還會算錯。所以我預設用 UNION ALL，確定要去重才用 UNION。

---

## 練習題

**1.** 列出每位員工的姓名和到職日，並標記 2023 年（含）以後到職的為 `new`，其他為 `veteran`。

<details>
<summary>答案</summary>

```sql
SELECT name,
       hire_date,
       CASE WHEN hire_date >= '2023-01-01' THEN 'new' ELSE 'veteran' END AS tenure
FROM employees
ORDER BY hire_date;
```

<!-- output -->
| name | hire_date | tenure |
|---|---|---|
| Alice Chen | 2018-03-01 | veteran |
| Ivy Chang | 2018-08-08 | veteran |
| Bob Lin | 2019-07-15 | veteran |
| Frank Huang | 2019-11-11 | veteran |
| Carol Wu | 2020-01-10 | veteran |
| Grace Liu | 2020-06-01 | veteran |
| Lily Hsu | 2020-10-01 | veteran |
| Jack Wang | 2021-03-15 | veteran |
| David Lee | 2021-05-20 | veteran |
| Kevin Yang | 2023-07-01 | new |
| Kevin Yang | 2023-07-01 | new |
| Henry Tsai | 2024-02-01 | new |
| Mike Kuo | 2024-06-01 | new |

（13 列）
<!-- /output -->

`hire_date` 是 `NOT NULL`，所以這裡不用擔心 `NULL` 掉進 `ELSE`。

</details>

**2.** 每個部門一列，算出：總人數、薪水 10 萬以上的人數、薪水還沒設定的人數。

<details>
<summary>答案</summary>

```sql
SELECT dept_id,
       COUNT(*)                                     AS headcount,
       COUNT(CASE WHEN salary >= 100000 THEN 1 END) AS high_earners,
       COUNT(CASE WHEN salary IS NULL THEN 1 END)   AS missing_salary
FROM employees
GROUP BY dept_id;
```

<!-- output -->
| dept_id | headcount | high_earners | missing_salary |
|---|---|---|---|
| NULL | 1 | 0 | 0 |
| 1 | 4 | 3 | 0 |
| 2 | 3 | 2 | 1 |
| 3 | 4 | 0 | 0 |
| 4 | 1 | 0 | 0 |

（5 列）
<!-- /output -->

</details>

**3.** 依專案預算分成 `large`（30 萬以上）和 `small`，算出每一類的專案數和總預算。

<details>
<summary>答案</summary>

```sql
SELECT CASE WHEN budget >= 300000 THEN 'large' ELSE 'small' END AS size,
       COUNT(*)    AS projects,
       SUM(budget) AS total_budget
FROM projects
GROUP BY CASE WHEN budget >= 300000 THEN 'large' ELSE 'small' END;
```

<!-- output -->
| size | projects | total_budget |
|---|---|---|
| large | 3 | 1150000 |
| small | 2 | 350000 |

（2 列）
<!-- /output -->

`GROUP BY` 重寫完整的 `CASE`，每個資料庫都能跑。

</details>

**4.** 把「部門名稱」和「專案名稱」合成一欄 `name`，再加一欄 `type` 標示是 `department` 還是 `project`，依 `type`、`name` 排序。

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
