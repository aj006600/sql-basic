# 第 2 章 聚合與分組【必考】

> **一句話重點**：`GROUP BY` 把列分組，聚合函式把每組壓成一個值；`WHERE` 在分組**前**篩列，`HAVING` 在分組**後**篩組。看懂「執行順序」就能解釋這章所有的錯誤訊息。

| 考點 | 優先級 |
|---|---|
| `COUNT` / `SUM` / `AVG` / `MAX` / `MIN` | 【必考】 |
| `GROUP BY` | 【必考】 |
| `HAVING`、`WHERE` vs `HAVING` | 【必考】 |
| 書寫順序 vs 執行順序 | 【必考】 |
| 執行順序能解釋的現象（`WHERE` 不能用聚合、不能用 `SELECT` 別名） | 【必考】 |
| `SELECT` 裡有沒放進 `GROUP BY` 的非聚合欄位 | 【常考】 |

---

## 語法與最小範例

### 五個聚合函式【必考】

| 函式 | 作用 | 遇到 `NULL` |
|---|---|---|
| `COUNT(*)` | 數列數 | 每一列都算 |
| `COUNT(欄位)` | 數「該欄不是 `NULL`」的列 | 跳過 |
| `SUM(欄位)` | 加總 | 跳過 |
| `AVG(欄位)` | 平均 = 非 `NULL` 值的總和 ÷ 非 `NULL` 的個數 | 跳過（分母也不算它） |
| `MAX(欄位)` / `MIN(欄位)` | 最大 / 最小，數字、字串、日期都能用 | 跳過 |

```sql
SELECT COUNT(*)       AS employees,
       COUNT(salary)  AS with_salary,
       SUM(salary)    AS total,
       AVG(salary)    AS average,
       MAX(salary)    AS highest,
       MIN(salary)    AS lowest
FROM employees;
```

<!-- output -->
| employees | with_salary | total | average | highest | lowest |
|---|---|---|---|---|---|
| 13 | 12 | 1175000 | 97916.6666666667 | 150000 | 60000 |

（1 列）
<!-- /output -->

13 個人裡 Henry 的薪水是 `NULL`，所以 `COUNT(salary)` 是 12，平均是「12 個人的總和 ÷ 12」。`NULL` 的細節在第 4 章。

### GROUP BY【必考】

```text
SELECT 分組欄位, 聚合函式(...)
FROM 資料表
GROUP BY 分組欄位;
```

```sql
SELECT dept_id,
       COUNT(*)              AS headcount,
       ROUND(AVG(salary), 2) AS avg_salary
FROM employees
GROUP BY dept_id;
```

<!-- output -->
| dept_id | headcount | avg_salary |
|---|---|---|
| NULL | 1 | 60000.0 |
| 1 | 4 | 121250.0 |
| 2 | 3 | 117500.0 |
| 3 | 4 | 80000.0 |
| 4 | 1 | 75000.0 |

（5 列）
<!-- /output -->

- `dept_id` 是 `NULL` 的人（Mike）自己成一組：`GROUP BY` 把所有 `NULL` 視為同一組。
- 第 2 組有 3 個人，但 Henry 沒有薪水，平均只算 Frank 和 Grace：(110000 + 125000) / 2 = 117500。

### HAVING【必考】

`HAVING` 是「分組之後」的 `WHERE`，可以用聚合函式當條件：

```sql
SELECT dept_id, COUNT(*) AS headcount
FROM employees
GROUP BY dept_id
HAVING COUNT(*) >= 3;
```

<!-- output -->
| dept_id | headcount |
|---|---|
| 1 | 4 |
| 2 | 3 |
| 3 | 4 |

（3 列）
<!-- /output -->

### WHERE vs HAVING【必考】

| | `WHERE` | `HAVING` |
|---|---|---|
| 篩什麼 | 篩**列**（原始資料） | 篩**組**（分組後的結果） |
| 什麼時候執行 | `GROUP BY` 之前 | `GROUP BY` 之後 |
| 能用聚合函式嗎 | ❌ 不能 | ✅ 可以 |
| 一句話 | 哪些資料要參加計算 | 算完之後哪些組要留下 |

兩個一起用：「只算 2021 年以前到職的人，留下平均薪水超過 10 萬的部門」

```sql
SELECT dept_id, ROUND(AVG(salary), 2) AS avg_salary
FROM employees
WHERE hire_date < '2021-01-01'      -- 先篩人：誰參加計算
GROUP BY dept_id
HAVING AVG(salary) > 100000;        -- 再篩組：哪些部門留下
```

<!-- output -->
| dept_id | avg_salary |
|---|---|
| 1 | 130000.0 |
| 2 | 117500.0 |

（2 列）
<!-- /output -->

### 書寫順序 vs 執行順序【必考】

| 書寫順序 | 子句 | 執行順序 | 這一步在做什麼 |
|:---:|---|:---:|---|
| 1 | `SELECT` | **5** | 算出要顯示的欄位、產生別名 |
| 2 | `FROM` / `JOIN` | **1** | 決定資料來源，先把表接起來 |
| 3 | `WHERE` | **2** | 篩掉不要的列 |
| 4 | `GROUP BY` | **3** | 分組 |
| 5 | `HAVING` | **4** | 篩掉不要的組 |
| 6 | `ORDER BY` | **6** | 排序 |
| 7 | `LIMIT` | **7** | 取前 n 列 |

口訣：**From → Where → Group → Having → Select → Order → Limit**。`DISTINCT` 在 `SELECT` 之後、`ORDER BY` 之前。

這是**邏輯**順序：最佳化器實際上可能換順序執行（例如先用索引篩選），但結果一定要和照這個順序算出來的一樣。

### 執行順序能解釋的現象【必考】

| 現象 | 原因 |
|---|---|
| `WHERE` 不能用聚合函式 | `WHERE`（2）在 `GROUP BY`（3）之前，這時還沒有「組」可以算 |
| `WHERE` 不能用 `SELECT` 的別名（標準 SQL） | `WHERE`（2）在 `SELECT`（5）之前，別名還沒產生 |
| `ORDER BY` 可以用別名、也可以用聚合 | `ORDER BY`（6）在 `SELECT`（5）之後 |
| `HAVING` 可以用聚合函式 | `HAVING`（4）在 `GROUP BY`（3）之後 |
| 視窗函式不能放在 `WHERE` | 視窗函式在 `SELECT` 階段才算，要包一層子查詢或 CTE（第 7 章） |
| `LIMIT` 取的是排序後的前 n 列 | `LIMIT`（7）最後才做 |

---

## 實際執行的例子

### 例 1：每個部門的人數、薪水總和、最高與最低

```sql
SELECT dept_id,
       COUNT(*)    AS headcount,
       SUM(salary) AS total_salary,
       MAX(salary) AS highest,
       MIN(salary) AS lowest
FROM employees
WHERE dept_id IS NOT NULL
GROUP BY dept_id
ORDER BY total_salary DESC;
```

<!-- output -->
| dept_id | headcount | total_salary | highest | lowest |
|---|---|---|---|---|
| 1 | 4 | 485000 | 150000 | 95000 |
| 3 | 4 | 320000 | 90000 | 70000 |
| 2 | 3 | 235000 | 125000 | 110000 |
| 4 | 1 | 75000 | 75000 | 75000 |

（4 列）
<!-- /output -->

`ORDER BY` 用了 `SELECT` 裡的別名 `total_salary`，因為 `ORDER BY` 在 `SELECT` 之後執行。

### 例 2：用運算式分組：每年到職人數

```sql
SELECT strftime('%Y', hire_date) AS hire_year,
       COUNT(*)                  AS hires
FROM employees
GROUP BY strftime('%Y', hire_date)
ORDER BY hire_year;
```

<!-- output -->
| hire_year | hires |
|---|---|
| 2018 | 2 |
| 2019 | 2 |
| 2020 | 3 |
| 2021 | 2 |
| 2023 | 2 |
| 2024 | 2 |

（6 列）
<!-- /output -->

`strftime('%Y', ...)` 是 SQLite 取年份的寫法，其他資料庫是 `YEAR()` 或 `EXTRACT()`，見 [dialects.md](../dialects.md)。

### 例 3：MAX / MIN 用在日期

```sql
SELECT MIN(hire_date) AS first_hire,
       MAX(hire_date) AS latest_hire
FROM employees;
```

<!-- output -->
| first_hire | latest_hire |
|---|---|
| 2018-03-01 | 2024-06-01 |

（1 列）
<!-- /output -->

`'YYYY-MM-DD'` 字串的大小順序就是日期順序，所以 `MIN` / `MAX` 直接可用。

---

## 常見陷阱

### 陷阱 1：在 WHERE 裡用聚合函式

題目：「找出人數 3 人以上的部門。」

❌

<!-- verify: error -->
```sql
SELECT dept_id, COUNT(*) AS headcount
FROM employees
WHERE COUNT(*) >= 3
GROUP BY dept_id;
```

<!-- output -->
```text
Error: misuse of aggregate: COUNT()
```
<!-- /output -->

`WHERE` 執行時還沒分組，沒有「組的人數」可以算。

✅ 改用 `HAVING`：

```sql
SELECT dept_id, COUNT(*) AS headcount
FROM employees
GROUP BY dept_id
HAVING COUNT(*) >= 3;
```

<!-- output -->
| dept_id | headcount |
|---|---|
| 1 | 4 |
| 2 | 3 |
| 3 | 4 |

（3 列）
<!-- /output -->

### 陷阱 2：在 WHERE 裡用 SELECT 的別名

題目：「找出年薪超過 140 萬的人。」

❌ 直接用別名 `annual`：

```sql
SELECT name, salary * 12 AS annual
FROM employees
WHERE annual > 1400000;
```

<!-- output -->
| name | annual |
|---|---|
| Alice Chen | 1800000 |
| Bob Lin | 1440000 |
| Carol Wu | 1440000 |
| Grace Liu | 1500000 |

（4 列）
<!-- /output -->

**SQLite 會執行成功**，這是 SQLite 自己放寬的規則。標準 SQL、PostgreSQL、MySQL、SQL Server 都會報錯，說找不到 `annual` 這個欄位，因為 `WHERE` 執行時 `SELECT` 還沒算出別名。面試時不知道對方用哪個資料庫，就照標準寫。

✅ 在 `WHERE` 重寫一次運算式（或包一層子查詢，第 5 章）：

```sql
SELECT name, salary * 12 AS annual
FROM employees
WHERE salary * 12 > 1400000;
```

<!-- output -->
| name | annual |
|---|---|
| Alice Chen | 1800000 |
| Bob Lin | 1440000 |
| Carol Wu | 1440000 |
| Grace Liu | 1500000 |

（4 列）
<!-- /output -->

### 陷阱 3：SELECT 裡放了沒有 GROUP BY 的欄位

題目：「每個部門的平均薪水，順便列出員工姓名。」

❌ `name` 沒有在 `GROUP BY` 裡，也不在聚合函式裡：

```sql
SELECT dept_id, name, AVG(salary) AS avg_salary
FROM employees
GROUP BY dept_id;
```

<!-- output -->
| dept_id | name | avg_salary |
|---|---|---|
| NULL | Mike Kuo | 60000.0 |
| 1 | Alice Chen | 121250.0 |
| 2 | Frank Huang | 117500.0 |
| 3 | Ivy Chang | 80000.0 |
| 4 | Lily Hsu | 75000.0 |

（5 列）
<!-- /output -->

**SQLite 會執行成功**，但每組有好幾個人，`name` 只是從組裡隨便挑一列的值（這裡剛好是每組第一個人），和平均薪水毫無關係。PostgreSQL、SQL Server、MySQL 5.7.5 之後的預設設定（`ONLY_FULL_GROUP_BY`）都會直接報錯。

SQLite 有一個特例：搭配 `MAX()` 或 `MIN()` 時，這個欄位會取自最大 / 最小值那一列：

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

看起來像是「每個部門最高薪的人」，但 Sales 的 Ivy 和 Jack 同樣是 90000，這裡只出現 Ivy，同分的人被吃掉了；換到其他資料庫也直接報錯。**不要依賴這個行為**。

✅ 想清楚要的是什麼：

- 每個部門的統計值 → `SELECT` 只放分組欄位和聚合函式。
- 「每個部門最高薪的是誰」→ 這是另一個問題，要用子查詢或視窗函式（第 8 章經典題）。

```sql
SELECT dept_id, ROUND(AVG(salary), 2) AS avg_salary
FROM employees
GROUP BY dept_id;
```

<!-- output -->
| dept_id | avg_salary |
|---|---|
| NULL | 60000.0 |
| 1 | 121250.0 |
| 2 | 117500.0 |
| 3 | 80000.0 |
| 4 | 75000.0 |

（5 列）
<!-- /output -->

### 陷阱 4：自己算平均，被整數除法截斷

❌ `SUM / COUNT` 兩邊都是整數：

```sql
SELECT SUM(salary) / COUNT(salary) AS manual_avg,
       AVG(salary)                 AS real_avg
FROM employees;
```

<!-- output -->
| manual_avg | real_avg |
|---|---|
| 97916 | 97916.6666666667 |

（1 列）
<!-- /output -->

SQLite、PostgreSQL、SQL Server 的「整數 ÷ 整數」都會捨去小數，所以少了 .67。算比例（例如「佔全體幾 %」）時最常踩到，結果直接變 0。

✅ 先把其中一邊變成小數：

```sql
SELECT 1.0 * SUM(salary) / COUNT(salary) AS manual_avg
FROM employees;
```

<!-- output -->
| manual_avg |
|---|
| 97916.6666666667 |

（1 列）
<!-- /output -->

### 陷阱 5：把非聚合條件寫在 HAVING

```sql
SELECT dept_id, COUNT(*) AS headcount
FROM employees
GROUP BY dept_id
HAVING dept_id IN (1, 2);
```

<!-- output -->
| dept_id | headcount |
|---|---|
| 1 | 4 |
| 2 | 3 |

（2 列）
<!-- /output -->

結果是對的，但語意上變成「所有部門都分組算完，再丟掉不要的組」。SQLite（3.19.0 起）的最佳化器會自動把這種只用到分組欄位的條件搬到 `WHERE`，但不是每個資料庫、每種寫法都保證會這樣做。和聚合無關的條件直接放 `WHERE`，意圖清楚，也確定在分組前就減少資料量：

```sql
SELECT dept_id, COUNT(*) AS headcount
FROM employees
WHERE dept_id IN (1, 2)
GROUP BY dept_id;
```

<!-- output -->
| dept_id | headcount |
|---|---|
| 1 | 4 |
| 2 | 3 |

（2 列）
<!-- /output -->

---

## 面試追問鏈

**Q1：`WHERE` 和 `HAVING` 差在哪？**

答：`WHERE` 在分組前篩選原始的列，不能用聚合函式；`HAVING` 在分組後篩選組，可以用聚合函式。

- 追問：非聚合的條件可以寫在 `HAVING` 嗎？→ 可以，結果一樣，但語意上是分組完才篩；有些最佳化器會自動搬到 `WHERE`，但不保證。應該直接放 `WHERE`。
- 追問：沒有 `GROUP BY` 可以用 `HAVING` 嗎？→ 可以，整張表被當成一組，例如 `SELECT COUNT(*) FROM employees HAVING COUNT(*) > 10`。SQLite 要 3.39.0 以後才允許。
- 追問：同一個查詢可以同時有 `WHERE` 和 `HAVING` 嗎？→ 可以，先 `WHERE` 篩人、再分組、再 `HAVING` 篩組（見上面「兩個一起用」的例子）。

**Q2：SQL 的執行順序是什麼？**

答：`FROM`（含 `JOIN`）→ `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `ORDER BY` → `LIMIT`。

- 追問：為什麼 `ORDER BY` 能用別名、`WHERE` 不行？→ `ORDER BY` 在 `SELECT` 之後執行，別名已經存在；`WHERE` 在 `SELECT` 之前。
- 追問：資料庫真的照這個順序執行嗎？→ 這是邏輯順序，最佳化器可以重排（例如先用索引套用條件、把條件推進子查詢），但結果必須和邏輯順序一致。
- 追問：`DISTINCT` 在哪一步？→ `SELECT` 之後、`ORDER BY` 之前。

**Q3：`COUNT(*)`、`COUNT(1)`、`COUNT(欄位)` 差在哪？**

答：`COUNT(*)` 和 `COUNT(1)` 都是數列數，結果一樣；`COUNT(*)` 是標準寫法、意圖最清楚。`COUNT(欄位)` 只數該欄不是 `NULL` 的列。

- 追問：怎麼數「有幾個不同的部門」？→ `COUNT(DISTINCT dept_id)`，也會跳過 `NULL`。
- 追問：`AVG(salary)` 和 `SUM(salary) / COUNT(*)` 一樣嗎？→ 不一樣。`AVG` 的分母不含 `NULL`，`COUNT(*)` 含，有 `NULL` 時後者比較小（第 4 章）。

**Q4：`SELECT` 裡放了沒在 `GROUP BY` 的欄位會怎樣？**

答：標準 SQL 不允許，PostgreSQL、SQL Server、MySQL（預設 `ONLY_FULL_GROUP_BY`）會報錯；SQLite 和舊版 MySQL 不報錯，但會從組裡任選一列的值，結果不可靠。

- 追問：為什麼標準不允許？→ 一組有多列，每列這個欄位的值可能不同，資料庫不知道要顯示哪一個。
- 追問：那要怎麼拿到「每組最大值那一列的其他欄位」？→ 子查詢比對每組最大值、或 `RANK()` 視窗函式（第 8 章）。

---

## 20 秒口答

先看面試官的問題，自己講一次、控制在 20 秒內，再對照下面的回答。

面試官：常用的聚合函式有哪些？遇到 NULL 怎麼處理？

聚合函式是把很多列壓成一個值，最常用的是 COUNT、SUM、AVG、MAX、MIN。除了 COUNT 星號以外，它們都會跳過 NULL。例如有一個人薪水是 NULL，AVG 的分母就不會算他，COUNT 薪水欄位也會少一。

面試官：GROUP BY 是做什麼的？

GROUP BY 是把分組欄位相同的列放在同一組，再對每一組各算一次聚合函式。所以結果是一組一列，不是一人一列。例如依部門分組算人數和平均薪水，五個部門就得到五列，部門是 NULL 的人也會自成一組。

面試官：HAVING 是什麼？

HAVING 是分組之後的篩選，可以用聚合函式當條件。它和 WHERE 的差別在於篩的是組而不是原始的列。例如要找人數三人以上的部門，就要在 GROUP BY 之後用 HAVING COUNT 星號大於等於三。

面試官：WHERE 和 HAVING 差在哪？

WHERE 在分組前篩列，決定哪些資料參加計算；HAVING 在分組後篩組，決定哪些組留下。所以聚合條件只能放 HAVING，其他條件放 WHERE，越早減少資料越好。例如先用 WHERE 留下 2021 年前到職的人，再用 HAVING 留下平均超過十萬的部門。

面試官：SQL 的執行順序是什麼？

SQL 是用 SELECT 開頭寫，但邏輯執行順序是 FROM、WHERE、GROUP BY、HAVING、SELECT、ORDER BY、LIMIT。後面的步驟才看得到前面步驟的結果，所以很多錯誤都能用它解釋。例如 ORDER BY 在 SELECT 之後，所以能用 SELECT 的別名排序。

面試官：為什麼 WHERE 不能用聚合函式和 SELECT 的別名？

WHERE 不能用聚合函式，因為 WHERE 執行時還沒分組；標準 SQL 的 WHERE 也不能用 SELECT 的別名，因為 SELECT 還沒執行。所以聚合條件改用 HAVING，別名就重寫運算式或包子查詢。例如在 WHERE 寫 COUNT 大於三，SQLite 會直接報錯。

面試官：SELECT 可以放不在 GROUP BY 裡的欄位嗎？

SELECT 裡放了不在 GROUP BY、也不在聚合函式裡的欄位，標準 SQL 不允許，因為一組有很多列，不知道該顯示哪個值。PostgreSQL 和 SQL Server 會報錯，SQLite 不報錯但會隨便挑一列。例如依部門分組卻選了姓名，名字和平均薪水毫無關係。

---

## 練習題

**1.** 全公司有幾位員工？其中有薪水資料的有幾位？平均薪水是多少（四捨五入到整數）？

<details>
<summary>答案</summary>

```sql
SELECT COUNT(*)              AS employees,
       COUNT(salary)         AS with_salary,
       ROUND(AVG(salary), 0) AS avg_salary
FROM employees;
```

<!-- output -->
| employees | with_salary | avg_salary |
|---|---|---|
| 13 | 12 | 97917.0 |

（1 列）
<!-- /output -->

`ROUND(x, 0)` 在 SQLite 回傳的是浮點數，所以顯示成 `97917.0`。

</details>

**2.** 列出每個部門（`dept_id`）的人數，依人數由多到少排序，同人數依 `dept_id` 排序。

<details>
<summary>答案</summary>

```sql
SELECT dept_id, COUNT(*) AS headcount
FROM employees
GROUP BY dept_id
ORDER BY headcount DESC, dept_id;
```

<!-- output -->
| dept_id | headcount |
|---|---|
| 1 | 4 |
| 3 | 4 |
| 2 | 3 |
| NULL | 1 |
| 4 | 1 |

（5 列）
<!-- /output -->

</details>

**3.** 找出「最高薪和最低薪差距超過 20000」的部門，列出部門 id 和差距。

<details>
<summary>答案</summary>

```sql
SELECT dept_id, MAX(salary) - MIN(salary) AS salary_gap
FROM employees
GROUP BY dept_id
HAVING MAX(salary) - MIN(salary) > 20000;
```

<!-- output -->
| dept_id | salary_gap |
|---|---|
| 1 | 55000 |

（1 列）
<!-- /output -->

Sales 的差距剛好是 20000，題目說「超過」所以不包含。面試時遇到邊界，先確認是 `>` 還是 `>=`。

</details>

**4.** 統計每一年的到職人數，只列出到職人數 2 人以上的年份。

<details>
<summary>答案</summary>

```sql
SELECT strftime('%Y', hire_date) AS hire_year, COUNT(*) AS hires
FROM employees
GROUP BY strftime('%Y', hire_date)
HAVING COUNT(*) >= 2
ORDER BY hire_year;
```

<!-- output -->
| hire_year | hires |
|---|---|
| 2018 | 2 |
| 2019 | 2 |
| 2020 | 3 |
| 2021 | 2 |
| 2023 | 2 |
| 2024 | 2 |

（6 列）
<!-- /output -->

每一年剛好都至少 2 人，所以全部年份都列出來了；改成 `>= 3` 就只剩 2020。

</details>

**5.** 只看 2021 年以前到職的員工，找出平均薪水高於 100000 的部門，列出部門 id、計算到的人數和平均薪水。

<details>
<summary>答案</summary>

```sql
SELECT dept_id,
       COUNT(*)              AS counted,
       ROUND(AVG(salary), 2) AS avg_salary
FROM employees
WHERE hire_date < '2021-01-01'
GROUP BY dept_id
HAVING AVG(salary) > 100000;
```

<!-- output -->
| dept_id | counted | avg_salary |
|---|---|---|
| 1 | 3 | 130000.0 |
| 2 | 2 | 117500.0 |

（2 列）
<!-- /output -->

「2021 年以前到職」是對**人**的條件 → `WHERE`；「平均薪水高於 10 萬」是對**組**的條件 → `HAVING`。

</details>

---

[← 上一章：查詢基礎](01-query-basics.md) · [回目錄](../README.md) · [下一章：JOIN →](03-join.md)
