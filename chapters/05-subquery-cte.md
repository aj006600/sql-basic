# 第 5 章 子查詢與 CTE【常考】

> **一句話重點**：子查詢就是「先算出一個中間結果，再拿來用」；放在 `WHERE` 當條件、放在 `FROM` 當一張暫時的表，或用 `WITH`（CTE）先取好名字，讓複雜查詢一段一段讀得懂。

| 考點 | 優先級 |
|---|---|
| `WHERE` 裡的子查詢（薪水高於平均的員工） | 【常考】 |
| `IN` vs `EXISTS` | 【常考】 |
| 相關子查詢（correlated subquery） | 【常考】 |
| `FROM` 裡的子查詢（derived table） | 【常考】 |
| `WITH`（CTE） | 【常考】 |
| 同一題用子查詢和 JOIN 兩種寫法對照 | 【常考】 |

---

## 語法與最小範例

### 子查詢放在哪裡

| 位置 | 回傳的形狀 | 例子 |
|---|---|---|
| `WHERE x > (子查詢)` | 一個值（純量子查詢） | 薪水高於全公司平均 |
| `WHERE x IN (子查詢)` | 一欄、多列 | 部門在 Taipei 的員工 |
| `WHERE EXISTS (子查詢)` | 有沒有任何列 | 至少有一個專案的部門 |
| `FROM (子查詢) AS t` | 一張表 | 先算各部門平均，再篩選 |
| `SELECT (子查詢) AS col` | 每列一個值 | 每個人旁邊列出公司平均 |

### WHERE 裡的子查詢：薪水高於平均【常考】

先算出平均（一個值），再拿每個人的薪水和它比：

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

為什麼不能直接寫 `WHERE salary > AVG(salary)`？因為 `WHERE` 執行時還沒有聚合（第 2 章），所以要用子查詢先把平均算好。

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

### IN vs EXISTS【常考】

`IN`：值在不在子查詢回傳的那一欄裡。

```sql
SELECT name, dept_id
FROM employees
WHERE dept_id IN (SELECT dept_id FROM departments WHERE location = 'Taipei')
ORDER BY emp_id;
```

<!-- output -->
| name | dept_id |
|---|---|
| Alice Chen | 1 |
| Bob Lin | 1 |
| Carol Wu | 1 |
| David Lee | 1 |
| Frank Huang | 2 |
| Grace Liu | 2 |
| Henry Tsai | 2 |

（7 列）
<!-- /output -->

`EXISTS`：子查詢**有沒有回傳任何一列**，不在乎回傳什麼，所以習慣寫 `SELECT 1`。

```sql
SELECT d.dept_name
FROM departments d
WHERE EXISTS (
    SELECT 1 FROM employees e
    WHERE e.dept_id = d.dept_id
      AND e.salary > 100000
);
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |

（2 列）
<!-- /output -->

| | `IN` | `EXISTS` |
|---|---|---|
| 問的問題 | 這個值在不在清單裡？ | 有沒有任何一列符合？ |
| 子查詢 | 回傳一欄，通常和外層無關 | 通常是相關子查詢（引用外層的欄位） |
| 否定版遇到 `NULL` | `NOT IN` 一遇到 `NULL` 就 0 列（第 4 章） | `NOT EXISTS` 不受影響 |
| 效能 | 常聽到「外大用 `EXISTS`、內大用 `IN`」，但最佳化器可能把兩者改寫成相同的計畫，實際以 `EXPLAIN` 為準 | 同左 |

### 相關子查詢【常考】

子查詢裡引用了**外層的欄位**，所以概念上外層的每一列都要重算一次子查詢。「薪水高於**自己部門**平均」：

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

- Alice（Engineering 平均 121250）、Grace（Data 平均 117500）、Ivy 和 Jack（Sales 平均 80000）。
- Mike 沒有部門：`e2.dept_id = NULL` 一列都對不到，平均是 `NULL`，比較結果是 UNKNOWN，不會被選到。

### FROM 裡的子查詢（derived table）【常考】

把子查詢的結果當成一張暫時的表，後面可以 `WHERE`、`JOIN` 它。也順便解決了第 2 章「`WHERE` 不能用 `SELECT` 別名」的問題：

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

外層看到的是一張已經算好的表，所以可以直接用 `avg_salary`。

### WITH（CTE）【常考】

CTE（Common Table Expression）= 先幫子查詢取名字，再像表一樣使用。上面的相關子查詢改寫成 CTE：

```sql
WITH dept_avg AS (
    SELECT dept_id, AVG(salary) AS avg_salary
    FROM employees
    GROUP BY dept_id
)
SELECT e.name, e.dept_id, e.salary, ROUND(a.avg_salary, 2) AS dept_avg
FROM employees e
JOIN dept_avg a ON e.dept_id = a.dept_id
WHERE e.salary > a.avg_salary
ORDER BY e.emp_id;
```

<!-- output -->
| name | dept_id | salary | dept_avg |
|---|---|---|---|
| Alice Chen | 1 | 150000 | 121250.0 |
| Grace Liu | 2 | 125000 | 117500.0 |
| Ivy Chang | 3 | 90000 | 80000.0 |
| Jack Wang | 3 | 90000 | 80000.0 |

（4 列）
<!-- /output -->

多個 CTE 用逗號接起來，後面的可以引用前面的：

```sql
WITH dept_stats AS (
    SELECT dept_id, COUNT(*) AS headcount, SUM(salary) AS total_salary
    FROM employees
    WHERE dept_id IS NOT NULL
    GROUP BY dept_id
),
big_depts AS (
    SELECT * FROM dept_stats WHERE headcount >= 3
)
SELECT d.dept_name, b.headcount, b.total_salary
FROM big_depts b
JOIN departments d ON d.dept_id = b.dept_id
ORDER BY b.total_salary DESC;
```

<!-- output -->
| dept_name | headcount | total_salary |
|---|---|---|
| Engineering | 4 | 485000 |
| Sales | 4 | 320000 |
| Data | 3 | 235000 |

（3 列）
<!-- /output -->

| | 子查詢 | CTE |
|---|---|---|
| 可讀性 | 巢狀，要由內往外讀 | 由上往下讀，每段有名字 |
| 重複使用 | 同一段要寫兩次 | 同一個查詢裡可以引用多次 |
| 遞迴 | 不行 | `WITH RECURSIVE` 可以走階層（例如整個組織樹） |
| 支援度 | 全部 | SQLite 3.8.3+、MySQL 8.0+、PostgreSQL、SQL Server |

### 同一題：子查詢 vs JOIN【常考】

**題目 A：「列出有員工的部門」**

子查詢（`EXISTS`）：每個部門最多出現一次。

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

JOIN：每個員工都會讓部門出現一次，所以要 `DISTINCT`。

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

**題目 B：「薪水高於自己部門平均」**：上面的相關子查詢和 CTE + JOIN 兩種寫法，結果一樣都是 Alice、Grace、Ivy、Jack。

| 用子查詢（`IN` / `EXISTS`）比較好 | 用 JOIN 比較好 |
|---|---|
| 只是要**篩選**，結果不需要另一張表的欄位 | 結果需要**另一張表的欄位**（例如部門名稱） |
| 不想因為一對多而產生重複列 | 要對兩邊的資料一起做計算 |
| 「不存在」的問題（`NOT EXISTS`） | 同一個中間結果要和很多列配對（先聚合成 derived table 再 JOIN） |

---

## 實際執行的例子

### 例 1：各部門最高薪的人（相關子查詢）

```sql
SELECT e.dept_id, e.name, e.salary
FROM employees e
WHERE e.salary = (
    SELECT MAX(e2.salary) FROM employees e2 WHERE e2.dept_id = e.dept_id
)
ORDER BY e.dept_id, e.name;
```

<!-- output -->
| dept_id | name | salary |
|---|---|---|
| 1 | Alice Chen | 150000 |
| 2 | Grace Liu | 125000 |
| 3 | Ivy Chang | 90000 |
| 3 | Jack Wang | 90000 |
| 4 | Lily Hsu | 75000 |

（5 列）
<!-- /output -->

Sales 的 Ivy 和 Jack 同樣是最高薪，兩個都會列出來；這是第 2 章「裸欄位 + `MAX`」做不到的。第 8 章會再用視窗函式寫一次。

### 例 2：每個部門的人數佔全公司的比例（FROM 子查詢 + 純量子查詢）

```sql
SELECT dept_id,
       headcount,
       ROUND(100.0 * headcount / (SELECT COUNT(*) FROM employees), 1) AS pct
FROM (
    SELECT dept_id, COUNT(*) AS headcount
    FROM employees
    GROUP BY dept_id
) AS t
ORDER BY headcount DESC, dept_id;
```

<!-- output -->
| dept_id | headcount | pct |
|---|---|---|
| 1 | 4 | 30.8 |
| 3 | 4 | 30.8 |
| 2 | 3 | 23.1 |
| NULL | 1 | 7.7 |
| 4 | 1 | 7.7 |

（5 列）
<!-- /output -->

`100.0` 讓除法變成小數，避免整數除法變成 0（第 2 章陷阱 4）。

### 例 3：專案預算高於所屬部門專案平均預算的專案（CTE）

```sql
WITH dept_budget AS (
    SELECT dept_id, AVG(budget) AS avg_budget
    FROM projects
    GROUP BY dept_id
)
SELECT p.project_name, p.budget, b.avg_budget
FROM projects p
JOIN dept_budget b ON b.dept_id = p.dept_id
WHERE p.budget > b.avg_budget;
```

<!-- output -->
| project_name | budget | avg_budget |
|---|---|---|
| Search Revamp | 500000 | 400000.0 |
| RAG Chatbot | 350000 | 275000.0 |

（2 列）
<!-- /output -->

---

## 常見陷阱

### 陷阱 1：純量子查詢回傳了不只一列

題目：「找出薪水比 Data 部門**每個人**都高的員工。」

❌ 子查詢回傳 3 列，卻放在 `>` 後面：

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

✅ 先想清楚「比誰高」：比**每個人**都高 → 和最大值比（`MAX` 會跳過 Henry 的 `NULL`）：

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

### 陷阱 2：相關子查詢沒有加外層別名

題目：「薪水高於自己部門平均的員工。」

❌ 兩邊都寫 `dept_id`，沒有指定是哪一層的：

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

不會報錯，但結果是「高於**全公司**平均」的人：子查詢裡的 `dept_id = dept_id` 兩邊都被解讀成**內層**的欄位，變成「自己等於自己」，等於沒有條件。Ivy 和 Jack 應該要在結果裡卻不見了。

✅ 外層、內層各取別名，條件寫成 `內層.欄位 = 外層.欄位`：

```sql
SELECT e.name, e.dept_id, e.salary
FROM employees e
WHERE e.salary > (
    SELECT AVG(e2.salary) FROM employees e2 WHERE e2.dept_id = e.dept_id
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

### 陷阱 3：用 JOIN 篩選，結果出現重複列

題目：「列出有帶人的主管。」

❌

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

主管帶幾個人就出現幾次。

✅ 只是要篩選「有沒有」，用 `EXISTS`：

```sql
SELECT m.name
FROM employees m
WHERE EXISTS (SELECT 1 FROM employees e WHERE e.manager_id = m.emp_id)
ORDER BY m.emp_id;
```

<!-- output -->
| name |
|---|
| Alice Chen |
| Bob Lin |
| Frank Huang |
| Ivy Chang |

（4 列）
<!-- /output -->

### 陷阱 4：NOT IN 子查詢裡有 NULL

第 4 章陷阱 3 的複習：`WHERE dept_id NOT IN (SELECT dept_id FROM employees)` 因為 Mike 的 `NULL` 而回傳 0 列。凡是「找不存在的」，預設寫 `NOT EXISTS`。

---

## 面試追問鏈

**Q1：子查詢和 JOIN 要怎麼選？**

答：只是要篩選、結果不需要另一張表的欄位時用子查詢（`IN` / `EXISTS`），不會產生重複列；需要另一張表的欄位時用 JOIN。

- 追問：效能哪個好？→ 不一定。最佳化器常常會把子查詢改寫成 JOIN（或 semi-join），寫法不同不代表執行計畫不同，要用 `EXPLAIN` 看。
- 追問：JOIN 改寫子查詢時要注意什麼？→ 一對多會讓列重複，要 `DISTINCT` 或先聚合。

**Q2：`IN` 和 `EXISTS` 差在哪？**

答：`IN` 檢查值有沒有在子查詢的結果裡；`EXISTS` 只檢查子查詢有沒有回傳任何列，通常是相關子查詢。

- 追問：`NOT IN` 和 `NOT EXISTS` 結果一樣嗎？→ 子查詢結果有 `NULL` 時不一樣：`NOT IN` 變成 0 列，`NOT EXISTS` 正常。
- 追問：`EXISTS (SELECT * ...)` 和 `EXISTS (SELECT 1 ...)` 有差嗎？→ 沒有，`EXISTS` 只看有沒有列，不看內容。

**Q3：什麼是相關子查詢？**

答：子查詢裡引用了外層查詢的欄位，所以它的結果會隨著外層的每一列而不同，概念上外層每一列都要重算一次。

- 追問：資料量大時有什麼問題？怎麼改寫？→ 可能變成「外層列數 × 子查詢成本」。可以先用 `GROUP BY` 聚合成 derived table / CTE 再 JOIN，或用視窗函式 `AVG(salary) OVER (PARTITION BY dept_id)`（第 7 章）。
- 追問：最佳化器一定會逐列重算嗎？→ 不一定，很多資料庫會把它改寫成 JOIN；「逐列重算」是理解語意的方式。

**Q4：CTE 有什麼好處？跟子查詢效能一樣嗎？**

答：可讀性好（由上往下、每段有名字）、同一段可以引用多次、可以遞迴（`WITH RECURSIVE` 走組織樹）。

- 追問：效能一樣嗎？→ 看資料庫。PostgreSQL 的文件寫明：沒有副作用、非遞迴、只被引用一次的 CTE 會被併進主查詢一起最佳化；被引用多次則預設只算一次，可以用 `MATERIALIZED` / `NOT MATERIALIZED` 控制。
- 追問：CTE 和 View 差在哪？→ CTE 只活在這一個查詢裡；View 存在資料庫中，大家都能用（第 9 章）。

---

## 20 秒口答

先看面試官的問題，自己講一次、控制在 20 秒內，再對照下面的回答。

面試官：WHERE 裡的子查詢通常怎麼用？

WHERE 裡最常見的是純量子查詢，先算出一個值，再拿每一列來比。因為 WHERE 執行時還沒聚合，不能直接寫薪水大於 AVG，所以要用子查詢先算好平均。例如找薪水高於全公司平均的員工。

面試官：IN 和 EXISTS 差在哪？

IN 是檢查值在不在子查詢回傳的清單裡，EXISTS 是檢查子查詢有沒有回傳任何一列。最大的差別在否定版，NOT IN 只要子查詢有一個 NULL 就整個失效，NOT EXISTS 不受影響。所以要找沒有員工的部門，我會預設用 NOT EXISTS。

面試官：什麼是相關子查詢？

相關子查詢是子查詢引用了外層的欄位，概念上外層每一列都要重算一次。它適合和自己所屬群組比較的問題，但內外層都要取別名，不然會變成自己比自己。例如薪水高於自己部門平均，要用外層員工的部門去算平均。

面試官：FROM 裡的子查詢是做什麼的？

FROM 裡的子查詢是把查詢結果當成一張暫時的表，外層可以再篩選或 JOIN 它。它常用在先聚合再處理的情況，外層也能直接用內層取的別名。例如先在子查詢算出各部門平均薪水，外層再篩出平均超過十萬的部門。

面試官：CTE 是什麼？有什麼好處？

CTE 是用 WITH 先幫子查詢取名字，後面就能像表一樣使用它。好處是由上往下讀、同一段可以引用多次，還能用 WITH RECURSIVE 處理階層資料。例如先定義各部門平均薪水的 CTE，再拿員工表 JOIN 它，找出高於部門平均的人。

面試官：同一題用子查詢和 JOIN 都能寫，你怎麼選？

同一題用子查詢或 JOIN 都能寫，差別在只是篩選，還是需要另一張表的欄位。只篩選就用 IN 或 EXISTS，不會產生重複列；需要另一張表的欄位才用 JOIN，一對多時要去重。例如列出有員工的部門，JOIN 要加 DISTINCT，EXISTS 則不用。

---

## 練習題

**1.** 找出薪水最低的員工（姓名、薪水）。

<details>
<summary>答案</summary>

```sql
SELECT name, salary
FROM employees
WHERE salary = (SELECT MIN(salary) FROM employees);
```

<!-- output -->
| name | salary |
|---|---|
| Mike Kuo | 60000 |

（1 列）
<!-- /output -->

</details>

**2.** 用 `IN` 子查詢，找出部門位在 Taichung 或 Kaohsiung 的員工。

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

**3.** 用 `EXISTS` 找出至少有一個專案的部門名稱。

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
