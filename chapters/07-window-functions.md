# 第 7 章 視窗函式【常考】

> **一句話重點**：視窗函式像 `GROUP BY` 一樣「看一群列」來計算，但**不會把列壓成一列**：每一列都保留，旁邊多一欄計算結果。排名、組內前 N 名、累計加總都靠它。需要 SQLite 3.25.0+、MySQL 8.0+、PostgreSQL 8.4+；本章只講經典題需要的部分，不展開 frame（`ROWS BETWEEN ...`）的細節。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 7.1 | [視窗函式 vs GROUP BY](#71-視窗函式-vs-group-by常考) | 【常考】 | `GROUP BY` 把每組壓成一列，視窗函式保留每一列、旁邊多一欄 |
| 7.2 | [ROW_NUMBER / RANK / DENSE_RANK](#72-row_number--rank--dense_rank常考) | 【常考】 | 只差在同分：1234、1224、1223 |
| 7.3 | [PARTITION BY](#73-partition-by常考) | 【常考】 | 每組各自計算，排名和累計在每組重新開始 |
| 7.4 | [每個部門薪水前 N 名](#74-每個部門薪水前-n-名常考) | 【常考】 | 先在 CTE 算排名，外層再篩；視窗函式不能放 `WHERE` |
| 7.5 | [累計加總](#75-累計加總常考) | 【常考】 | `SUM() OVER (ORDER BY ...)`；排序值重複時加唯一欄位 |

---

## 7.1 視窗函式 vs GROUP BY【常考】

### 題目

在 Engineering 和 Data 每位員工旁邊，列出自己部門的平均薪水，每個人都要保留。

### 解法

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

<details>
<summary>說明</summary>

```text
函式() OVER (
    PARTITION BY 分組欄位     -- 可省略：省略 = 整個結果是同一組
    ORDER BY 排序欄位         -- 排名、累計時需要
)
```

同一題用 `GROUP BY` 只能拿到一個部門一列，要比較還得再 JOIN 回員工表：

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

[5.3](05-subquery-cte.md#53-相關子查詢常考) 用相關子查詢做的「薪水和部門平均比較」，用視窗函式一次就能拿到兩個值。

兩者也可以一起用：視窗函式在 `GROUP BY` / `HAVING` 之後才算，所以可以對 `COUNT(*)` 排名，例如依人數排名部門：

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

</details>

<details>
<summary>口答與追問</summary>

**面試官：視窗函式和 GROUP BY 差在哪？**

視窗函式和 GROUP BY 都是看一群列來計算，差別是 GROUP BY 把每組壓成一列，視窗函式保留每一列，只在旁邊多一欄結果。所以它適合每個人和自己群組比較的問題。例如在每個員工旁邊加一欄自己部門的平均薪水。

</details>

---

## 7.2 ROW_NUMBER / RANK / DENSE_RANK【常考】

### 題目

用 Engineering 的薪水，比較 `ROW_NUMBER`、`RANK`、`DENSE_RANK` 的差別（Bob 和 Carol 都是 120000）。

### 解法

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

<details>
<summary>說明</summary>

三個都是「依 `ORDER BY` 排名」，差別只在**同分時**怎麼處理：

| 函式 | 同分時 | 下一名 | Engineering 的結果 |
|---|---|---|---|
| `ROW_NUMBER()` | 硬給不同號碼（同分誰先沒保證，要加第二排序欄位） | 連續 | 1, 2, 3, 4 |
| `RANK()` | 同號 | **跳號**（像比賽：兩個第 2 名，下一個是第 4 名） | 1, 2, 2, 4 |
| `DENSE_RANK()` | 同號 | **不跳號** | 1, 2, 2, 3 |

</details>

<details>
<summary>常見錯誤</summary>

**「每個部門最高薪的人」用了 `ROW_NUMBER`**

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

Sales 只出現一個人，但 Ivy 和 Jack 都是最高的 90000。`ROW_NUMBER` 一定會給不同號碼，誰拿到 1 也沒有保證。同分都要列出來，用 `RANK`（或 `DENSE_RANK`），完整寫法見 [8.2](08-classic-problems.md#82-每個部門薪水最高的人必考)。

</details>

<details>
<summary>口答與追問</summary>

**面試官：ROW_NUMBER、RANK、DENSE_RANK 差在哪？**

ROW_NUMBER、RANK、DENSE_RANK 都是依排序編號，差別只在同分。ROW_NUMBER 硬給不同號碼，RANK 同分同號但後面跳號，DENSE_RANK 同分同號而且不跳號。例如薪水十五萬、十二萬、十二萬、九萬五，三個函式分別是一二三四、一二二四、一二二三。

- 追問：「第二高的薪水」用哪個？→ `DENSE_RANK() = 2`，因為「第二高」指的是第二個不同的薪水值（[8.1](08-classic-problems.md#81-第二高的薪水必考)）。Sales 有兩個 90000、兩個 70000，第二高是 70000。
- 追問：什麼時候用 `ROW_NUMBER`？→ 每組只要剛好一筆的時候，例如去重、每個客戶最新一筆訂單、每個部門最資深的人（練習 2）。

</details>

---

## 7.3 PARTITION BY【常考】

### 題目

列出每位員工在自己部門內的薪水名次（同分同名次、不跳號）。

### 解法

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

<details>
<summary>說明</summary>

`PARTITION BY` = 分組各自計算，每一組的排名都從 1 開始。

`OVER (ORDER BY ...)` 只決定**計算**的順序，不保證**輸出**的順序，輸出要排序還是要寫外層的 `ORDER BY`。

</details>

<details>
<summary>常見錯誤</summary>

**忘了 `PARTITION BY`**

想要「部門內排名」：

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

</details>

<details>
<summary>口答與追問</summary>

**面試官：PARTITION BY 是做什麼的？**

PARTITION BY 是讓視窗函式在每一組裡各自計算，排名和累計都會在每組重新開始。它像 GROUP BY 一樣分組，但不會把列合併。例如依部門 PARTITION BY 再依薪水排序，每個部門都會有自己的第一名。

</details>

---

## 7.4 每個部門薪水前 N 名【常考】

### 題目

列出每個部門薪水前 2 名的員工，同分的都要列出。

### 解法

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

<details>
<summary>先問清楚</summary>

「前 2 名」用哪一個函式，取決於**同分怎麼算**：

| 用 | 「前 2 名」的意思 | Engineering 會拿到 |
|---|---|---|
| `ROW_NUMBER() <= 2` | 剛好 2 個人，同分硬切 | Alice + Bob 或 Carol 其中一個（切掉誰沒有保證） |
| `RANK() <= 2` | 名次在前 2 的人 | Alice、Bob、Carol |
| `DENSE_RANK() <= 2` | 前 2 個「不同的薪水」 | Alice、Bob、Carol |

如果是「前 3 名」：`RANK` 只有 Alice、Bob、Carol（David 是第 4 名），`DENSE_RANK` 會多出 David（第 3 個不同的薪水）。

</details>

<details>
<summary>說明</summary>

視窗函式不能直接放在 `WHERE`（見常見錯誤），所以要先在 CTE / 子查詢裡算好排名，外層再篩。全公司的前 N 名不用 `PARTITION BY`，見 [8.7](08-classic-problems.md#87-前-n-名必考)。

</details>

<details>
<summary>常見錯誤</summary>

**視窗函式放在 `WHERE`**

想直接篩前 3 名：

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

執行順序：`WHERE`（2）在 `SELECT`（5）之前，而視窗函式在 `SELECT` 階段才算出來（[2.5](02-aggregation-grouping.md#25-書寫順序-vs-執行順序必考)）。`HAVING` 也一樣不能用。要包一層子查詢或 CTE，外層再篩。

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼找每個部門薪水前 N 名？**

每個部門薪水前 N 名的做法，是先在 CTE 或子查詢裡用 PARTITION BY 部門算出排名，外層再篩排名小於等於 N。因為視窗函式在 SELECT 階段才算，不能直接放在 WHERE。用 RANK 還是 DENSE_RANK 要看同分怎麼算，面試時我會先問清楚。

</details>

---

## 7.5 累計加總【常考】

### 題目

依到職日列出公司累計的薪資支出；再改成每個部門各自累計（Engineering 和 Sales）。

### 解法

**全公司累計**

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

**每個部門各自累計**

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

<details>
<summary>說明</summary>

- `SUM() OVER (ORDER BY ...)`：從第一列加到目前這一列；加上 `PARTITION BY` 就是每組各自累計。
- Henry 的薪水是 `NULL`，`SUM` 跳過它，累計值不變。
- `ORDER BY` 加上 `emp_id`，確保每一列的順序唯一（見常見錯誤）。

</details>

<details>
<summary>常見錯誤</summary>

**累計加總的排序欄位有重複值**

只依 `hire_date` 排序：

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

兩個 Kevin 同一天到職，累計值都是 325000，看起來像是一次加了兩個人。這是因為有 `ORDER BY` 時，預設的計算範圍包含「排序值相同的所有列」。加上唯一的欄位（`ORDER BY hire_date, emp_id`）順序就不再重複。如果業務上「同一天的一起算」才是對的，這種寫法反而正確，重點是知道兩者的差別。

</details>

<details>
<summary>口答與追問</summary>

**面試官：累計加總怎麼寫？要注意什麼？**

累計加總是 SUM 搭配 OVER 和 ORDER BY，從第一列一路加到目前這列，要每組各自累計就加 PARTITION BY。要注意排序欄位有重複值時，預設會把同值的列一起算。例如兩個人同一天到職，要逐筆累計就在排序再加員工編號。

- 追問：沒有視窗函式怎麼做？→ 相關子查詢：`SELECT SUM(x) FROM t t2 WHERE t2.date <= t.date`，每一列都要掃一次，資料量大時很慢。
- 追問：想拿上一筆的值來比較呢？→ `LAG(欄位) OVER (ORDER BY ...)`，下一筆是 `LEAD`。

</details>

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

先排除薪水是 `NULL` 的 Henry：`NULL` 在排序中的位置各資料庫不同（SQLite 的 `DESC` 排最後、PostgreSQL 排最前），會影響名次。

</details>

**2.** 列出每個部門最資深（最早到職）的一個人。

<details>
<summary>答案</summary>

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

</details>

**3.** 列出 Engineering 和 Data 每個人的薪水、佔自己部門薪水總額的比例（%），以及部門內的薪水排名。

<details>
<summary>答案</summary>

```sql
SELECT dept_id,
       name,
       salary,
       ROUND(100.0 * salary / SUM(salary) OVER (PARTITION BY dept_id), 1) AS pct_of_dept,
       RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC)             AS rank_in_dept
FROM employees
WHERE dept_id IN (1, 2)
ORDER BY dept_id, rank_in_dept, name;
```

<!-- output -->
| dept_id | name | salary | pct_of_dept | rank_in_dept |
|---|---|---|---|---|
| 1 | Alice Chen | 150000 | 30.9 | 1 |
| 1 | Bob Lin | 120000 | 24.7 | 2 |
| 1 | Carol Wu | 120000 | 24.7 | 2 |
| 1 | David Lee | 95000 | 19.6 | 4 |
| 2 | Grace Liu | 125000 | 53.2 | 1 |
| 2 | Frank Huang | 110000 | 46.8 | 2 |
| 2 | Henry Tsai | NULL | NULL | 3 |

（7 列）
<!-- /output -->

`SUM(...) OVER (PARTITION BY ...)` 讓每一列都拿到部門總額，不用像 `GROUP BY` 那樣先聚合再 JOIN 回來。Henry 的 `salary` 是 `NULL`，比例也是 `NULL`；`RANK` 的 `DESC` 在 SQLite 把 `NULL` 排最後。比例四捨五入後加起來不一定剛好 100。

</details>

**4.** 依到職日排序，列出每個人到職時「公司累計人數」；再改成每個部門各自累計。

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

```sql
SELECT dept_id,
       name,
       hire_date,
       COUNT(*) OVER (PARTITION BY dept_id ORDER BY hire_date, emp_id) AS headcount_so_far
FROM employees
WHERE dept_id IS NOT NULL
ORDER BY dept_id, hire_date, emp_id;
```

<!-- output -->
| dept_id | name | hire_date | headcount_so_far |
|---|---|---|---|
| 1 | Alice Chen | 2018-03-01 | 1 |
| 1 | Bob Lin | 2019-07-15 | 2 |
| 1 | Carol Wu | 2020-01-10 | 3 |
| 1 | David Lee | 2021-05-20 | 4 |
| 2 | Frank Huang | 2019-11-11 | 1 |
| 2 | Grace Liu | 2020-06-01 | 2 |
| 2 | Henry Tsai | 2024-02-01 | 3 |
| 3 | Ivy Chang | 2018-08-08 | 1 |
| 3 | Jack Wang | 2021-03-15 | 2 |
| 3 | Kevin Yang | 2023-07-01 | 3 |
| 3 | Kevin Yang | 2023-07-01 | 4 |
| 4 | Lily Hsu | 2020-10-01 | 1 |

（12 列）
<!-- /output -->

Sales 的兩個 Kevin 同一天到職，`ORDER BY` 沒加 `emp_id` 的話，兩列會拿到一樣的累計值（都是 4）。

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
