# 第 5 章 子查詢與 CTE【常考】

> **一句話重點**：子查詢就是「先算出一個中間結果，再拿來用」；放在 `WHERE` 當條件、放在 `FROM` 當一張暫時的表，或用 `WITH`（CTE）先取好名字，讓複雜查詢一段一段讀得懂。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 5.1 | [WHERE 裡的子查詢](#51-where-裡的子查詢常考) | 【常考】 | 先算出一個值再拿來比；純量子查詢只能回傳一列 |
| 5.2 | [IN vs EXISTS](#52-in-vs-exists常考) | 【常考】 | `IN` 看值在不在清單裡，`EXISTS` 看有沒有任何一列；否定版用 `NOT EXISTS` |
| 5.3 | [相關子查詢](#53-相關子查詢常考) | 【常考】 | 子查詢引用外層的欄位；內外層都要取別名 |
| 5.4 | [FROM 裡的子查詢（derived table）](#54-from-裡的子查詢derived-table常考) | 【常考】 | 把查詢結果當成暫時的表，外層可以直接用內層的別名 |
| 5.5 | [WITH（CTE）](#55-withcte常考) | 【常考】 | 先幫子查詢取名字，由上往下讀；後面的 CTE 可以引用前面的 |
| 5.6 | [同一題：子查詢 vs JOIN](#56-同一題子查詢-vs-join常考) | 【常考】 | 只篩選用 `IN` / `EXISTS`；需要另一張表的欄位才 JOIN，一對多要去重 |

---

## 5.1 WHERE 裡的子查詢【常考】

### 題目

找出薪水高於全公司平均的員工。

### 解法

```sql
SELECT name, salary
FROM employees
WHERE salary > (SELECT AVG(salary) FROM employees)
ORDER BY salary DESC;
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Grace Liu | 125000 |
| Bob Lin | 120000 |
| Carol Wu | 120000 |
| Frank Huang | 110000 |

（5 列）
<!-- /output -->

<details>
<summary>說明</summary>

不能直接寫 `WHERE salary > AVG(salary)`：`WHERE` 執行時還沒有聚合（[2.6](02-aggregation-grouping.md#26-where-不能用聚合函式和-select-別名必考)），所以用子查詢先把平均算好（一個值），再拿每個人的薪水和它比。

| 位置 | 回傳的形狀 | 例子 |
|---|---|---|
| `WHERE x > (子查詢)` | 一個值（純量子查詢） | 薪水高於全公司平均 |
| `WHERE x IN (子查詢)` | 一欄、多列 | 部門在 Taipei 的員工 |
| `WHERE EXISTS (子查詢)` | 有沒有任何列 | 至少有一個專案的部門 |
| `FROM (子查詢) AS t` | 一張表 | 先算各部門平均，再篩選 |
| `SELECT (子查詢) AS col` | 每列一個值 | 每個人旁邊列出公司平均 |

子查詢放在 `SELECT` 裡，可以把那個值顯示在每一列旁邊：

```sql
SELECT name,
       salary,
       (SELECT ROUND(AVG(salary), 2) FROM employees) AS company_avg
FROM employees
WHERE dept_id = 1;
```

<!-- output -->
| name | salary | company_avg |
|---|---|---|
| Alice Chen | 150000 | 97916.67 |
| Bob Lin | 120000 | 97916.67 |
| Carol Wu | 120000 | 97916.67 |
| David Lee | 95000 | 97916.67 |

（4 列）
<!-- /output -->

</details>

<details>
<summary>常見錯誤</summary>

**純量子查詢回傳了不只一列**

題目：「找出薪水比 Data 部門**每個人**都高的員工。」

```sql
SELECT name, salary
FROM employees
WHERE salary > (SELECT salary FROM employees WHERE dept_id = 2);
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Bob Lin | 120000 |
| Carol Wu | 120000 |
| Grace Liu | 125000 |

（4 列）
<!-- /output -->

**SQLite 不報錯**：它直接拿子查詢的**第一列**（Frank 的 110000）來比，所以 Bob、Carol、Grace 都被選進來了，但 Grace 自己就在 Data、Bob 和 Carol 也沒有比 Grace 高。PostgreSQL 的文件明確規定這是錯誤（"It is an error to use a query that returns more than one row ... as a scalar subquery"），MySQL 也會報 `Subquery returns more than 1 row`。

先想清楚「比誰高」：比**每個人**都高 → 和最大值比（`MAX` 會跳過 Henry 的 `NULL`）：

```sql
SELECT name, salary
FROM employees
WHERE salary > (SELECT MAX(salary) FROM employees WHERE dept_id = 2);
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |

（1 列）
<!-- /output -->

如果題目是「比 Data **任何一個人**高」，就改成和 `MIN` 比。

</details>

<details>
<summary>口答與追問</summary>

**面試官：WHERE 裡的子查詢通常怎麼用？**

WHERE 裡最常見的是純量子查詢，先算出一個值，再拿每一列來比。因為 WHERE 執行時還沒聚合，不能直接寫薪水大於 AVG，所以要用子查詢先算好平均。例如找薪水高於全公司平均的員工。

</details>

---

## 5.2 IN vs EXISTS【常考】

### 題目

找出「至少有一位員工薪水超過 12 萬」的部門，用 `IN` 和 `EXISTS` 各寫一次。

### 解法

**IN**

```sql
SELECT dept_name FROM departments
WHERE dept_id IN (SELECT dept_id FROM employees WHERE salary > 120000)
ORDER BY dept_id;
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |

（2 列）
<!-- /output -->

**EXISTS**

```sql
SELECT d.dept_name FROM departments d
WHERE EXISTS (
    SELECT 1 FROM employees e
    WHERE e.dept_id = d.dept_id AND e.salary > 120000
)
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |

（2 列）
<!-- /output -->

<details>
<summary>說明</summary>

`IN` 問的是：值在不在子查詢回傳的那一欄裡。`EXISTS` 問的是：子查詢**有沒有回傳任何一列**，不在乎回傳什麼，所以習慣寫 `SELECT 1`（寫 `SELECT *` 也一樣）。

| | `IN` | `EXISTS` |
|---|---|---|
| 問的問題 | 這個值在不在清單裡？ | 有沒有任何一列符合？ |
| 子查詢 | 回傳一欄，通常和外層無關 | 通常是相關子查詢（引用外層的欄位，5.3） |
| 否定版遇到 `NULL` | `NOT IN` 一遇到 `NULL` 就 0 列（[4.6](04-null.md#46-not-in-遇到-null必考)） | `NOT EXISTS` 不受影響 |
| 效能 | 常聽到「外大用 `EXISTS`、內大用 `IN`」，但最佳化器可能把兩者改寫成相同的計畫，實際以 `EXPLAIN` 為準 | 同左 |

凡是「找不存在的」，預設寫 `NOT EXISTS`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：IN 和 EXISTS 差在哪？**

IN 是檢查值在不在子查詢回傳的清單裡，EXISTS 是檢查子查詢有沒有回傳任何一列。最大的差別在否定版，NOT IN 只要子查詢有一個 NULL 就整個失效，NOT EXISTS 不受影響。所以要找沒有員工的部門，我會預設用 NOT EXISTS。

</details>

---

## 5.3 相關子查詢【常考】

### 題目

找出薪水高於**自己部門**平均的員工。

### 解法

```sql
SELECT e.name, e.dept_id, e.salary
FROM employees e
WHERE e.salary > (
    SELECT AVG(e2.salary)
    FROM employees e2
    WHERE e2.dept_id = e.dept_id      -- 引用外層的 e.dept_id
)
ORDER BY e.emp_id;
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Alice Chen | 1 | 150000 |
| Grace Liu | 2 | 125000 |
| Ivy Chang | 3 | 90000 |
| Jack Wang | 3 | 90000 |

（4 列）
<!-- /output -->

<details>
<summary>說明</summary>

子查詢裡引用了**外層的欄位**，所以概念上外層的每一列都要重算一次子查詢。

- Alice（Engineering 平均 121250）、Grace（Data 平均 117500）、Ivy 和 Jack（Sales 平均 80000）。
- Mike 沒有部門：`e2.dept_id = NULL` 一列都對不到，平均是 `NULL`，比較結果是 UNKNOWN，不會被選到。
- 同一題也可以先用 CTE 算好每個部門的平均，再 JOIN 回來比（練習 4 是相反的「低於」版本）。

</details>

<details>
<summary>常見錯誤</summary>

**相關子查詢沒有加外層別名**

兩邊都寫 `dept_id`，沒有指定是哪一層的：

```sql
SELECT name, dept_id, salary
FROM employees
WHERE salary > (
    SELECT AVG(salary) FROM employees WHERE dept_id = dept_id
)
ORDER BY emp_id;
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Alice Chen | 1 | 150000 |
| Bob Lin | 1 | 120000 |
| Carol Wu | 1 | 120000 |
| Frank Huang | 2 | 110000 |
| Grace Liu | 2 | 125000 |

（5 列）
<!-- /output -->

不會報錯，但結果是「高於**全公司**平均」的人：子查詢裡的 `dept_id = dept_id` 兩邊都被解讀成**內層**的欄位，變成「自己等於自己」，等於沒有條件。Ivy 和 Jack 應該要在結果裡卻不見了。外層、內層要各取別名，條件寫成 `內層.欄位 = 外層.欄位`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：什麼是相關子查詢？**

相關子查詢是子查詢引用了外層的欄位，概念上外層每一列都要重算一次。它適合和自己所屬群組比較的問題，但內外層都要取別名，不然會變成自己比自己。例如薪水高於自己部門平均，要用外層員工的部門去算平均。

- 追問：資料量大時有什麼問題？怎麼改寫？→ 可能變成「外層列數 × 子查詢成本」。可以先用 `GROUP BY` 聚合成 derived table / CTE 再 JOIN，或用視窗函式 `AVG(salary) OVER (PARTITION BY dept_id)`（[第 7 章](07-window-functions.md)）。
- 追問：最佳化器一定會逐列重算嗎？→ 不一定，很多資料庫會把它改寫成 JOIN；「逐列重算」是理解語意的方式。

</details>

---

## 5.4 FROM 裡的子查詢（derived table）【常考】

### 題目

先算出每個部門的平均薪水，再從這個結果裡挑出平均超過 10 萬的部門。

### 解法

```sql
SELECT dept_id, avg_salary
FROM (
    SELECT dept_id, ROUND(AVG(salary), 2) AS avg_salary
    FROM employees
    GROUP BY dept_id
) AS dept_avg
WHERE avg_salary > 100000;
```

<!-- output -->
| dept_id | avg_salary |
|---|---|
| 1 | 121250.0 |
| 2 | 117500.0 |

（2 列）
<!-- /output -->

<details>
<summary>說明</summary>

把子查詢的結果當成一張暫時的表，後面可以 `WHERE`、`JOIN` 它。外層看到的是一張已經算好的表，所以可以直接用 `avg_salary`，這也解決了「`WHERE` 不能用 `SELECT` 別名」的問題（2.6）。

</details>

<details>
<summary>口答與追問</summary>

**面試官：FROM 裡的子查詢是做什麼的？**

FROM 裡的子查詢是把查詢結果當成一張暫時的表，外層可以再篩選或 JOIN 它。它常用在先聚合再處理的情況，外層也能直接用內層取的別名。例如先在子查詢算出各部門平均薪水，外層再篩出平均超過十萬的部門。

</details>

---

## 5.5 WITH（CTE）【常考】

### 題目

用 CTE 算出每個部門的薪水總額，以及佔全公司（有部門的員工）薪水總額的百分比。

### 解法

```sql
WITH dept_total AS (
    SELECT dept_id, SUM(salary) AS total
    FROM employees
    WHERE dept_id IS NOT NULL
    GROUP BY dept_id
),
company AS (
    SELECT SUM(total) AS grand_total FROM dept_total
)
SELECT d.dept_name,
       t.total,
       ROUND(100.0 * t.total / c.grand_total, 1) AS pct
FROM dept_total t
JOIN departments d ON d.dept_id = t.dept_id
CROSS JOIN company c
ORDER BY pct DESC;
```

<!-- output -->
| dept_name | total | pct |
|---|---|---|
| Engineering | 485000 | 43.5 |
| Sales | 320000 | 28.7 |
| Data | 235000 | 21.1 |
| HR | 75000 | 6.7 |

（4 列）
<!-- /output -->

<details>
<summary>先問清楚</summary>

「佔全公司」的分母要不要含沒有部門的 Mike？這裡照題目排除了，答題時要主動說明分母的口徑。

</details>

<details>
<summary>說明</summary>

CTE（Common Table Expression）= 先幫子查詢取名字，再像表一樣使用。多個 CTE 用逗號接起來，後面的可以引用前面的：這裡 `company` 引用了 `dept_total`，每個 CTE 是一個步驟。

| | 子查詢 | CTE |
|---|---|---|
| 可讀性 | 巢狀，要由內往外讀 | 由上往下讀，每段有名字 |
| 重複使用 | 同一段要寫兩次 | 同一個查詢裡可以引用多次 |
| 遞迴 | 不行 | `WITH RECURSIVE` 可以走階層（例如整個組織樹） |
| 支援度 | 全部 | SQLite 3.8.3+、MySQL 8.0+、PostgreSQL、SQL Server |

</details>

<details>
<summary>口答與追問</summary>

**面試官：CTE 是什麼？有什麼好處？**

CTE 是用 WITH 先幫子查詢取名字，後面就能像表一樣使用它。好處是由上往下讀、同一段可以引用多次，還能用 WITH RECURSIVE 處理階層資料。例如先定義各部門平均薪水的 CTE，再拿員工表 JOIN 它，找出高於部門平均的人。

- 追問：CTE 和子查詢效能一樣嗎？→ 看資料庫。PostgreSQL 的文件寫明：沒有副作用、非遞迴、只被引用一次的 CTE 會被併進主查詢一起最佳化；被引用多次則預設只算一次，可以用 `MATERIALIZED` / `NOT MATERIALIZED` 控制。
- 追問：CTE 和 View 差在哪？→ CTE 只活在這一個查詢裡；View 存在資料庫中，大家都能用（[第 9 章](09-concepts.md)）。
- 追問：不用 CTE 怎麼算全公司總額？→ 視窗函式 `SUM(total) OVER ()` 直接拿到總額（[第 7 章](07-window-functions.md)）。

</details>

---

## 5.6 同一題：子查詢 vs JOIN【常考】

### 題目

列出有員工的部門，用子查詢和 JOIN 各寫一次。

### 解法

**EXISTS：每個部門最多出現一次**

```sql
SELECT d.dept_name
FROM departments d
WHERE EXISTS (SELECT 1 FROM employees e WHERE e.dept_id = d.dept_id)
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |
| Sales |
| HR |

（4 列）
<!-- /output -->

**JOIN：每個員工都會讓部門出現一次，所以要 `DISTINCT`**

```sql
SELECT DISTINCT d.dept_name
FROM departments d
JOIN employees e ON e.dept_id = d.dept_id
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |
| Sales |
| HR |

（4 列）
<!-- /output -->

<details>
<summary>說明</summary>

| 用子查詢（`IN` / `EXISTS`）比較好 | 用 JOIN 比較好 |
|---|---|
| 只是要**篩選**，結果不需要另一張表的欄位 | 結果需要**另一張表的欄位**（例如部門名稱） |
| 不想因為一對多而產生重複列 | 要對兩邊的資料一起做計算 |
| 「不存在」的問題（`NOT EXISTS`） | 同一個中間結果要和很多列配對（先聚合成 derived table 再 JOIN） |

「薪水高於自己部門平均」也是同一題兩種寫法：5.3 的相關子查詢，和練習 4 的 CTE + JOIN。

</details>

<details>
<summary>常見錯誤</summary>

**用 JOIN 篩選，結果出現重複列**

題目：「列出有帶人的主管。」

```sql
SELECT m.name
FROM employees m
JOIN employees e ON e.manager_id = m.emp_id
ORDER BY m.emp_id;
```

<!-- output -->
| name |
|---|
| Alice Chen |
| Alice Chen |
| Alice Chen |
| Alice Chen |
| Bob Lin |
| Bob Lin |
| Bob Lin |
| Frank Huang |
| Frank Huang |
| Ivy Chang |
| Ivy Chang |
| Ivy Chang |

（12 列）
<!-- /output -->

主管帶幾個人就出現幾次。只是要篩選「有沒有」，用 `EXISTS`：`WHERE EXISTS (SELECT 1 FROM employees e WHERE e.manager_id = m.emp_id)`，每位主管只出現一次。

</details>

<details>
<summary>口答與追問</summary>

**面試官：同一題用子查詢和 JOIN 都能寫，你怎麼選？**

同一題用子查詢或 JOIN 都能寫，差別在只是篩選，還是需要另一張表的欄位。只篩選就用 IN 或 EXISTS，不會產生重複列；需要另一張表的欄位才用 JOIN，一對多時要去重。例如列出有員工的部門，JOIN 要加 DISTINCT，EXISTS 則不用。

- 追問：效能哪個好？→ 不一定。最佳化器常常會把子查詢改寫成 JOIN（或 semi-join），寫法不同不代表執行計畫不同，要用 `EXPLAIN` 看。

</details>

---

## 練習題

**1.** 用 `IN` 子查詢，找出部門位在 Taichung 或 Kaohsiung 的員工。

<details>
<summary>答案</summary>

```sql
SELECT name, dept_id
FROM employees
WHERE dept_id IN (
    SELECT dept_id FROM departments WHERE location IN ('Taichung', 'Kaohsiung')
)
ORDER BY emp_id;
```

<!-- output -->
| name | dept_id |
|---|---|
| Ivy Chang | 3 |
| Jack Wang | 3 |
| Kevin Yang | 3 |
| Lily Hsu | 4 |
| Kevin Yang | 3 |

（5 列）
<!-- /output -->

</details>

**2.** 用 `EXISTS` 找出至少有一個專案的部門名稱。

<details>
<summary>答案</summary>

```sql
SELECT d.dept_name
FROM departments d
WHERE EXISTS (SELECT 1 FROM projects p WHERE p.dept_id = d.dept_id)
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |
| Sales |

（3 列）
<!-- /output -->

</details>

**3.** 找出薪水高於全公司平均，但**不是**自己部門最高薪的員工。

<details>
<summary>答案</summary>

```sql
SELECT e.name, e.dept_id, e.salary
FROM employees e
WHERE e.salary > (SELECT AVG(salary) FROM employees)
  AND e.salary < (SELECT MAX(e2.salary) FROM employees e2 WHERE e2.dept_id = e.dept_id)
ORDER BY e.salary DESC, e.name;
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Bob Lin | 1 | 120000 |
| Carol Wu | 1 | 120000 |
| Frank Huang | 2 | 110000 |

（3 列）
<!-- /output -->

第一個是一般的純量子查詢，第二個是**相關**子查詢（用到外層的 `e.dept_id`）；「不是部門最高」寫成 `< MAX(...)`。內層的 `e2.dept_id = e.dept_id` 少了別名，就會變成內層自己比自己，算出全公司最高薪。用視窗函式也可以：CTE 裡算 `AVG(salary) OVER ()` 和 `MAX(salary) OVER (PARTITION BY dept_id)`，外層比較。

</details>

**4.** 用 CTE 找出薪水**低於**自己部門平均的員工，並列出部門平均（四捨五入到整數）。

<details>
<summary>答案</summary>

```sql
WITH dept_avg AS (
    SELECT dept_id, AVG(salary) AS avg_salary
    FROM employees
    GROUP BY dept_id
)
SELECT e.name, e.dept_id, e.salary, ROUND(a.avg_salary, 0) AS dept_avg
FROM employees e
JOIN dept_avg a ON a.dept_id = e.dept_id
WHERE e.salary < a.avg_salary
ORDER BY e.emp_id;
```

<!-- output -->
| name | dept_id | salary | dept_avg |
|---|---|---|---|
| Bob Lin | 1 | 120000 | 121250.0 |
| Carol Wu | 1 | 120000 | 121250.0 |
| David Lee | 1 | 95000 | 121250.0 |
| Frank Huang | 2 | 110000 | 117500.0 |
| Kevin Yang | 3 | 70000 | 80000.0 |
| Kevin Yang | 3 | 70000 | 80000.0 |

（6 列）
<!-- /output -->

Henry（薪水 `NULL`）不會出現：`NULL < 117500` 是 UNKNOWN。

</details>

**5.** 找出人數最多的部門（如果有同樣多的，全部列出）。

<details>
<summary>答案</summary>

```sql
SELECT dept_id, COUNT(*) AS headcount
FROM employees
GROUP BY dept_id
HAVING COUNT(*) = (
    SELECT MAX(cnt)
    FROM (SELECT COUNT(*) AS cnt FROM employees GROUP BY dept_id) AS t
);
```

<!-- output -->
| dept_id | headcount |
|---|---|
| 1 | 4 |
| 3 | 4 |

（2 列）
<!-- /output -->

Engineering 和 Sales 都是 4 人。如果寫 `ORDER BY headcount DESC LIMIT 1`，只會拿到其中一個，同分的被切掉了。

</details>

---

[← 上一章：NULL](04-null.md) · [回目錄](../README.md) · [下一章：CASE WHEN 與集合運算 →](06-case-set-operations.md)
