# 第 8 章 經典題型【必考】

> **一句話重點**：經典題都是前面章節的組合；動手前先問清楚三件事：**同分怎麼算、`NULL` 怎麼算、沒有資料時回傳什麼**，再挑工具（[cheatsheet 的「題型 → 工具」](../cheatsheet.md#7-題型--工具)）。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 8.1 | [第二高的薪水](#81-第二高的薪水必考) | 【必考】 | 第二個**不同**的值；包成純量子查詢，沒有時回傳 `NULL` |
| 8.2 | [每個部門薪水最高的人](#82-每個部門薪水最高的人必考) | 【必考】 | 先算每組最大值再 JOIN 回來，或 `RANK() = 1`；同分都要列 |
| 8.3 | [找出重複的資料](#83-找出重複的資料必考) | 【必考】 | `GROUP BY` + `HAVING COUNT(*) > 1`；刪除前先 `SELECT`、在交易裡做 |
| 8.4 | [從沒擔任主管的員工](#84-從沒擔任主管的員工必考) | 【必考】 | 反連接用 `NOT EXISTS`；`manager_id` 有 `NULL`，`NOT IN` 會 0 列 |
| 8.5 | [薪水高於自己主管的員工](#85-薪水高於自己主管的員工必考) | 【必考】 | Self join，`e.manager_id = m.emp_id`；先問同薪算不算 |
| 8.6 | [每個部門人數與平均薪水](#86-每個部門人數與平均薪水必考) | 【必考】 | 從部門表 `LEFT JOIN`，`COUNT(e.emp_id)` |
| 8.7 | [前 N 名](#87-前-n-名必考) | 【必考】 | 先問同分；`ROW_NUMBER` / `RANK` / `DENSE_RANK` 三種答案 |

---

## 8.1 第二高的薪水【必考】

### 題目

找出全公司第二高的薪水；如果沒有第二高，回傳 `NULL`。

### 解法

**解法一：比最高薪低的裡面，最高的那個**

```sql
SELECT MAX(salary) AS second_highest
FROM employees
WHERE salary < (SELECT MAX(salary) FROM employees);
```

<!-- output -->
| second_highest |
|---|
| 125000 |

（1 列）
<!-- /output -->

**解法二：`DISTINCT` + `LIMIT 1 OFFSET 1`，外面再包一層純量子查詢**

```sql
SELECT (
    SELECT DISTINCT salary
    FROM employees
    WHERE salary IS NOT NULL
    ORDER BY salary DESC
    LIMIT 1 OFFSET 1
) AS second_highest;
```

<!-- output -->
| second_highest |
|---|
| 125000 |

（1 列）
<!-- /output -->

**解法三：`DENSE_RANK`（第 N 高都適用）**

```sql
SELECT MAX(salary) AS second_highest
FROM (
    SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) AS rnk
    FROM employees
    WHERE salary IS NOT NULL
) AS t
WHERE rnk = 2;
```

<!-- output -->
| second_highest |
|---|
| 125000 |

（1 列）
<!-- /output -->

**沒有第二高時：HR 只有 Lily 一個人**

```sql
SELECT MAX(salary) AS hr_second_highest
FROM employees
WHERE dept_id = 4
  AND salary < (SELECT MAX(salary) FROM employees WHERE dept_id = 4);
```

<!-- output -->
| hr_second_highest |
|---|
| NULL |

（1 列）
<!-- /output -->

<details>
<summary>先問清楚</summary>

| 問什麼 | 為什麼要問 | 沒得問時的假設 |
|---|---|---|
| 同分算一個還是兩個？ | 決定要不要 `DISTINCT`、用 `DENSE_RANK` 還是 `ROW_NUMBER` | 「第二高」是第二個**不同**的薪水 |
| 沒有第二高時回傳什麼？ | 0 列還是一列 `NULL` | 一列 `NULL` |
| 薪水是 `NULL` 的人怎麼算？ | 用 `ORDER BY` 時 `NULL` 可能排在最前面 | 排除 |

</details>

<details>
<summary>說明</summary>

- 「第二高」指的是第二個**不同**的薪水值，所以要 `DISTINCT`；「沒有時回傳 `NULL`」要靠純量子查詢：子查詢沒有列時，結果是 `NULL` 而不是 0 列。
- 解法三外層的 `MAX` 有兩個作用：同分時有好幾列也只回傳一個值；沒有第 2 名時回傳 `NULL`。
- 三種解法都能在沒有第二高時正確回傳 `NULL`。
- 類似 LeetCode 176、177。

</details>

<details>
<summary>常見錯誤</summary>

**第 N 高沒有加 `DISTINCT`**

題目：「Sales 部門第二高的薪水。」

```sql
SELECT salary
FROM employees
WHERE dept_id = 3
ORDER BY salary DESC
LIMIT 1 OFFSET 1;
```

<!-- output -->
| salary |
|---|
| 90000 |

（1 列）
<!-- /output -->

得到 90000，但 90000 是**最高**的薪水（Ivy 和 Jack 同分）。要寫成解法二：`DISTINCT` 加上外層的純量子查詢，答案是 70000。

**沒有資料時回傳 0 列，而不是 `NULL`**

直接 `LIMIT/OFFSET`，HR 沒有第二高：

```sql
SELECT DISTINCT salary
FROM employees
WHERE dept_id = 4
ORDER BY salary DESC
LIMIT 1 OFFSET 1;
```

<!-- output -->
| salary |
|---|

（0 列）
<!-- /output -->

回傳 0 列。題目要求「沒有就回傳 `NULL`」時，這樣不合格（應用程式拿不到那一列，也沒有欄位）。包成純量子查詢（解法二），子查詢沒有列，值就是 `NULL`。

**用 `ORDER BY` + `LIMIT 1` 找最小值，被 `NULL` 搶走**

題目：「薪水最低的員工。」

```sql
SELECT name, salary FROM employees ORDER BY salary LIMIT 1;
```

<!-- output -->
| name | salary |
|---|---|
| Henry Tsai | NULL |

（1 列）
<!-- /output -->

得到 Henry 和 `NULL`：SQLite 把 `NULL` 當最小值，`ASC` 時排第一。換成 PostgreSQL，`NULL` 被當成最大值，同樣的問題會出現在 `ORDER BY salary DESC LIMIT 1`（找最高薪）。排除 `NULL`，或用聚合函式（本來就跳過 `NULL`）：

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

<details>
<summary>口答與追問</summary>

**面試官：怎麼找第二高的薪水？**

第二高的薪水，我會在比最高薪低的薪水裡取最大值，因為聚合函式沒資料時回傳 NULL，正好符合題目要求。如果用 ORDER BY 加 LIMIT OFFSET，就要加 DISTINCT 並包成純量子查詢。例如兩個人同為最高薪，沒加 DISTINCT 就會拿錯。

- 追問：改成第 N 高？→ `DISTINCT` + `ORDER BY salary DESC LIMIT 1 OFFSET N-1` 包成純量子查詢，或 `DENSE_RANK() = N` 外面包 `MAX`。全公司只有 9 種不同的薪水，第 10 高不存在，兩種寫法都會回傳 `NULL`。
- 追問：N 是參數怎麼寫？→ 應用程式裡用參數化查詢把 N − 1 帶進 `OFFSET ?`（[第 10 章](10-sql-for-ai-engineers.md)）。

</details>

---

## 8.2 每個部門薪水最高的人【必考】

### 題目

列出每個部門薪水最高的員工（部門名稱、姓名、薪水），同分的都要列出來。

### 解法

**解法一：先聚合，再 JOIN 回來**

```sql
SELECT d.dept_name, e.name, e.salary
FROM employees e
JOIN departments d ON d.dept_id = e.dept_id
JOIN (
    SELECT dept_id, MAX(salary) AS max_salary
    FROM employees
    GROUP BY dept_id
) AS m ON m.dept_id = e.dept_id AND m.max_salary = e.salary
ORDER BY d.dept_id, e.name;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Engineering | Alice Chen | 150000 |
| Data | Grace Liu | 125000 |
| Sales | Ivy Chang | 90000 |
| Sales | Jack Wang | 90000 |
| HR | Lily Hsu | 75000 |

（5 列）
<!-- /output -->

**解法二：`RANK()`**

```sql
WITH ranked AS (
    SELECT dept_id, name, salary,
           RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
    FROM employees
)
SELECT d.dept_name, r.name, r.salary
FROM ranked r
JOIN departments d ON d.dept_id = r.dept_id
WHERE r.rnk = 1
ORDER BY d.dept_id, r.name;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Engineering | Alice Chen | 150000 |
| Data | Grace Liu | 125000 |
| Sales | Ivy Chang | 90000 |
| Sales | Jack Wang | 90000 |
| HR | Lily Hsu | 75000 |

（5 列）
<!-- /output -->

**解法三：相關子查詢**

```sql
SELECT d.dept_name, e.name, e.salary
FROM employees e
JOIN departments d ON d.dept_id = e.dept_id
WHERE e.salary = (
    SELECT MAX(e2.salary) FROM employees e2 WHERE e2.dept_id = e.dept_id
)
ORDER BY d.dept_id, e.name;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Engineering | Alice Chen | 150000 |
| Data | Grace Liu | 125000 |
| Sales | Ivy Chang | 90000 |
| Sales | Jack Wang | 90000 |
| HR | Lily Hsu | 75000 |

（5 列）
<!-- /output -->

<details>
<summary>先問清楚</summary>

- 同分都要列嗎？要的話用 `RANK`，不能用 `ROW_NUMBER`（[7.2](07-window-functions.md#72-row_number--rank--dense_rank常考)）。
- 沒有員工的部門（Legal）、沒有部門的員工（Mike）要不要出現？這裡 `JOIN departments` 讓兩者都不出現；要列出沒有員工的部門，就從 `departments` 出發 `LEFT JOIN`，那一列的姓名、薪水是 `NULL`。

</details>

<details>
<summary>說明</summary>

- 「每組最大值」用 `GROUP BY` 就算得出來，但「是誰」不行（[2.7](02-aggregation-grouping.md#27-select-裡放了不在-group-by-的欄位常考)）。所以先算每組的最大值，再拿回去比對員工。
- Sales 的 Ivy 和 Jack 都出現了。
- Mike 沒有部門：在解法一的子查詢裡自成一組，但 JOIN 時 `NULL = NULL` 不成立，所以不會出現。
- 類似 LeetCode 184。

</details>

<details>
<summary>常見錯誤</summary>

- **裸欄位**：`SELECT dept_id, name, MAX(salary) ... GROUP BY dept_id` 在 SQLite 會跑，但 Sales 只出現一個人（同分的被吃掉），PostgreSQL、SQL Server 直接報錯（[2.7](02-aggregation-grouping.md#27-select-裡放了不在-group-by-的欄位常考)）。
- **用 `ROW_NUMBER() = 1`**：同分一樣只留一個，而且留誰沒有保證（[7.2](07-window-functions.md#72-row_number--rank--dense_rank常考)）。

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼找每個部門薪水最高的人？**

每個部門薪水最高的人，我會先用 GROUP BY 算出每個部門的最高薪，再 JOIN 回員工表比對，或用 RANK 依部門排名取第一。不能在 GROUP BY 裡直接選姓名，因為一組有很多人。用 RANK 而不是 ROW_NUMBER，同分的人才會一起列出。

</details>

---

## 8.3 找出重複的資料【必考】

### 題目

email 有重複：找出重複的 email 和出現次數、列出重複資料的完整內容，再刪除重複（每個 email 保留 `emp_id` 最小的那筆）。

### 解法

**找出重複**

```sql
SELECT email, COUNT(*) AS cnt
FROM employees
GROUP BY email
HAVING COUNT(*) > 1;
```

<!-- output -->
| email | cnt |
|---|---|
| kevin.yang@corp.com | 2 |

（1 列）
<!-- /output -->

**列出重複資料的完整內容**

```sql
SELECT emp_id, name, email, dept_id
FROM (
    SELECT *, COUNT(*) OVER (PARTITION BY email) AS cnt
    FROM employees
) AS t
WHERE cnt > 1
ORDER BY emp_id;
```

<!-- output -->
| emp_id | name | email | dept_id |
|---|---|---|---|
| 10 | Kevin Yang | kevin.yang@corp.com | 3 |
| 13 | Kevin Yang | kevin.yang@corp.com | 3 |

（2 列）
<!-- /output -->

**刪除前先列出會被刪掉的列**

```sql
SELECT emp_id, name, email
FROM employees
WHERE emp_id NOT IN (SELECT MIN(emp_id) FROM employees GROUP BY email);
```

<!-- output -->
| emp_id | name | email |
|---|---|---|
| 13 | Kevin Yang | kevin.yang@corp.com |

（1 列）
<!-- /output -->

**在交易裡刪除，確認沒有重複再 `COMMIT`**

```sql
BEGIN;
DELETE FROM employees
WHERE emp_id NOT IN (SELECT MIN(emp_id) FROM employees GROUP BY email);
SELECT email, COUNT(*) AS cnt FROM employees GROUP BY email HAVING COUNT(*) > 1;
COMMIT;
SELECT COUNT(*) AS remaining FROM employees;
```

<!-- output -->
第 1 個查詢的結果：

| email | cnt |
|---|---|

（0 列）

第 2 個查詢的結果：

| remaining |
|---|
| 12 |

（1 列）
<!-- /output -->

<details>
<summary>先問清楚</summary>

- 大小寫或前後空白不同算重複嗎？通常算，分組前先正規化：`GROUP BY LOWER(TRIM(email))`。
- 刪除時每組保留哪一筆？這裡保留 `emp_id` 最小的。

</details>

<details>
<summary>說明</summary>

- 依「判斷重複的欄位」分組，留下筆數大於 1 的組。要保留每一列的完整內容，就用視窗函式數每個 email 出現幾次。
- 刪除前先用 `SELECT` 確認範圍，再用同一個條件 `DELETE`；放在交易裡，刪完檢查沒有重複了（第 1 個查詢回傳 0 列）才 `COMMIT`（交易見[第 9 章](09-concepts.md)）。刪掉的是 `emp_id = 13`，剩 12 筆。
- 這裡的 `NOT IN` 是安全的：`MIN(emp_id)` 不會是 `NULL`（主鍵）。用視窗函式也可以找出要刪的列：`ROW_NUMBER() OVER (PARTITION BY email ORDER BY emp_id) > 1`。
- 類似 LeetCode 182、196。

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼找出並刪除重複的資料？**

找重複的資料，是依判斷重複的欄位分組，再用 HAVING 篩出筆數大於一的組。刪除時每組保留一筆，例如編號最小的，其他刪掉。例如同一個 email 出現兩次，就刪掉編號比較大的那筆，再加唯一約束避免再發生。

- 追問：怎麼從根本避免重複？→ 加 `UNIQUE` 約束。現在的資料已經有重複，直接加會失敗：

<!-- verify: error -->
```sql
CREATE UNIQUE INDEX ux_employees_email ON employees (email);
```

<!-- output -->
```text
Error: UNIQUE constraint failed: employees.email
```
<!-- /output -->

</details>

---

## 8.4 從沒擔任主管的員工【必考】

### 題目

找出從來沒有擔任任何人主管的員工。

### 解法

**`NOT EXISTS`（首選）**

```sql
SELECT e.emp_id, e.name
FROM employees e
WHERE NOT EXISTS (
    SELECT 1 FROM employees r WHERE r.manager_id = e.emp_id
)
ORDER BY e.emp_id;
```

<!-- output -->
| emp_id | name |
|---|---|
| 3 | Carol Wu |
| 4 | David Lee |
| 6 | Grace Liu |
| 7 | Henry Tsai |
| 9 | Jack Wang |
| 10 | Kevin Yang |
| 11 | Lily Hsu |
| 12 | Mike Kuo |
| 13 | Kevin Yang |

（9 列）
<!-- /output -->

**自己 `LEFT JOIN` 自己，篩配對不到的列**

```sql
SELECT e.emp_id, e.name
FROM employees e
LEFT JOIN employees r ON r.manager_id = e.emp_id
WHERE r.emp_id IS NULL
ORDER BY e.emp_id;
```

<!-- output -->
| emp_id | name |
|---|---|
| 3 | Carol Wu |
| 4 | David Lee |
| 6 | Grace Liu |
| 7 | Henry Tsai |
| 9 | Jack Wang |
| 10 | Kevin Yang |
| 11 | Lily Hsu |
| 12 | Mike Kuo |
| 13 | Kevin Yang |

（9 列）
<!-- /output -->

<details>
<summary>說明</summary>

「從沒」= 反連接，三種寫法分別在第 3、4、5 章：

| 寫法 | 結果 | 備註 |
|---|---|---|
| `NOT EXISTS` | 9 人 ✅ | 首選，不怕 `NULL`（[5.2](05-subquery-cte.md#52-in-vs-exists常考)） |
| `LEFT JOIN ... WHERE r.emp_id IS NULL` | 9 人 ✅ | 要檢查右表的主鍵（[3.3](03-join.md#33-反連接找出沒有對應的資料必考)） |
| `NOT IN (SELECT manager_id FROM employees)` | 0 列 ❌ | Alice 的 `manager_id` 是 `NULL`（[4.6](04-null.md#46-not-in-遇到-null必考)） |

類似 LeetCode 183。

</details>

<details>
<summary>常見錯誤</summary>

**用 `NOT IN`**

```sql
SELECT emp_id, name
FROM employees
WHERE emp_id NOT IN (SELECT manager_id FROM employees);
```

<!-- output -->
| emp_id | name |
|---|---|

（0 列）
<!-- /output -->

一列都查不到：Alice 沒有主管，`manager_id` 有一個 `NULL`，`NOT IN` 就不可能成立。一定要用 `NOT IN` 的話，子查詢加 `WHERE manager_id IS NOT NULL`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼找從來沒有擔任主管的員工？**

這是反連接，我會用 NOT EXISTS，檢查沒有任何員工的主管編號等於這個人。不用 NOT IN，因為最上層主管的主管編號是 NULL，子查詢有一個 NULL，NOT IN 就回傳零列。另一種寫法是自己 LEFT JOIN 自己，再篩配對不到的列。

- 追問：「有員工、但沒有任何專案的部門」？→ 兩個條件：`EXISTS (員工) AND NOT EXISTS (專案)`，答案是 HR（練習 4）。

</details>

---

## 8.5 薪水高於自己主管的員工【必考】

### 題目

找出薪水比自己的直屬主管高的員工，列出員工和主管的姓名、薪水。

### 解法

```sql
SELECT e.name   AS employee,
       e.salary AS emp_salary,
       m.name   AS manager,
       m.salary AS mgr_salary
FROM employees e
JOIN employees m ON e.manager_id = m.emp_id
WHERE e.salary > m.salary;
```

<!-- output -->
| employee | emp_salary | manager | mgr_salary |
|---|---|---|---|
| Grace Liu | 125000 | Frank Huang | 110000 |

（1 列）
<!-- /output -->

<details>
<summary>先問清楚</summary>

- 薪水相同算不算？Carol 和 Bob、Jack 和 Ivy 薪水**相同**：`>` 不會選到，`>=` 會，差了兩個人。
- 沒有主管的人要列嗎？Alice 沒有主管，INNER JOIN 本來就配對不到，這裡剛好是對的；如果題目要「沒有主管也列出」，改成 LEFT JOIN，條件要放在 `ON` 或另外處理 `NULL`。

</details>

<details>
<summary>說明</summary>

- 員工和主管在同一張表 → self join（[3.5](03-join.md#35-self-join員工與主管必考)），`e` 是員工、`m` 是主管，配對條件是 `e.manager_id = m.emp_id`。
- 只有 Grace（125000 > Frank 的 110000）。Henry 的薪水是 `NULL`，比較結果是 UNKNOWN，不會被選到。
- 類似 LeetCode 181。

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼找薪水比自己主管高的員工？**

薪水高於自己主管的員工是 self join，把員工表取兩個別名，一個當員工、一個當主管，用主管編號對到員工編號，再比較兩邊的薪水。要先確認相同薪水算不算。在這份資料裡用大於只有一個人，用大於等於會多出兩個人。

- 追問：要比「主管的主管」？→ 再 JOIN 一次：`JOIN employees mm ON m.manager_id = mm.emp_id`。不定層數要用 `WITH RECURSIVE`。

</details>

---

## 8.6 每個部門人數與平均薪水【必考】

### 題目

列出每個部門的名稱、人數、平均薪水；沒有員工的部門人數顯示 0。

### 解法

```sql
SELECT d.dept_name,
       COUNT(e.emp_id)         AS headcount,
       ROUND(AVG(e.salary), 2) AS avg_salary
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount | avg_salary |
|---|---|---|
| Engineering | 4 | 121250.0 |
| Data | 3 | 117500.0 |
| Sales | 4 | 80000.0 |
| HR | 1 | 75000.0 |
| Legal | 0 | NULL |

（5 列）
<!-- /output -->

<details>
<summary>先問清楚</summary>

- 沒有部門的員工（Mike）要算進來嗎？要的話改成從 `employees` 出發 `LEFT JOIN departments`，用 `COALESCE(d.dept_name, '(none)')` 分組。
- 沒有員工的部門，平均薪水要顯示什麼？Legal 的平均是 `NULL`（沒有任何薪水可以平均）。報表需要時可以 `COALESCE(..., 0)`，但「平均 0 元」可能造成誤解，先和需求方確認。

</details>

<details>
<summary>說明</summary>

- 「每個部門都要列」→ 從 `departments` 出發 `LEFT JOIN`；人數用 `COUNT(e.emp_id)` 才不會把 LEFT JOIN 補出來的列算成 1（[4.3](04-null.md#43-count-vs-count欄位必考)）。
- Data 的平均是 117500：Henry 的 `NULL` 不算進分母（3 人，但平均只用 2 人）。

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼算每個部門的人數和平均薪水？**

每個部門的人數與平均薪水，要從部門表 LEFT JOIN 員工表再分組，沒有員工的部門才會出現。人數要 COUNT 員工主鍵，不能用 COUNT 星號，否則沒有員工的部門會變成一人。平均薪水會自動跳過 NULL，分母只算有薪水的人。

- 追問：只列出平均薪水高於全公司平均的部門？→ 加 `HAVING AVG(e.salary) > (SELECT AVG(salary) FROM employees)`。

</details>

---

## 8.7 前 N 名【必考】

### 題目

列出全公司薪水前 3 名的員工。

### 解法

**三種定義一次算出來**

```sql
WITH ranked AS (
    SELECT name, salary,
           ROW_NUMBER() OVER (ORDER BY salary DESC, emp_id) AS row_num,
           RANK()       OVER (ORDER BY salary DESC)         AS rnk,
           DENSE_RANK() OVER (ORDER BY salary DESC)         AS dense_rnk
    FROM employees
    WHERE salary IS NOT NULL
)
SELECT * FROM ranked
WHERE dense_rnk <= 4
ORDER BY salary DESC, row_num;
```

<!-- output -->
| name | salary | row_num | rnk | dense_rnk |
|---|---|---|---|---|
| Alice Chen | 150000 | 1 | 1 | 1 |
| Grace Liu | 125000 | 2 | 2 | 2 |
| Bob Lin | 120000 | 3 | 3 | 3 |
| Carol Wu | 120000 | 4 | 3 | 3 |
| Frank Huang | 110000 | 5 | 5 | 4 |

（5 列）
<!-- /output -->

<details>
<summary>先問清楚</summary>

「前 3 名」的定義是什麼？三種解讀，三種答案：

| 定義 | 寫法 | 前 3 名 |
|---|---|---|
| 剛好 3 個人 | `ROW_NUMBER() <= 3` 或 `LIMIT 3` | Alice、Grace、Bob（Carol 同分被切掉） |
| 名次前 3（同分都算） | `RANK() <= 3` | Alice、Grace、Bob、Carol |
| 前 3 個不同的薪水 | `DENSE_RANK() <= 3` | Alice、Grace、Bob、Carol |

</details>

<details>
<summary>說明</summary>

- `RANK` 和 `DENSE_RANK` 在「前 3 名」剛好一樣；換成「前 4 名」就不同了：`RANK() <= 4` 還是那 4 個人（Frank 是第 5 名），`DENSE_RANK() <= 4` 會多出 Frank（第 4 個不同的薪水）。
- 在 CTE 裡算好排名，外層再篩（視窗函式不能放 `WHERE`）。「**每個部門**前 N 名」就是加上 `PARTITION BY dept_id`，見 [7.4](07-window-functions.md#74-每個部門薪水前-n-名常考)。
- 類似 LeetCode 185。

</details>

<details>
<summary>口答與追問</summary>

**面試官：取前 N 名時要先確認什麼？**

前 N 名要先問清楚同分怎麼算。剛好 N 個人用 ROW_NUMBER，名次在前 N 用 RANK，前 N 個不同的值用 DENSE_RANK，在 CTE 裡排好名，外層再篩。例如薪水前三名，用 LIMIT 三會切掉一個同分的人，用 RANK 則列出四個人。

- 追問：沒有視窗函式（例如 MySQL 5.7）怎麼寫？→ 相關子查詢：「比我高的不同薪水少於 N 個」：

```sql
SELECT e.name, e.salary
FROM employees e
WHERE e.salary IS NOT NULL
  AND (SELECT COUNT(DISTINCT e2.salary) FROM employees e2 WHERE e2.salary > e.salary) < 3
ORDER BY e.salary DESC, e.emp_id;
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Grace Liu | 125000 |
| Bob Lin | 120000 |
| Carol Wu | 120000 |

（4 列）
<!-- /output -->

結果等於 `DENSE_RANK() <= 3`。`e.salary IS NOT NULL` 不能省：Henry 的 `NULL` 和任何人比都是 UNKNOWN，`COUNT` 是 0，會被誤選進來。

</details>

---

## 練習題

**1.** 找出全公司第三高的薪水；再改成只看 Data 部門（沒有的話回傳 `NULL`）。

<details>
<summary>答案</summary>

```sql
SELECT (
    SELECT DISTINCT salary FROM employees
    WHERE salary IS NOT NULL
    ORDER BY salary DESC LIMIT 1 OFFSET 2
) AS third_highest;
```

<!-- output -->
| third_highest |
|---|
| 120000 |

（1 列）
<!-- /output -->

```sql
SELECT (
    SELECT DISTINCT salary FROM employees
    WHERE dept_id = 2 AND salary IS NOT NULL
    ORDER BY salary DESC LIMIT 1 OFFSET 2
) AS data_third_highest;
```

<!-- output -->
| data_third_highest |
|---|
| NULL |

（1 列）
<!-- /output -->

Data 只有兩個有薪水的人（Henry 是 `NULL`），所以沒有第三高。

</details>

**2.** 列出每個部門薪水**最低**的人（部門名稱、姓名、薪水），同分都要列。

<details>
<summary>答案</summary>

```sql
SELECT d.dept_name, e.name, e.salary
FROM employees e
JOIN departments d ON d.dept_id = e.dept_id
JOIN (
    SELECT dept_id, MIN(salary) AS min_salary
    FROM employees
    GROUP BY dept_id
) AS m ON m.dept_id = e.dept_id AND m.min_salary = e.salary
ORDER BY d.dept_id, e.name;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Engineering | David Lee | 95000 |
| Data | Frank Huang | 110000 |
| Sales | Kevin Yang | 70000 |
| Sales | Kevin Yang | 70000 |
| HR | Lily Hsu | 75000 |

（5 列）
<!-- /output -->

Sales 的兩筆 Kevin Yang 都出現了，這是重複資料造成的，提醒我們做報表前要先處理重複。

</details>

**3.** 找出重複的姓名，列出姓名、出現次數，以及這些列的 `emp_id`（用逗號串起來）。

<details>
<summary>答案</summary>

```sql
SELECT name,
       COUNT(*)              AS cnt,
       GROUP_CONCAT(emp_id)  AS emp_ids
FROM employees
GROUP BY name
HAVING COUNT(*) > 1;
```

<!-- output -->
| name | cnt | emp_ids |
|---|---|---|
| Kevin Yang | 2 | 10,13 |

（1 列）
<!-- /output -->

`GROUP_CONCAT` 是 SQLite / MySQL 的寫法，PostgreSQL / SQL Server 是 `STRING_AGG`，見 [dialects.md](../dialects.md#11-字串聚合把多列串成一個字串)。

</details>

**4.** 找出「有員工、但沒有任何專案」的部門。

<details>
<summary>答案</summary>

```sql
SELECT d.dept_name
FROM departments d
WHERE EXISTS     (SELECT 1 FROM employees e WHERE e.dept_id = d.dept_id)
  AND NOT EXISTS (SELECT 1 FROM projects p WHERE p.dept_id = d.dept_id);
```

<!-- output -->
| dept_name |
|---|
| HR |

（1 列）
<!-- /output -->

</details>

**5.** 找出「薪水高於自己部門平均，**而且**高於自己主管」的員工。

<details>
<summary>答案</summary>

```sql
WITH with_avg AS (
    SELECT emp_id, name, salary, manager_id,
           AVG(salary) OVER (PARTITION BY dept_id) AS dept_avg
    FROM employees
    WHERE dept_id IS NOT NULL
)
SELECT e.name, e.salary, ROUND(e.dept_avg, 2) AS dept_avg, m.name AS manager, m.salary AS mgr_salary
FROM with_avg e
JOIN employees m ON m.emp_id = e.manager_id
WHERE e.salary > e.dept_avg
  AND e.salary > m.salary;
```

<!-- output -->
| name | salary | dept_avg | manager | mgr_salary |
|---|---|---|---|---|
| Grace Liu | 125000 | 117500.0 | Frank Huang | 110000 |

（1 列）
<!-- /output -->

Ivy 和 Jack 高於 Sales 平均，但他們的主管（Alice、Ivy）薪水不比他們低；最後只剩 Grace。

</details>

---

[← 上一章：視窗函式](07-window-functions.md) · [回目錄](../README.md) · [下一章：觀念口答題 →](09-concepts.md)
