# 第 2 章 聚合與分組【必考】

> **一句話重點**：`GROUP BY` 把列分組，聚合函式把每組壓成一個值；`WHERE` 在分組**前**篩列，`HAVING` 在分組**後**篩組。看懂「執行順序」就能解釋這章所有的錯誤訊息。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 2.1 | [五個聚合函式](#21-五個聚合函式必考) | 【必考】 | `COUNT(*)` 以外都跳過 `NULL`；自己算平均小心整數除法 |
| 2.2 | [GROUP BY](#22-group-by必考) | 【必考】 | 分組欄位相同的列放一組，每組算一次聚合，結果一組一列 |
| 2.3 | [HAVING](#23-having必考) | 【必考】 | 分組後的篩選，可以用聚合函式當條件 |
| 2.4 | [WHERE vs HAVING](#24-where-vs-having必考) | 【必考】 | `WHERE` 決定誰參加計算，`HAVING` 決定哪些組留下 |
| 2.5 | [書寫順序 vs 執行順序](#25-書寫順序-vs-執行順序必考) | 【必考】 | From → Where → Group → Having → Select → Order → Limit |
| 2.6 | [WHERE 不能用聚合函式和 SELECT 別名](#26-where-不能用聚合函式和-select-別名必考) | 【必考】 | `WHERE` 執行時還沒分組、也還沒算出別名 |
| 2.7 | [SELECT 裡放了不在 GROUP BY 的欄位](#27-select-裡放了不在-group-by-的欄位常考) | 【常考】 | 標準 SQL 不允許；SQLite 能跑，但值是任選一列的 |

---

## 2.1 五個聚合函式【必考】

### 題目

算出全公司的員工數、有薪水資料的人數、薪水總和、平均薪水、最高和最低薪水。

### 解法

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

<details>
<summary>說明</summary>

| 函式 | 作用 | 遇到 `NULL` |
|---|---|---|
| `COUNT(*)` | 數列數 | 每一列都算 |
| `COUNT(欄位)` | 數「該欄不是 `NULL`」的列 | 跳過 |
| `SUM(欄位)` | 加總 | 跳過 |
| `AVG(欄位)` | 平均 = 非 `NULL` 值的總和 ÷ 非 `NULL` 的個數 | 跳過（分母也不算它） |
| `MAX(欄位)` / `MIN(欄位)` | 最大 / 最小，數字、字串、日期都能用 | 跳過 |

13 個人裡 Henry 的薪水是 `NULL`，所以 `COUNT(salary)` 是 12，平均是「12 個人的總和 ÷ 12」。`NULL` 的細節在[第 4 章](04-null.md)。

`'YYYY-MM-DD'` 字串的大小順序就是日期順序，所以 `MIN` / `MAX` 可以直接用在日期：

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

</details>

<details>
<summary>常見錯誤</summary>

**自己算平均，被整數除法截斷**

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

`SUM / COUNT` 兩邊都是整數，SQLite、PostgreSQL、SQL Server 的「整數 ÷ 整數」都會捨去小數，所以少了 .67。算比例（例如「佔全體幾 %」）時最常踩到，結果直接變 0。先把其中一邊變成小數：`1.0 * SUM(salary) / COUNT(salary)`。各資料庫的除法差異見 [dialects.md](../dialects.md#6-整數除法與-avg)。

</details>

<details>
<summary>口答與追問</summary>

**面試官：常用的聚合函式有哪些？遇到 NULL 怎麼處理？**

聚合函式是把很多列壓成一個值，最常用的是 COUNT、SUM、AVG、MAX、MIN。除了 COUNT 星號以外，它們都會跳過 NULL。例如有一個人薪水是 NULL，AVG 的分母就不會算他，COUNT 薪水欄位也會少一。

- 追問：`COUNT(*)` 和 `COUNT(1)` 差在哪？→ 都是數列數，結果一樣；`COUNT(*)` 是標準寫法、意圖最清楚。
- 追問：怎麼數「有幾個不同的部門」？→ `COUNT(DISTINCT dept_id)`，也會跳過 `NULL`。
- 追問：`AVG(salary)` 和 `SUM(salary) / COUNT(*)` 一樣嗎？→ 不一樣。`AVG` 的分母不含 `NULL`，`COUNT(*)` 含，有 `NULL` 時後者比較小（[第 4 章](04-null.md)）。

</details>

---

## 2.2 GROUP BY【必考】

### 題目

列出每個部門（`dept_id`）的人數和平均薪水（四捨五入到小數兩位）。

### 解法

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

<details>
<summary>說明</summary>

```text
SELECT 分組欄位, 聚合函式(...)
FROM 資料表
GROUP BY 分組欄位;
```

- `dept_id` 是 `NULL` 的人（Mike）自己成一組：`GROUP BY` 把所有 `NULL` 視為同一組。
- 第 2 組有 3 個人，但 Henry 沒有薪水，平均只算 Frank 和 Grace：(110000 + 125000) / 2 = 117500。

</details>

<details>
<summary>口答與追問</summary>

**面試官：GROUP BY 是做什麼的？**

GROUP BY 是把分組欄位相同的列放在同一組，再對每一組各算一次聚合函式。所以結果是一組一列，不是一人一列。例如依部門分組算人數和平均薪水，五個部門就得到五列，部門是 NULL 的人也會自成一組。

- 追問：要顯示部門名稱呢？→ JOIN `departments`，`GROUP BY` 加上 `dept_name`（[第 3 章](03-join.md)）。

</details>

---

## 2.3 HAVING【必考】

### 題目

找出人數 3 人以上的部門，列出 `dept_id` 和人數。

### 解法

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

<details>
<summary>說明</summary>

`HAVING` 是「分組之後」的 `WHERE`，可以用聚合函式當條件。

</details>

<details>
<summary>常見錯誤</summary>

**在 `WHERE` 裡用聚合函式**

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

`WHERE` 執行時還沒分組，沒有「組的人數」可以算（2.6）。

</details>

<details>
<summary>口答與追問</summary>

**面試官：HAVING 是什麼？**

HAVING 是分組之後的篩選，可以用聚合函式當條件。它和 WHERE 的差別在於篩的是組而不是原始的列。例如要找人數三人以上的部門，就要在 GROUP BY 之後用 HAVING COUNT 星號大於等於三。

- 追問：沒有 `GROUP BY` 可以用 `HAVING` 嗎？→ 可以，整張表被當成一組，例如 `SELECT COUNT(*) FROM employees HAVING COUNT(*) > 10`。SQLite 要 3.39.0 以後才允許。
- 追問：可以寫 `HAVING headcount >= 3` 嗎？→ SQLite、MySQL 可以；PostgreSQL、SQL Server 不行，寫完整的 `COUNT(*)` 最保險（[dialects.md](../dialects.md#9-select-別名能用在哪裡)）。

</details>

---

## 2.4 WHERE vs HAVING【必考】

### 題目

只算 2021 年以前到職的人，找出平均薪水超過 10 萬的部門。

### 解法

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

<details>
<summary>說明</summary>

| | `WHERE` | `HAVING` |
|---|---|---|
| 篩什麼 | 篩**列**（原始資料） | 篩**組**（分組後的結果） |
| 什麼時候執行 | `GROUP BY` 之前 | `GROUP BY` 之後 |
| 能用聚合函式嗎 | ❌ 不能 | ✅ 可以 |
| 一句話 | 哪些資料要參加計算 | 算完之後哪些組要留下 |

「2021 年以前到職」是對**人**的條件 → `WHERE`；「平均薪水超過 10 萬」是對**組**的條件 → `HAVING`。

</details>

<details>
<summary>常見錯誤</summary>

**把非聚合條件寫在 `HAVING`**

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

結果是對的，但語意上變成「所有部門都分組算完，再丟掉不要的組」。SQLite（3.19.0 起）的最佳化器會自動把這種只用到分組欄位的條件搬到 `WHERE`，但不是每個資料庫、每種寫法都保證會這樣做。和聚合無關的條件直接放 `WHERE`（`WHERE dept_id IN (1, 2)`），意圖清楚，也確定在分組前就減少資料量。

</details>

<details>
<summary>口答與追問</summary>

**面試官：WHERE 和 HAVING 差在哪？**

WHERE 在分組前篩列，決定哪些資料參加計算；HAVING 在分組後篩組，決定哪些組留下。所以聚合條件只能放 HAVING，其他條件放 WHERE，越早減少資料越好。例如先用 WHERE 留下 2021 年前到職的人，再用 HAVING 留下平均超過十萬的部門。

- 追問：把到職日的條件移到 `HAVING` 可以嗎？→ `HAVING` 裡不能直接用沒分組的 `hire_date`（標準 SQL 會報錯）；而且語意也不同：`WHERE` 決定誰參加計算。

</details>

---

## 2.5 書寫順序 vs 執行順序【必考】

### 題目

面試官：SQL 的執行順序是什麼？

### 口答

SQL 是用 SELECT 開頭寫，但邏輯執行順序是 FROM、WHERE、GROUP BY、HAVING、SELECT、ORDER BY、LIMIT。後面的步驟才看得到前面步驟的結果，所以很多錯誤都能用它解釋。例如 ORDER BY 在 SELECT 之後，所以能用 SELECT 的別名排序。

### 示範

**`ORDER BY` 用 `SELECT` 的別名排序**

```sql
SELECT dept_id,
       COUNT(*)    AS headcount,
       SUM(salary) AS total_salary
FROM employees
WHERE dept_id IS NOT NULL
GROUP BY dept_id
ORDER BY total_salary DESC;
```

<!-- output -->
| dept_id | headcount | total_salary |
|---|---|---|
| 1 | 4 | 485000 |
| 3 | 4 | 320000 |
| 2 | 3 | 235000 |
| 4 | 1 | 75000 |

（4 列）
<!-- /output -->

<details>
<summary>說明</summary>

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

| 現象 | 原因 |
|---|---|
| `WHERE` 不能用聚合函式 | `WHERE`（2）在 `GROUP BY`（3）之前，這時還沒有「組」可以算 |
| `WHERE` 不能用 `SELECT` 的別名（標準 SQL） | `WHERE`（2）在 `SELECT`（5）之前，別名還沒產生 |
| `ORDER BY` 可以用別名、也可以用聚合 | `ORDER BY`（6）在 `SELECT`（5）之後 |
| `HAVING` 可以用聚合函式 | `HAVING`（4）在 `GROUP BY`（3）之後 |
| 視窗函式不能放在 `WHERE` | 視窗函式在 `SELECT` 階段才算，要包一層子查詢或 CTE（[第 7 章](07-window-functions.md)） |
| `LIMIT` 取的是排序後的前 n 列 | `LIMIT`（7）最後才做 |

</details>

<details>
<summary>追問</summary>

- 追問：資料庫真的照這個順序執行嗎？→ 這是**邏輯**順序，最佳化器可以重排（例如先用索引套用條件、把條件推進子查詢），但結果必須和照邏輯順序算出來的一樣。

</details>

---

## 2.6 WHERE 不能用聚合函式和 SELECT 別名【必考】

### 題目

找出年薪（`salary * 12`）超過 140 萬的人，列出姓名和年薪。

### 解法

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

<details>
<summary>說明</summary>

`WHERE` 執行時 `SELECT` 還沒算出別名，也還沒分組（2.5 的執行順序）。所以：

- 聚合條件改用 `HAVING`（2.3）。
- 別名在 `WHERE` 裡重寫一次運算式，或包一層子查詢（[第 5 章](05-subquery-cte.md)）。

</details>

<details>
<summary>常見錯誤</summary>

**在 `WHERE` 裡用 `SELECT` 的別名**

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

**SQLite 會執行成功**，這是 SQLite 自己放寬的規則。標準 SQL、PostgreSQL、MySQL、SQL Server 都會報錯，說找不到 `annual` 這個欄位。面試時不知道對方用哪個資料庫，就照標準寫。各資料庫的別名規則見 [dialects.md](../dialects.md#9-select-別名能用在哪裡)。

</details>

<details>
<summary>口答與追問</summary>

**面試官：為什麼 WHERE 不能用聚合函式和 SELECT 的別名？**

WHERE 不能用聚合函式，因為 WHERE 執行時還沒分組；標準 SQL 的 WHERE 也不能用 SELECT 的別名，因為 SELECT 還沒執行。所以聚合條件改用 HAVING，別名就重寫運算式或包子查詢。例如在 WHERE 寫 COUNT 大於三，SQLite 會直接報錯。

</details>

---

## 2.7 SELECT 裡放了不在 GROUP BY 的欄位【常考】

### 題目

面試官：`SELECT` 可以放不在 `GROUP BY` 裡的欄位嗎？例如想要「每個部門的平均薪水，順便列出員工姓名」，寫成 `SELECT dept_id, name, AVG(salary) ... GROUP BY dept_id`。

### 口答

SELECT 裡放了不在 GROUP BY、也不在聚合函式裡的欄位，標準 SQL 不允許，因為一組有很多列，不知道該顯示哪個值。PostgreSQL 和 SQL Server 會報錯，SQLite 不報錯但會隨便挑一列。例如依部門分組卻選了姓名，名字和平均薪水毫無關係。

### 示範

**SQLite 會執行，但 `name` 是任選一列的值**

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

**搭配 `MAX()`：看起來像「最高薪的人」，但同分的人被吃掉**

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

<details>
<summary>說明</summary>

- 每組有好幾個人，第一段的 `name` 只是從組裡挑一列的值（這裡剛好是每組第一個人），和平均薪水毫無關係。SQLite 稱這種欄位為 bare column。
- SQLite 的特例：搭配 `MAX()` 或 `MIN()` 時，這個欄位會取自最大 / 最小值那一列。但 Sales 的 Ivy 和 Jack 同樣是 90000，第二段只出現 Ivy；換到其他資料庫也直接報錯。**不要依賴這個行為**。
- PostgreSQL、SQL Server、MySQL 5.7.5 之後的預設設定（`ONLY_FULL_GROUP_BY`）都會報錯，各家的錯誤訊息見 [dialects.md](../dialects.md#8-group-by-的嚴格程度)。
- 想清楚要的是什麼：要每個部門的統計值，`SELECT` 只放分組欄位和聚合函式（2.2）；要「每個部門最高薪的是誰」，是另一個問題，見 [8.2](08-classic-problems.md#82-每個部門薪水最高的人必考)。

</details>

<details>
<summary>追問</summary>

- 追問：那要怎麼拿到「每組最大值那一列的其他欄位」？→ 子查詢算出每組最大值再 JOIN 回來比對，或 `RANK()` 視窗函式（[8.2](08-classic-problems.md#82-每個部門薪水最高的人必考)）。

</details>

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

`GROUP BY` 可以用運算式分組。`strftime('%Y', ...)` 是 SQLite 取年份的寫法，其他資料庫是 `YEAR()` 或 `EXTRACT()`，見 [dialects.md](../dialects.md#3-日期函式)。每一年剛好都至少 2 人，所以全部年份都列出來了；改成 `>= 3` 就只剩 2020。

</details>

**5.** 只看 2020 年（含）以後到職的員工，找出平均薪水超過 9 萬的部門，列出部門 id、計入的人數、平均薪水。

<details>
<summary>答案</summary>

```sql
SELECT dept_id,
       COUNT(*)              AS counted,
       ROUND(AVG(salary), 2) AS avg_salary
FROM employees
WHERE hire_date >= '2020-01-01'
GROUP BY dept_id
HAVING AVG(salary) > 90000
ORDER BY dept_id;
```

<!-- output -->
| dept_id | counted | avg_salary |
|---|---|---|
| 1 | 2 | 107500.0 |
| 2 | 2 | 125000.0 |

（2 列）
<!-- /output -->

Data 計入 2 人（Grace、Henry），但平均只用 Grace 的薪水，因為 Henry 是 `NULL`。`counted` 想要只算有薪水的人，就改成 `COUNT(salary)`。

</details>

---

[← 上一章：查詢基礎](01-query-basics.md) · [回目錄](../README.md) · [下一章：JOIN →](03-join.md)
