# 第 7 章 視窗函式【常考】

> **一句話重點**：視窗函式像 `GROUP BY` 一樣「看一群列」來計算，但**不會把列壓成一列**：每一列都保留，旁邊多一欄計算結果。排名、組內前 N 名、累計加總都靠它。

| 考點 | 優先級 |
|---|---|
| 視窗函式 vs `GROUP BY` | 【常考】 |
| `ROW_NUMBER` / `RANK` / `DENSE_RANK` 的差別 | 【常考】 |
| `PARTITION BY` | 【常考】 |
| 每個部門薪水前 N 名 | 【常考】 |
| 累計加總 | 【常考】 |

> **版本需求**：SQLite 3.25.0+、MySQL 8.0+、PostgreSQL 8.4+。本章只講解經典題需要的部分，不展開 frame（`ROWS BETWEEN ...`）的細節。

---

## 語法與最小範例

```text
函式() OVER (
    PARTITION BY 分組欄位     -- 可省略：省略 = 整個結果是同一組
    ORDER BY 排序欄位         -- 排名、累計時需要
)
```

### 視窗函式 vs GROUP BY【常考】

`GROUP BY`：一個部門壓成一列。

```sql
SELECT dept_id, ROUND(AVG(salary), 2) AS dept_avg
FROM employees
WHERE dept_id IN (1, 2)
GROUP BY dept_id;
```

<!-- output -->
| dept_id | dept_avg |
|---|---|
| 1 | 121250.0 |
| 2 | 117500.0 |

（2 列）
<!-- /output -->

視窗函式：每個人都保留，旁邊附上自己部門的平均。

```sql
SELECT name,
       dept_id,
       salary,
       ROUND(AVG(salary) OVER (PARTITION BY dept_id), 2) AS dept_avg
FROM employees
WHERE dept_id IN (1, 2)
ORDER BY dept_id, emp_id;
```

<!-- output -->
| name | dept_id | salary | dept_avg |
|---|---|---|---|
| Alice Chen | 1 | 150000 | 121250.0 |
| Bob Lin | 1 | 120000 | 121250.0 |
| Carol Wu | 1 | 120000 | 121250.0 |
| David Lee | 1 | 95000 | 121250.0 |
| Frank Huang | 2 | 110000 | 117500.0 |
| Grace Liu | 2 | 125000 | 117500.0 |
| Henry Tsai | 2 | NULL | 117500.0 |

（7 列）
<!-- /output -->

第 5 章用相關子查詢做的「薪水和部門平均比較」，用視窗函式一次就能拿到兩個值。

### ROW_NUMBER / RANK / DENSE_RANK【常考】

三個都是「依 `ORDER BY` 排名」，差別只在**同分時**怎麼處理。Engineering 的 Bob 和 Carol 都是 120000：

```sql
SELECT name,
       salary,
       ROW_NUMBER() OVER (ORDER BY salary DESC, emp_id) AS row_num,
       RANK()       OVER (ORDER BY salary DESC)         AS rnk,
       DENSE_RANK() OVER (ORDER BY salary DESC)         AS dense_rnk
FROM employees
WHERE dept_id = 1
ORDER BY salary DESC, emp_id;
```

<!-- output -->
| name | salary | row_num | rnk | dense_rnk |
|---|---|---|---|---|
| Alice Chen | 150000 | 1 | 1 | 1 |
| Bob Lin | 120000 | 2 | 2 | 2 |
| Carol Wu | 120000 | 3 | 2 | 2 |
| David Lee | 95000 | 4 | 4 | 3 |

（4 列）
<!-- /output -->

| 函式 | 同分時 | 下一名 | Engineering 的結果 |
|---|---|---|---|
| `ROW_NUMBER()` | 硬給不同號碼（同分誰先沒保證，要加第二排序欄位） | 連續 | 1, 2, 3, 4 |
| `RANK()` | 同號 | **跳號**（像比賽：兩個第 2 名，下一個是第 4 名） | 1, 2, 2, 4 |
| `DENSE_RANK()` | 同號 | **不跳號** | 1, 2, 2, 3 |

全公司一起排，同分的組更多（120000 × 2、90000 × 2、70000 × 2）：

```sql
SELECT name,
       salary,
       ROW_NUMBER() OVER (ORDER BY salary DESC, emp_id) AS row_num,
       RANK()       OVER (ORDER BY salary DESC)         AS rnk,
       DENSE_RANK() OVER (ORDER BY salary DESC)         AS dense_rnk
FROM employees
WHERE salary IS NOT NULL
ORDER BY salary DESC, emp_id;
```

<!-- output -->
| name | salary | row_num | rnk | dense_rnk |
|---|---|---|---|---|
| Alice Chen | 150000 | 1 | 1 | 1 |
| Grace Liu | 125000 | 2 | 2 | 2 |
| Bob Lin | 120000 | 3 | 3 | 3 |
| Carol Wu | 120000 | 4 | 3 | 3 |
| Frank Huang | 110000 | 5 | 5 | 4 |
| David Lee | 95000 | 6 | 6 | 5 |
| Ivy Chang | 90000 | 7 | 7 | 6 |
| Jack Wang | 90000 | 8 | 7 | 6 |
| Lily Hsu | 75000 | 9 | 9 | 7 |
| Kevin Yang | 70000 | 10 | 10 | 8 |
| Kevin Yang | 70000 | 11 | 10 | 8 |
| Mike Kuo | 60000 | 12 | 12 | 9 |

（12 列）
<!-- /output -->

這裡先排除了薪水是 `NULL` 的 Henry：`NULL` 在排序中的位置各資料庫不同（SQLite 的 `DESC` 排最後、PostgreSQL 排最前），會影響名次。

### PARTITION BY【常考】

`PARTITION BY` = 分組各自計算，每一組的排名都從 1 開始：

```sql
SELECT dept_id,
       name,
       salary,
       DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rank_in_dept
FROM employees
WHERE dept_id IS NOT NULL AND salary IS NOT NULL
ORDER BY dept_id, rank_in_dept, emp_id;
```

<!-- output -->
| dept_id | name | salary | rank_in_dept |
|---|---|---|---|
| 1 | Alice Chen | 150000 | 1 |
| 1 | Bob Lin | 120000 | 2 |
| 1 | Carol Wu | 120000 | 2 |
| 1 | David Lee | 95000 | 3 |
| 2 | Grace Liu | 125000 | 1 |
| 2 | Frank Huang | 110000 | 2 |
| 3 | Ivy Chang | 90000 | 1 |
| 3 | Jack Wang | 90000 | 1 |
| 3 | Kevin Yang | 70000 | 2 |
| 3 | Kevin Yang | 70000 | 2 |
| 4 | Lily Hsu | 75000 | 1 |

（11 列）
<!-- /output -->

### 每個部門薪水前 N 名【常考】

視窗函式不能直接放在 `WHERE`（陷阱 1），所以要先在 CTE / 子查詢裡算好排名，外層再篩：

```sql
WITH ranked AS (
    SELECT dept_id,
           name,
           salary,
           DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
    FROM employees
    WHERE dept_id IS NOT NULL
)
SELECT dept_id, name, salary, rnk
FROM ranked
WHERE rnk <= 2
ORDER BY dept_id, rnk, name;
```

<!-- output -->
| dept_id | name | salary | rnk |
|---|---|---|---|
| 1 | Alice Chen | 150000 | 1 |
| 1 | Bob Lin | 120000 | 2 |
| 1 | Carol Wu | 120000 | 2 |
| 2 | Grace Liu | 125000 | 1 |
| 2 | Frank Huang | 110000 | 2 |
| 3 | Ivy Chang | 90000 | 1 |
| 3 | Jack Wang | 90000 | 1 |
| 3 | Kevin Yang | 70000 | 2 |
| 3 | Kevin Yang | 70000 | 2 |
| 4 | Lily Hsu | 75000 | 1 |

（10 列）
<!-- /output -->

「前 2 名」用哪一個函式，取決於**同分怎麼算**：

| 用 | 「前 2 名」的意思 | Engineering 會拿到 |
|---|---|---|
| `ROW_NUMBER() <= 2` | 剛好 2 個人，同分硬切 | Alice + Bob 或 Carol 其中一個（切掉誰沒有保證） |
| `RANK() <= 2` | 名次在前 2 的人 | Alice、Bob、Carol |
| `DENSE_RANK() <= 2` | 前 2 個「不同的薪水」 | Alice、Bob、Carol |

如果是「前 3 名」：`RANK` 只有 Alice、Bob、Carol（David 是第 4 名），`DENSE_RANK` 會多出 David（第 3 個不同的薪水）。面試時先問清楚。

### 累計加總【常考】

`SUM() OVER (ORDER BY ...)`：從第一列加到目前這一列。依到職日累計的薪資支出：

```sql
SELECT name,
       hire_date,
       salary,
       SUM(salary) OVER (ORDER BY hire_date, emp_id) AS running_total
FROM employees
ORDER BY hire_date, emp_id;
```

<!-- output -->
| name | hire_date | salary | running_total |
|---|---|---|---|
| Alice Chen | 2018-03-01 | 150000 | 150000 |
| Ivy Chang | 2018-08-08 | 90000 | 240000 |
| Bob Lin | 2019-07-15 | 120000 | 360000 |
| Frank Huang | 2019-11-11 | 110000 | 470000 |
| Carol Wu | 2020-01-10 | 120000 | 590000 |
| Grace Liu | 2020-06-01 | 125000 | 715000 |
| Lily Hsu | 2020-10-01 | 75000 | 790000 |
| Jack Wang | 2021-03-15 | 90000 | 880000 |
| David Lee | 2021-05-20 | 95000 | 975000 |
| Kevin Yang | 2023-07-01 | 70000 | 1045000 |
| Kevin Yang | 2023-07-01 | 70000 | 1115000 |
| Henry Tsai | 2024-02-01 | NULL | 1115000 |
| Mike Kuo | 2024-06-01 | 60000 | 1175000 |

（13 列）
<!-- /output -->

- Henry 的薪水是 `NULL`，`SUM` 跳過它，累計值不變。
- `ORDER BY` 加上 `emp_id`，確保每一列的順序唯一（理由見陷阱 3）。

加上 `PARTITION BY` 就是「每個部門各自累計」：

```sql
SELECT dept_id,
       name,
       hire_date,
       salary,
       SUM(salary) OVER (PARTITION BY dept_id ORDER BY hire_date, emp_id) AS dept_running_total
FROM employees
WHERE dept_id IN (1, 3)
ORDER BY dept_id, hire_date, emp_id;
```

<!-- output -->
| dept_id | name | hire_date | salary | dept_running_total |
|---|---|---|---|---|
| 1 | Alice Chen | 2018-03-01 | 150000 | 150000 |
| 1 | Bob Lin | 2019-07-15 | 120000 | 270000 |
| 1 | Carol Wu | 2020-01-10 | 120000 | 390000 |
| 1 | David Lee | 2021-05-20 | 95000 | 485000 |
| 3 | Ivy Chang | 2018-08-08 | 90000 | 90000 |
| 3 | Jack Wang | 2021-03-15 | 90000 | 180000 |
| 3 | Kevin Yang | 2023-07-01 | 70000 | 250000 |
| 3 | Kevin Yang | 2023-07-01 | 70000 | 320000 |

（8 列）
<!-- /output -->

---

## 實際執行的例子

### 例 1：每個人的薪水 vs 部門最高、佔部門總額的比例

```sql
SELECT name,
       dept_id,
       salary,
       MAX(salary) OVER (PARTITION BY dept_id)                      AS dept_max,
       ROUND(100.0 * salary / SUM(salary) OVER (PARTITION BY dept_id), 1) AS pct_of_dept
FROM employees
WHERE dept_id IN (1, 3)
ORDER BY dept_id, salary DESC, emp_id;
```

<!-- output -->
| name | dept_id | salary | dept_max | pct_of_dept |
|---|---|---|---|---|
| Alice Chen | 1 | 150000 | 150000 | 30.9 |
| Bob Lin | 1 | 120000 | 150000 | 24.7 |
| Carol Wu | 1 | 120000 | 150000 | 24.7 |
| David Lee | 1 | 95000 | 150000 | 19.6 |
| Ivy Chang | 3 | 90000 | 90000 | 28.1 |
| Jack Wang | 3 | 90000 | 90000 | 28.1 |
| Kevin Yang | 3 | 70000 | 90000 | 21.9 |
| Kevin Yang | 3 | 70000 | 90000 | 21.9 |

（8 列）
<!-- /output -->

### 例 2：每個部門最資深的人（ROW_NUMBER 取每組第 1 筆）

```sql
WITH ordered AS (
    SELECT dept_id,
           name,
           hire_date,
           ROW_NUMBER() OVER (PARTITION BY dept_id ORDER BY hire_date, emp_id) AS rn
    FROM employees
    WHERE dept_id IS NOT NULL
)
SELECT dept_id, name, hire_date
FROM ordered
WHERE rn = 1
ORDER BY dept_id;
```

<!-- output -->
| dept_id | name | hire_date |
|---|---|---|
| 1 | Alice Chen | 2018-03-01 |
| 2 | Frank Huang | 2019-11-11 |
| 3 | Ivy Chang | 2018-08-08 |
| 4 | Lily Hsu | 2020-10-01 |

（4 列）
<!-- /output -->

「每組取一筆」用 `ROW_NUMBER`；「每組取第一名，同分都要」用 `RANK`。

### 例 3：依部門人數排名部門（視窗函式套在聚合結果上）

```sql
SELECT dept_id,
       COUNT(*)                             AS headcount,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS size_rank
FROM employees
WHERE dept_id IS NOT NULL
GROUP BY dept_id
ORDER BY size_rank, dept_id;
```

<!-- output -->
| dept_id | headcount | size_rank |
|---|---|---|
| 1 | 4 | 1 |
| 3 | 4 | 1 |
| 2 | 3 | 3 |
| 4 | 1 | 4 |

（4 列）
<!-- /output -->

視窗函式在 `GROUP BY` / `HAVING` 之後才算，所以可以對 `COUNT(*)` 排名。

---

## 常見陷阱

### 陷阱 1：視窗函式放在 WHERE

❌ 想直接篩前 3 名：

<!-- verify: error -->
```sql
SELECT name, salary
FROM employees
WHERE ROW_NUMBER() OVER (ORDER BY salary DESC) <= 3;
```

<!-- output -->
```text
Error: misuse of window function ROW_NUMBER()
```
<!-- /output -->

執行順序：`WHERE`（2）在 `SELECT`（5）之前，而視窗函式在 `SELECT` 階段才算出來。`HAVING` 也一樣不能用。

✅ 包一層子查詢或 CTE，外層再篩：

```sql
SELECT name, salary
FROM (
    SELECT name, salary,
           ROW_NUMBER() OVER (ORDER BY salary DESC, emp_id) AS rn
    FROM employees
) AS t
WHERE rn <= 3;
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Grace Liu | 125000 |
| Bob Lin | 120000 |

（3 列）
<!-- /output -->

### 陷阱 2：「每個部門最高薪的人」用了 ROW_NUMBER

❌

```sql
WITH ranked AS (
    SELECT dept_id, name, salary,
           ROW_NUMBER() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rn
    FROM employees
    WHERE dept_id IS NOT NULL
)
SELECT dept_id, name, salary FROM ranked WHERE rn = 1 ORDER BY dept_id;
```

<!-- output -->
| dept_id | name | salary |
|---|---|---|
| 1 | Alice Chen | 150000 |
| 2 | Grace Liu | 125000 |
| 3 | Ivy Chang | 90000 |
| 4 | Lily Hsu | 75000 |

（4 列）
<!-- /output -->

Sales 只出現一個人，但 Ivy 和 Jack 都是最高的 90000。`ROW_NUMBER` 一定會給不同號碼，誰拿到 1 也沒有保證。

✅ 同分都要列出來，用 `RANK`（或 `DENSE_RANK`）：

```sql
WITH ranked AS (
    SELECT dept_id, name, salary,
           RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
    FROM employees
    WHERE dept_id IS NOT NULL
)
SELECT dept_id, name, salary FROM ranked WHERE rnk = 1 ORDER BY dept_id, name;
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

### 陷阱 3：累計加總的排序欄位有重複值

❌ 只依 `hire_date` 排序：

```sql
SELECT name, hire_date, salary,
       SUM(salary) OVER (ORDER BY hire_date) AS running_total
FROM employees
WHERE hire_date >= '2021-01-01'
ORDER BY hire_date, emp_id;
```

<!-- output -->
| name | hire_date | salary | running_total |
|---|---|---|---|
| Jack Wang | 2021-03-15 | 90000 | 90000 |
| David Lee | 2021-05-20 | 95000 | 185000 |
| Kevin Yang | 2023-07-01 | 70000 | 325000 |
| Kevin Yang | 2023-07-01 | 70000 | 325000 |
| Henry Tsai | 2024-02-01 | NULL | 325000 |
| Mike Kuo | 2024-06-01 | 60000 | 385000 |

（6 列）
<!-- /output -->

兩個 Kevin 同一天到職，累計值都是 325000，看起來像是一次加了兩個人。這是因為有 `ORDER BY` 時，預設的計算範圍包含「排序值相同的所有列」。

✅ 加上唯一的欄位讓順序不再重複：

```sql
SELECT name, hire_date, salary,
       SUM(salary) OVER (ORDER BY hire_date, emp_id) AS running_total
FROM employees
WHERE hire_date >= '2021-01-01'
ORDER BY hire_date, emp_id;
```

<!-- output -->
| name | hire_date | salary | running_total |
|---|---|---|---|
| Jack Wang | 2021-03-15 | 90000 | 90000 |
| David Lee | 2021-05-20 | 95000 | 185000 |
| Kevin Yang | 2023-07-01 | 70000 | 255000 |
| Kevin Yang | 2023-07-01 | 70000 | 325000 |
| Henry Tsai | 2024-02-01 | NULL | 325000 |
| Mike Kuo | 2024-06-01 | 60000 | 385000 |

（6 列）
<!-- /output -->

（如果業務上「同一天的一起算」才是對的，第一種寫法反而正確。重點是知道兩者的差別。）

### 陷阱 4：忘了 PARTITION BY

❌ 想要「部門內排名」：

```sql
SELECT dept_id, name, salary,
       RANK() OVER (ORDER BY salary DESC) AS rank_in_dept
FROM employees
WHERE dept_id IN (2, 4)
ORDER BY dept_id, salary DESC;
```

<!-- output -->
| dept_id | name | salary | rank_in_dept |
|---|---|---|---|
| 2 | Grace Liu | 125000 | 1 |
| 2 | Frank Huang | 110000 | 2 |
| 2 | Henry Tsai | NULL | 4 |
| 4 | Lily Hsu | 75000 | 3 |

（4 列）
<!-- /output -->

Lily 是 HR 唯一的人，應該是第 1 名，卻排到第 3：沒有 `PARTITION BY` 就是兩個部門混在一起排（Henry 的 `NULL` 在 SQLite 的 `DESC` 排最後，所以是第 4）。

✅

```sql
SELECT dept_id, name, salary,
       RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rank_in_dept
FROM employees
WHERE dept_id IN (2, 4)
ORDER BY dept_id, salary DESC;
```

<!-- output -->
| dept_id | name | salary | rank_in_dept |
|---|---|---|---|
| 2 | Grace Liu | 125000 | 1 |
| 2 | Frank Huang | 110000 | 2 |
| 2 | Henry Tsai | NULL | 3 |
| 4 | Lily Hsu | 75000 | 1 |

（4 列）
<!-- /output -->

另外注意：`OVER (ORDER BY ...)` 只決定**計算**的順序，不保證**輸出**的順序，輸出要排序還是要寫外層的 `ORDER BY`。

---

## 面試追問鏈

**Q1：`ROW_NUMBER`、`RANK`、`DENSE_RANK` 差在哪？**

答：三個都是依 `ORDER BY` 編號，差在同分：`ROW_NUMBER` 硬給不同號碼；`RANK` 同分同號、之後跳號（1, 2, 2, 4）；`DENSE_RANK` 同分同號、不跳號（1, 2, 2, 3）。

- 追問：「第二高的薪水」用哪個？→ `DENSE_RANK() = 2`，因為「第二高」指的是第二個不同的薪水值（第 8 章）。
- 追問：`ROW_NUMBER` 遇到同分，誰拿前面的號碼？→ 沒有保證，每次執行都可能不同。要穩定就在 `ORDER BY` 加一個唯一欄位（例如 `emp_id`）。
- 追問：什麼時候用 `ROW_NUMBER`？→ 每組只要剛好一筆的時候，例如去重、每個客戶最新一筆訂單。

**Q2：視窗函式和 `GROUP BY` 差在哪？**

答：`GROUP BY` 把每組壓成一列；視窗函式保留每一列，只是多一欄「這一列所屬範圍的計算結果」。

- 追問：可以同時用嗎？→ 可以。視窗函式在 `GROUP BY` 之後算，所以能對聚合結果排名，例如 `RANK() OVER (ORDER BY COUNT(*) DESC)`。
- 追問：有了視窗函式，第 5 章的相關子查詢還需要嗎？→ 「和自己部門的統計值比較」大多能用 `AVG() OVER (PARTITION BY ...)` 取代，通常更簡潔。

**Q3：為什麼不能在 `WHERE` 裡用視窗函式？**

答：邏輯執行順序裡 `WHERE` 在 `SELECT` 之前，而視窗函式是在 `SELECT` 階段才算出來。

- 追問：那要怎麼篩選？→ 包一層子查詢或 CTE，在外層的 `WHERE` 篩。
- 追問：`HAVING` 可以嗎？→ 也不行，`HAVING` 同樣在 `SELECT` 之前。

**Q4：累計加總怎麼寫？**

答：`SUM(金額) OVER (ORDER BY 日期)`；要每組各自累計就加 `PARTITION BY`。

- 追問：同一天有兩筆會怎樣？→ 有 `ORDER BY` 時預設範圍包含排序值相同的列，所以兩筆會拿到相同的累計值。要逐筆累計就在 `ORDER BY` 加唯一欄位。
- 追問：沒有視窗函式怎麼做？→ 相關子查詢：`SELECT SUM(x) FROM t t2 WHERE t2.date <= t.date`，每一列都要掃一次，資料量大時很慢。
- 追問：想拿上一筆的值來比較呢？→ `LAG(欄位) OVER (ORDER BY ...)`，下一筆是 `LEAD`。

---

## 20 秒口答

先看面試官的問題，自己講一次、控制在 20 秒內，再對照下面的回答。

面試官：視窗函式和 GROUP BY 差在哪？

視窗函式和 GROUP BY 都是看一群列來計算，差別是 GROUP BY 把每組壓成一列，視窗函式保留每一列，只在旁邊多一欄結果。所以它適合每個人和自己群組比較的問題。例如在每個員工旁邊加一欄自己部門的平均薪水。

面試官：ROW_NUMBER、RANK、DENSE_RANK 差在哪？

ROW_NUMBER、RANK、DENSE_RANK 都是依排序編號，差別只在同分。ROW_NUMBER 硬給不同號碼，RANK 同分同號但後面跳號，DENSE_RANK 同分同號而且不跳號。例如薪水十五萬、十二萬、十二萬、九萬五，三個函式分別是一二三四、一二二四、一二二三。

面試官：PARTITION BY 是做什麼的？

PARTITION BY 是讓視窗函式在每一組裡各自計算，排名和累計都會在每組重新開始。它像 GROUP BY 一樣分組，但不會把列合併。例如依部門 PARTITION BY 再依薪水排序，每個部門都會有自己的第一名。

面試官：怎麼找每個部門薪水前 N 名？

每個部門薪水前 N 名的做法，是先在 CTE 或子查詢裡用 PARTITION BY 部門算出排名，外層再篩排名小於等於 N。因為視窗函式在 SELECT 階段才算，不能直接放在 WHERE。用 RANK 還是 DENSE_RANK 要看同分怎麼算，面試時我會先問清楚。

面試官：累計加總怎麼寫？要注意什麼？

累計加總是 SUM 搭配 OVER 和 ORDER BY，從第一列一路加到目前這列，要每組各自累計就加 PARTITION BY。要注意排序欄位有重複值時，預設會把同值的列一起算。例如兩個人同一天到職，要逐筆累計就在排序再加員工編號。

---

## 練習題

**1.** 列出每位員工（薪水不是 `NULL` 的）的姓名、薪水，以及在全公司的薪水名次（同分同名次、不跳號）。

<details>
<summary>答案</summary>

```sql
SELECT name,
       salary,
       DENSE_RANK() OVER (ORDER BY salary DESC) AS salary_rank
FROM employees
WHERE salary IS NOT NULL
ORDER BY salary_rank, emp_id;
```

<!-- output -->
| name | salary | salary_rank |
|---|---|---|
| Alice Chen | 150000 | 1 |
| Grace Liu | 125000 | 2 |
| Bob Lin | 120000 | 3 |
| Carol Wu | 120000 | 3 |
| Frank Huang | 110000 | 4 |
| David Lee | 95000 | 5 |
| Ivy Chang | 90000 | 6 |
| Jack Wang | 90000 | 6 |
| Lily Hsu | 75000 | 7 |
| Kevin Yang | 70000 | 8 |
| Kevin Yang | 70000 | 8 |
| Mike Kuo | 60000 | 9 |

（12 列）
<!-- /output -->

</details>

**2.** 用視窗函式找出每個部門薪水最高的人（同分都要列出），包含部門名稱。

<details>
<summary>答案</summary>

```sql
WITH ranked AS (
    SELECT e.name,
           d.dept_name,
           e.salary,
           RANK() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC) AS rnk
    FROM employees e
    JOIN departments d ON d.dept_id = e.dept_id
)
SELECT dept_name, name, salary
FROM ranked
WHERE rnk = 1
ORDER BY dept_name, name;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Data | Grace Liu | 125000 |
| Engineering | Alice Chen | 150000 |
| HR | Lily Hsu | 75000 |
| Sales | Ivy Chang | 90000 |
| Sales | Jack Wang | 90000 |

（5 列）
<!-- /output -->

</details>

**3.** 找出每個部門薪水排名前 2 的「薪水等級」上的所有人（例如 Engineering 的 150000 和 120000 兩個等級）。

<details>
<summary>答案</summary>

```sql
WITH ranked AS (
    SELECT dept_id, name, salary,
           DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
    FROM employees
    WHERE dept_id IS NOT NULL AND salary IS NOT NULL
)
SELECT dept_id, name, salary, rnk
FROM ranked
WHERE rnk <= 2
ORDER BY dept_id, rnk, name;
```

<!-- output -->
| dept_id | name | salary | rnk |
|---|---|---|---|
| 1 | Alice Chen | 150000 | 1 |
| 1 | Bob Lin | 120000 | 2 |
| 1 | Carol Wu | 120000 | 2 |
| 2 | Grace Liu | 125000 | 1 |
| 2 | Frank Huang | 110000 | 2 |
| 3 | Ivy Chang | 90000 | 1 |
| 3 | Jack Wang | 90000 | 1 |
| 3 | Kevin Yang | 70000 | 2 |
| 3 | Kevin Yang | 70000 | 2 |
| 4 | Lily Hsu | 75000 | 1 |

（10 列）
<!-- /output -->

</details>

**4.** 依到職日排序，列出每個人到職時「公司累計人數」。

<details>
<summary>答案</summary>

```sql
SELECT name,
       hire_date,
       COUNT(*) OVER (ORDER BY hire_date, emp_id) AS headcount_so_far
FROM employees
ORDER BY hire_date, emp_id;
```

<!-- output -->
| name | hire_date | headcount_so_far |
|---|---|---|
| Alice Chen | 2018-03-01 | 1 |
| Ivy Chang | 2018-08-08 | 2 |
| Bob Lin | 2019-07-15 | 3 |
| Frank Huang | 2019-11-11 | 4 |
| Carol Wu | 2020-01-10 | 5 |
| Grace Liu | 2020-06-01 | 6 |
| Lily Hsu | 2020-10-01 | 7 |
| Jack Wang | 2021-03-15 | 8 |
| David Lee | 2021-05-20 | 9 |
| Kevin Yang | 2023-07-01 | 10 |
| Kevin Yang | 2023-07-01 | 11 |
| Henry Tsai | 2024-02-01 | 12 |
| Mike Kuo | 2024-06-01 | 13 |

（13 列）
<!-- /output -->

</details>

**5.** 列出 Engineering 和 Sales 每個人的薪水、部門平均薪水，以及「比部門平均高或低多少」，並找出比部門平均高的人在部門內的名次。

<details>
<summary>答案</summary>

```sql
WITH stats AS (
    SELECT dept_id,
           name,
           salary,
           AVG(salary) OVER (PARTITION BY dept_id)                    AS dept_avg,
           RANK()      OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
    FROM employees
    WHERE dept_id IN (1, 3)
)
SELECT dept_id,
       name,
       salary,
       dept_avg,
       salary - dept_avg AS diff,
       CASE WHEN salary > dept_avg THEN rnk END AS rank_if_above_avg
FROM stats
ORDER BY dept_id, salary DESC, name;
```

<!-- output -->
| dept_id | name | salary | dept_avg | diff | rank_if_above_avg |
|---|---|---|---|---|---|
| 1 | Alice Chen | 150000 | 121250.0 | 28750.0 | 1 |
| 1 | Bob Lin | 120000 | 121250.0 | -1250.0 | NULL |
| 1 | Carol Wu | 120000 | 121250.0 | -1250.0 | NULL |
| 1 | David Lee | 95000 | 121250.0 | -26250.0 | NULL |
| 3 | Ivy Chang | 90000 | 80000.0 | 10000.0 | 1 |
| 3 | Jack Wang | 90000 | 80000.0 | 10000.0 | 1 |
| 3 | Kevin Yang | 70000 | 80000.0 | -10000.0 | NULL |
| 3 | Kevin Yang | 70000 | 80000.0 | -10000.0 | NULL |

（8 列）
<!-- /output -->

`RANK()` 要在 CTE 裡、篩選之前先算好；如果先篩出「高於平均」的人再排名，名次會變成只在這群人裡面排。

</details>

---

[← 上一章：CASE WHEN 與集合運算](06-case-set-operations.md) · [回目錄](../README.md) · [下一章：經典題型 →](08-classic-problems.md)
