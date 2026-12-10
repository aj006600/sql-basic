# 第 3 章 JOIN【必考】

> **一句話重點**：`JOIN` 用 `ON` 的條件把兩張表的列配對起來；四種 JOIN 的差別只在於「**配對不到的列要不要留下來**」，留下來的那一邊會用 `NULL` 補欄位。

| 考點 | 優先級 |
|---|---|
| `INNER` / `LEFT` / `RIGHT` / `FULL OUTER` 的差別 | 【必考】 |
| `ON` 的角色 | 【必考】 |
| `LEFT JOIN` + `IS NULL` 找「沒有對應」的資料（反連接） | 【必考】 |
| 條件寫在 `ON` 和寫在 `WHERE` 的差別 | 【必考】 |
| Self join（員工與主管） | 【必考】 |
| 三張表的 JOIN | 【常考】 |
| JOIN 造成列數膨脹的原因 | 【常考】 |

本章用到的兩個「對不到」的情況：**Mike 沒有部門**（`dept_id` 是 `NULL`）、**Legal 部門沒有員工**。

---

## 語法與最小範例

### 四種 JOIN【必考】

```text
SELECT ...
FROM 左表 AS a
[INNER | LEFT | RIGHT | FULL OUTER] JOIN 右表 AS b
  ON a.欄位 = b.欄位;
```

| JOIN | 留下哪些列 | 對不到時 | employees ⋈ departments 的列數 |
|---|---|---|---:|
| `INNER JOIN`（可簡寫 `JOIN`） | 兩邊都配對成功的 | 兩邊都丟掉 | 12 |
| `LEFT JOIN` | 左表全部 | 右表欄位補 `NULL` | 13 |
| `RIGHT JOIN` | 右表全部 | 左表欄位補 `NULL` | 13 |
| `FULL OUTER JOIN` | 兩邊全部 | 哪邊對不到就補哪邊 | 14 |
| `CROSS JOIN` | 每列 × 每列（笛卡兒積） | — | 65 |

同一組資料、同一個 `ON`，五種 JOIN 一次算列數：

```sql
SELECT 'INNER JOIN' AS join_type, COUNT(*) AS row_count
FROM employees e INNER JOIN departments d ON e.dept_id = d.dept_id
UNION ALL
SELECT 'LEFT JOIN', COUNT(*)
FROM employees e LEFT JOIN departments d ON e.dept_id = d.dept_id
UNION ALL
SELECT 'RIGHT JOIN', COUNT(*)
FROM employees e RIGHT JOIN departments d ON e.dept_id = d.dept_id
UNION ALL
SELECT 'FULL OUTER JOIN', COUNT(*)
FROM employees e FULL OUTER JOIN departments d ON e.dept_id = d.dept_id
UNION ALL
SELECT 'CROSS JOIN', COUNT(*)
FROM employees CROSS JOIN departments;
```

<!-- output -->
| join_type | row_count |
|---|---|
| INNER JOIN | 12 |
| LEFT JOIN | 13 |
| RIGHT JOIN | 13 |
| FULL OUTER JOIN | 14 |
| CROSS JOIN | 65 |

（5 列）
<!-- /output -->

- INNER 12 列：13 個員工扣掉 Mike（沒部門）。Legal 沒人，也不會出現。
- LEFT 13 列：員工全留，Mike 的部門名稱補 `NULL`。
- RIGHT 13 列：部門全留，12 個有部門的員工 + Legal（員工欄位補 `NULL`）。
- FULL 14 列：12 + Mike + Legal。
- CROSS 65 列：13 × 5，沒有任何配對條件。

> **版本需求**：SQLite 從 **3.39.0**（2022-06）才支援 `RIGHT JOIN` 和 `FULL OUTER JOIN`，更舊的版本會報語法錯誤，替代寫法在下面。本教材在 SQLite 3.51.0 驗證。MySQL 的 JOIN 語法沒有 `FULL OUTER JOIN`，見 [dialects.md](../dialects.md)。

### 四種 JOIN 實際的結果

**INNER JOIN**：只留配對成功的。

```sql
SELECT e.name, d.dept_name
FROM employees e
INNER JOIN departments d ON e.dept_id = d.dept_id
ORDER BY e.emp_id;
```

<!-- output -->
| name | dept_name |
|---|---|
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| Kevin Yang | Sales |

（12 列）
<!-- /output -->

**LEFT JOIN**：員工全留，Mike 沒有部門 → `dept_name` 是 `NULL`。

```sql
SELECT e.name, d.dept_name
FROM employees e
LEFT JOIN departments d ON e.dept_id = d.dept_id
ORDER BY e.emp_id;
```

<!-- output -->
| name | dept_name |
|---|---|
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| Mike Kuo | NULL |
| Kevin Yang | Sales |

（13 列）
<!-- /output -->

**RIGHT JOIN**：部門全留，Legal 沒有員工 → `name` 是 `NULL`。

```sql
SELECT e.name, d.dept_name
FROM employees e
RIGHT JOIN departments d ON e.dept_id = d.dept_id
ORDER BY d.dept_id, e.emp_id;
```

<!-- output -->
| name | dept_name |
|---|---|
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| NULL | Legal |

（13 列）
<!-- /output -->

RIGHT JOIN 等於把兩張表換位置的 LEFT JOIN。實務上大家習慣統一寫 LEFT JOIN，舊版 SQLite 也只能這樣寫：

```sql
SELECT e.name, d.dept_name
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
ORDER BY d.dept_id, e.emp_id;
```

<!-- output -->
| name | dept_name |
|---|---|
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| NULL | Legal |

（13 列）
<!-- /output -->

**FULL OUTER JOIN**：兩邊都留，Mike 和 Legal 都出現。

```sql
SELECT e.name, d.dept_name
FROM employees e
FULL OUTER JOIN departments d ON e.dept_id = d.dept_id
ORDER BY d.dept_id, e.emp_id;
```

<!-- output -->
| name | dept_name |
|---|---|
| Mike Kuo | NULL |
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| NULL | Legal |

（14 列）
<!-- /output -->

不支援 FULL OUTER JOIN 時（舊版 SQLite、MySQL）的替代寫法：**LEFT JOIN 的全部結果** + **右表對不到的列**，用 `UNION ALL` 接起來：

```sql
SELECT e.name, d.dept_name
FROM employees e
LEFT JOIN departments d ON e.dept_id = d.dept_id
UNION ALL
SELECT NULL, d.dept_name
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.emp_id IS NULL;
```

<!-- output -->
| name | dept_name |
|---|---|
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| Mike Kuo | NULL |
| Kevin Yang | Sales |
| NULL | Legal |

（14 列）
<!-- /output -->

一樣是 14 列。為什麼不用 `UNION`？見陷阱 3。

### ON 的角色【必考】

`ON` 決定「哪兩列算配對成功」。拿掉配對條件，就是 CROSS JOIN（每列都和每列配）：

```sql
SELECT COUNT(*) AS row_count
FROM employees e
CROSS JOIN departments d;
```

<!-- output -->
| row_count |
|---|
| 65 |

（1 列）
<!-- /output -->

`ON` 不一定是「主鍵 = 外鍵」，任何條件都可以，例如 `e.salary > m.salary`、`a.date BETWEEN b.start AND b.end`。但條件寫錯，結果就會悄悄變錯，不會報錯。

### LEFT JOIN + IS NULL：反連接【必考】

「找出**沒有**員工的部門」：用 LEFT JOIN 把部門全留下來，再挑出「右表配對不到」的那幾列。

```sql
SELECT d.dept_id, d.dept_name
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.emp_id IS NULL;
```

<!-- output -->
| dept_id | dept_name |
|---|---|
| 5 | Legal |

（1 列）
<!-- /output -->

`IS NULL` 要檢查**右表一定不會是 `NULL` 的欄位**（主鍵或 JOIN 用的欄位），原因見陷阱 1。同一題也可以用 `NOT EXISTS` 寫（第 5 章）。

### 條件寫在 ON 和寫在 WHERE 的差別【必考】

題目：「列出**所有**部門，以及各部門薪水 10 萬以上的員工（沒有的話也要列出部門）。」

條件寫在 `ON`：只影響「怎麼配對」，部門一個都不會少。

```sql
SELECT d.dept_name, e.name, e.salary
FROM departments d
LEFT JOIN employees e
  ON e.dept_id = d.dept_id
 AND e.salary >= 100000
ORDER BY d.dept_id, e.emp_id;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Engineering | Alice Chen | 150000 |
| Engineering | Bob Lin | 120000 |
| Engineering | Carol Wu | 120000 |
| Data | Frank Huang | 110000 |
| Data | Grace Liu | 125000 |
| Sales | NULL | NULL |
| HR | NULL | NULL |
| Legal | NULL | NULL |

（8 列）
<!-- /output -->

條件寫在 `WHERE`：先 JOIN 完才篩，補出來的 `NULL` 列都被篩掉 → 效果等於 INNER JOIN。

```sql
SELECT d.dept_name, e.name, e.salary
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.salary >= 100000
ORDER BY d.dept_id, e.emp_id;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Engineering | Alice Chen | 150000 |
| Engineering | Bob Lin | 120000 |
| Engineering | Carol Wu | 120000 |
| Data | Frank Huang | 110000 |
| Data | Grace Liu | 125000 |

（5 列）
<!-- /output -->

| | INNER JOIN | LEFT JOIN（右表的條件） |
|---|---|---|
| 寫在 `ON` | 結果相同 | 只影響配對，左表全部保留 |
| 寫在 `WHERE` | 結果相同 | JOIN 完再篩，補 `NULL` 的列被丟掉 → 變成 INNER JOIN |

### Self join：員工與主管【必考】

同一張表用兩個別名，當成兩張表來 JOIN。`e` 是員工、`m` 是主管：

```sql
SELECT e.name   AS employee,
       m.name   AS manager
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.emp_id
ORDER BY e.emp_id;
```

<!-- output -->
| employee | manager |
|---|---|
| Alice Chen | NULL |
| Bob Lin | Alice Chen |
| Carol Wu | Bob Lin |
| David Lee | Bob Lin |
| Frank Huang | Alice Chen |
| Grace Liu | Frank Huang |
| Henry Tsai | Frank Huang |
| Ivy Chang | Alice Chen |
| Jack Wang | Ivy Chang |
| Kevin Yang | Ivy Chang |
| Lily Hsu | Alice Chen |
| Mike Kuo | Bob Lin |
| Kevin Yang | Ivy Chang |

（13 列）
<!-- /output -->

用 LEFT JOIN 是為了保留**沒有主管**的 Alice；改成 INNER JOIN 她就會消失。

### 三張表的 JOIN【常考】

一個 JOIN 接一個，每次都把「目前的結果」和下一張表配對。列出每個專案、所屬部門、負責人：

```sql
SELECT p.project_name,
       d.dept_name,
       e.name AS lead_name
FROM projects p
JOIN departments d ON p.dept_id = d.dept_id
LEFT JOIN employees e ON p.lead_id = e.emp_id
ORDER BY p.project_id;
```

<!-- output -->
| project_name | dept_name | lead_name |
|---|---|---|
| Search Revamp | Engineering | Bob Lin |
| Mobile App | Engineering | Carol Wu |
| Churn Model | Data | Grace Liu |
| RAG Chatbot | Data | NULL |
| Q4 Campaign | Sales | Ivy Chang |

（5 列）
<!-- /output -->

RAG Chatbot 還沒有負責人（`lead_id` 是 `NULL`），所以負責人那一段用 LEFT JOIN 才不會把它丟掉。

### JOIN 造成列數膨脹的原因【常考】

一對多 JOIN 時，「一」那邊的每一列會**重複**出現「多」那邊的次數。從同一張表同時接兩個一對多的關係，次數會**相乘**：

```sql
SELECT d.dept_name,
       COUNT(e.emp_id)     AS employee_rows,
       COUNT(p.project_id) AS project_rows,
       SUM(p.budget)       AS total_budget
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
LEFT JOIN projects  p ON p.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name;
```

<!-- output -->
| dept_name | employee_rows | project_rows | total_budget |
|---|---|---|---|
| Engineering | 8 | 8 | 3200000 |
| Data | 6 | 6 | 1650000 |
| Sales | 4 | 4 | 600000 |
| HR | 1 | 0 | NULL |
| Legal | 0 | 0 | NULL |

（5 列）
<!-- /output -->

Engineering 實際上是 4 個人、2 個專案、總預算 800000，但 JOIN 之後每個人都配上 2 個專案，變成 4 × 2 = 8 列，預算被重複加了 4 次。修正方法見陷阱 4。

---

## 實際執行的例子

### 例 1：每個部門的人數（沒有員工的部門顯示 0）

```sql
SELECT d.dept_name, COUNT(e.emp_id) AS headcount
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount |
|---|---|
| Engineering | 4 |
| Data | 3 |
| Sales | 4 |
| HR | 1 |
| Legal | 0 |

（5 列）
<!-- /output -->

要用 `COUNT(e.emp_id)` 而不是 `COUNT(*)`：Legal 那一列是 LEFT JOIN 補出來的，`COUNT(*)` 會把它算成 1。

### 例 2：每位主管帶幾個人

```sql
SELECT m.name AS manager, COUNT(*) AS direct_reports
FROM employees e
JOIN employees m ON e.manager_id = m.emp_id
GROUP BY m.emp_id, m.name
ORDER BY direct_reports DESC, m.name;
```

<!-- output -->
| manager | direct_reports |
|---|---|
| Alice Chen | 4 |
| Bob Lin | 3 |
| Ivy Chang | 3 |
| Frank Huang | 2 |

（4 列）
<!-- /output -->

### 例 3：在 Taipei 辦公的員工

```sql
SELECT e.name, d.dept_name, d.location
FROM employees e
JOIN departments d ON e.dept_id = d.dept_id
WHERE d.location = 'Taipei'
ORDER BY e.emp_id;
```

<!-- output -->
| name | dept_name | location |
|---|---|---|
| Alice Chen | Engineering | Taipei |
| Bob Lin | Engineering | Taipei |
| Carol Wu | Engineering | Taipei |
| David Lee | Engineering | Taipei |
| Frank Huang | Data | Taipei |
| Grace Liu | Data | Taipei |
| Henry Tsai | Data | Taipei |

（7 列）
<!-- /output -->

Legal 也在 Taipei，但沒有員工，INNER JOIN 不會產生它的列。

---

## 常見陷阱

### 陷阱 1：反連接時檢查了「本來就可能是 NULL」的欄位

❌ 用 `e.salary IS NULL` 判斷「沒有員工」：

```sql
SELECT d.dept_name
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.salary IS NULL;
```

<!-- output -->
| dept_name |
|---|
| Data |
| Legal |

（2 列）
<!-- /output -->

Data 也被選出來了：它有員工，但 Henry 的薪水本來就是 `NULL`，分不出是「沒配對到」還是「配對到但值是 `NULL`」。

✅ 檢查右表的主鍵（或 `ON` 裡用的欄位），它只有在沒配對到時才會是 `NULL`：

```sql
SELECT d.dept_name
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.emp_id IS NULL;
```

<!-- output -->
| dept_name |
|---|
| Legal |

（1 列）
<!-- /output -->

### 陷阱 2：LEFT JOIN 後把右表的條件寫在 WHERE

題目：「列出所有部門，以及各部門 2021 年後到職的員工。」

❌

```sql
SELECT d.dept_name, e.name, e.hire_date
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.hire_date >= '2021-01-01'
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | name | hire_date |
|---|---|---|
| Engineering | David Lee | 2021-05-20 |
| Data | Henry Tsai | 2024-02-01 |
| Sales | Jack Wang | 2021-03-15 |
| Sales | Kevin Yang | 2023-07-01 |
| Sales | Kevin Yang | 2023-07-01 |

（5 列）
<!-- /output -->

HR 和 Legal 不見了：`WHERE` 在 JOIN 之後執行，補 `NULL` 的列一碰到 `e.hire_date >= ...` 就是「未知」，被篩掉，LEFT JOIN 等於白寫。

✅ 對右表的條件放進 `ON`：

```sql
SELECT d.dept_name, e.name, e.hire_date
FROM departments d
LEFT JOIN employees e
  ON e.dept_id = d.dept_id
 AND e.hire_date >= '2021-01-01'
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | name | hire_date |
|---|---|---|
| Engineering | David Lee | 2021-05-20 |
| Data | Henry Tsai | 2024-02-01 |
| Sales | Jack Wang | 2021-03-15 |
| Sales | Kevin Yang | 2023-07-01 |
| Sales | Kevin Yang | 2023-07-01 |
| HR | NULL | NULL |
| Legal | NULL | NULL |

（7 列）
<!-- /output -->

規則：LEFT JOIN 時，**對左表**的條件放 `WHERE`，**對右表**的條件放 `ON`（除非你就是要用 `IS NULL` 找對不到的列）。

### 陷阱 3：用 UNION 模擬 FULL OUTER JOIN

❌ 網路上常見的「LEFT JOIN UNION RIGHT JOIN」：

```sql
SELECT e.name, d.dept_name
FROM employees e LEFT JOIN departments d ON e.dept_id = d.dept_id
UNION
SELECT e.name, d.dept_name
FROM departments d LEFT JOIN employees e ON e.dept_id = d.dept_id;
```

<!-- output -->
| name | dept_name |
|---|---|
| NULL | Legal |
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| Mike Kuo | NULL |

（13 列）
<!-- /output -->

只有 13 列，應該是 14 列。`UNION` 會去掉重複列，兩個 Kevin Yang（同名的兩筆資料）在 `(name, dept_name)` 上完全相同，被合併成一列了。

✅ 用 `UNION ALL` 接上「右表對不到的列」（就是前面的替代寫法），每一列只會出現一次、也不會誤刪：

```sql
SELECT e.name, d.dept_name
FROM employees e
LEFT JOIN departments d ON e.dept_id = d.dept_id
UNION ALL
SELECT NULL, d.dept_name
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.emp_id IS NULL;
```

<!-- output -->
| name | dept_name |
|---|---|
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| Mike Kuo | NULL |
| Kevin Yang | Sales |
| NULL | Legal |

（14 列）
<!-- /output -->

### 陷阱 4：JOIN 兩個一對多之後才聚合

❌ 同一個查詢接員工又接專案，再 `COUNT` / `SUM`（見上面「列數膨脹」的例子），數字全部被放大。

`COUNT(DISTINCT ...)` 能救計數，但救不了加總：`SUM(DISTINCT budget)` 會把**金額剛好相同**的兩個專案當成一個。

✅ 先各自聚合成「一個部門一列」，再 JOIN：

```sql
SELECT d.dept_name,
       COALESCE(e.headcount, 0)    AS headcount,
       COALESCE(p.total_budget, 0) AS total_budget
FROM departments d
LEFT JOIN (SELECT dept_id, COUNT(*) AS headcount
           FROM employees GROUP BY dept_id) e ON e.dept_id = d.dept_id
LEFT JOIN (SELECT dept_id, SUM(budget) AS total_budget
           FROM projects GROUP BY dept_id) p ON p.dept_id = d.dept_id
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount | total_budget |
|---|---|---|
| Engineering | 4 | 800000 |
| Data | 3 | 550000 |
| Sales | 4 | 150000 |
| HR | 1 | 0 |
| Legal | 0 | 0 |

（5 列）
<!-- /output -->

（`FROM` 裡的子查詢在第 5 章，`COALESCE` 在第 4 章。）

### 陷阱 5：欄位名稱有歧義

❌ 兩張表都有 `dept_id`，沒寫是哪一張的：

<!-- verify: error -->
```sql
SELECT name, dept_id, dept_name
FROM employees e
JOIN departments d ON e.dept_id = d.dept_id;
```

<!-- output -->
```text
Error: ambiguous column name: dept_id
```
<!-- /output -->

✅ JOIN 時每個欄位都加上表別名，就算沒有歧義也加，比較好讀：

```sql
SELECT e.name, e.dept_id, d.dept_name
FROM employees e
JOIN departments d ON e.dept_id = d.dept_id
WHERE e.dept_id = 4;
```

<!-- output -->
| name | dept_id | dept_name |
|---|---|---|
| Lily Hsu | 4 | HR |

（1 列）
<!-- /output -->

---

## 面試追問鏈

**Q1：INNER JOIN 和 LEFT JOIN 差在哪？**

答：INNER JOIN 只留兩邊都配對成功的列；LEFT JOIN 保留左表全部的列，右表配對不到的地方補 `NULL`。

- 追問：LEFT JOIN 的結果列數一定等於左表列數嗎？→ 不一定，是**大於等於**。左表一列可能配對到右表好幾列（一對多），就會變成好幾列。
- 追問：RIGHT JOIN 實務上常用嗎？→ 很少，把兩張表換位置就能改成 LEFT JOIN，整份 SQL 統一用 LEFT 比較好讀。
- 追問：MySQL 沒有 FULL OUTER JOIN 怎麼辦？→ LEFT JOIN 的結果 `UNION ALL` 右表對不到的列（`LEFT JOIN ... WHERE 左表.主鍵 IS NULL`）。不要用 `UNION`，會把合法的重複列刪掉。

**Q2：「找出沒有員工的部門」有幾種寫法？**

答：三種常見寫法：`LEFT JOIN ... WHERE e.emp_id IS NULL`、`NOT EXISTS`、`NOT IN`。

- 追問：哪一種有陷阱？→ `NOT IN`：子查詢結果只要有一個 `NULL`（例如 Mike 的 `dept_id`），整個條件就不可能成立，回傳 0 列（第 4 章）。
- 追問：LEFT JOIN 版本的 `IS NULL` 要檢查哪個欄位？→ 右表的主鍵或 JOIN 欄位。檢查可以是 `NULL` 的一般欄位會誤判。
- 追問：效能哪個好？→ 取決於資料庫和資料，要看執行計畫（`EXPLAIN`）。`NOT EXISTS` 的語意最直接，也不怕 `NULL`，是最穩的預設選擇。

**Q3：JOIN 的條件放在 `ON` 和放在 `WHERE` 一樣嗎？**

答：INNER JOIN 一樣；OUTER JOIN 不一樣。

- 追問：為什麼 OUTER JOIN 不一樣？→ `WHERE` 在 JOIN 之後執行，會把補 `NULL` 的列篩掉，LEFT JOIN 就退化成 INNER JOIN。
- 追問：那左表的條件呢？→ LEFT JOIN 時，左表的條件要放 `WHERE`。放在 `ON` 不會減少左表的列，只會讓不符合的列配對不到東西。

**Q4：JOIN 之後 `SUM` 變大了，可能是什麼原因？**

答：一對多（或多對多）的 JOIN 讓同一列被複製多次，之後的聚合就重複計算了。

- 追問：怎麼檢查？→ JOIN 前後各 `COUNT(*)` 一次，或確認 JOIN 欄位在右表是不是唯一。
- 追問：怎麼修？→ 先把各個「多」那邊聚合到同一個粒度（例如一個部門一列）再 JOIN；計數可以用 `COUNT(DISTINCT)` 應急。
- 追問：`SUM(DISTINCT)` 可以嗎？→ 不行，兩筆金額剛好相同的資料會被當成一筆。

---

## 20 秒口答

先看面試官的問題，自己講一次、控制在 20 秒內，再對照下面的回答。

面試官：INNER、LEFT、RIGHT、FULL JOIN 差在哪？

INNER JOIN 只留兩邊都配對成功的列，LEFT JOIN 留左表全部，RIGHT 留右表全部，FULL 兩邊都留。差別只在配對不到的列要不要留，留下的那邊欄位補 NULL。例如員工接部門，沒有部門的員工只會出現在 LEFT 和 FULL 的結果裡。

面試官：ON 的條件寫錯或沒寫會怎樣？

ON 是 JOIN 的配對條件，決定左表哪一列和右表哪一列算配對成功。條件寫錯不會報錯，只會悄悄算出錯的結果，沒有條件就變成每列配每列的笛卡兒積。例如員工十三人、部門五個，沒有條件就會得到六十五列。

面試官：怎麼找出沒有對應資料的列？

找沒有對應資料的經典寫法，是 LEFT JOIN 之後篩右表主鍵是 NULL 的列，這叫反連接。關鍵是檢查右表一定有值的欄位，不能檢查本來就可能是 NULL 的欄位。例如找沒有員工的部門，要檢查員工編號是不是 NULL。

面試官：LEFT JOIN 的條件放 ON 和放 WHERE 有什麼差別？

條件寫在 ON 和 WHERE，對 INNER JOIN 沒差，但對 LEFT JOIN 差很多。因為 WHERE 在 JOIN 之後才執行，會把補 NULL 的列篩掉，LEFT JOIN 就變成 INNER JOIN。所以要保留左表全部，右表的條件要放 ON。

面試官：什麼是 self join？用在哪裡？

Self join 是同一張表取兩個別名，當成兩張表來 JOIN，最常用在階層關係。員工表裡有主管編號，就能用它去對同一張表的員工編號，找到主管的名字。我會用 LEFT JOIN，這樣最上層沒有主管的人也不會消失。

面試官：三張表 JOIN 要注意什麼？

三張表的 JOIN 是一個接一個，拿目前結果和下一張表配對。要注意每一段選 INNER 還是 LEFT，任何一段用 INNER 都可能丟掉前面保留的列。例如專案接部門再接負責人，負責人那段要用 LEFT，沒有負責人的專案才不會消失。

面試官：為什麼 JOIN 之後筆數會變多？

JOIN 會膨脹，是因為一對多的時候，一那邊的每一列會被複製成多那邊的筆數。同時接兩個一對多的表，筆數還會相乘，之後的 SUM 或 COUNT 就重複計算了。解法是先各自聚合到同一個粒度，例如一個部門一列，再來 JOIN。

---

## 練習題

**1.** 列出每位員工的姓名和部門名稱，沒有部門的員工也要列出來。

<details>
<summary>答案</summary>

```sql
SELECT e.name, d.dept_name
FROM employees e
LEFT JOIN departments d ON e.dept_id = d.dept_id
ORDER BY e.emp_id;
```

<!-- output -->
| name | dept_name |
|---|---|
| Alice Chen | Engineering |
| Bob Lin | Engineering |
| Carol Wu | Engineering |
| David Lee | Engineering |
| Frank Huang | Data |
| Grace Liu | Data |
| Henry Tsai | Data |
| Ivy Chang | Sales |
| Jack Wang | Sales |
| Kevin Yang | Sales |
| Lily Hsu | HR |
| Mike Kuo | NULL |
| Kevin Yang | Sales |

（13 列）
<!-- /output -->

</details>

**2.** 列出每個部門的名稱和人數，沒有員工的部門顯示 0。先用 `COUNT(*)` 寫寫看，比較一下結果。

<details>
<summary>答案</summary>

```sql
SELECT d.dept_name,
       COUNT(*)        AS count_star,
       COUNT(e.emp_id) AS headcount
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | count_star | headcount |
|---|---|---|
| Engineering | 4 | 4 |
| Data | 3 | 3 |
| Sales | 4 | 4 |
| HR | 1 | 1 |
| Legal | 1 | 0 |

（5 列）
<!-- /output -->

Legal 的 `count_star` 是 1：LEFT JOIN 幫它補了一列（員工欄位全是 `NULL`），`COUNT(*)` 也算進去了。正確答案是 `headcount`。

</details>

**3.** 列出每個專案的名稱、部門名稱和負責人姓名；沒有負責人的專案顯示 `(unassigned)`。

<details>
<summary>答案</summary>

```sql
SELECT p.project_name,
       d.dept_name,
       COALESCE(e.name, '(unassigned)') AS lead_name
FROM projects p
JOIN departments d ON p.dept_id = d.dept_id
LEFT JOIN employees e ON p.lead_id = e.emp_id
ORDER BY p.project_id;
```

<!-- output -->
| project_name | dept_name | lead_name |
|---|---|---|
| Search Revamp | Engineering | Bob Lin |
| Mobile App | Engineering | Carol Wu |
| Churn Model | Data | Grace Liu |
| RAG Chatbot | Data | (unassigned) |
| Q4 Campaign | Sales | Ivy Chang |

（5 列）
<!-- /output -->

</details>

**4.** 找出沒有負責任何專案的員工。

<details>
<summary>答案</summary>

```sql
SELECT e.emp_id, e.name
FROM employees e
LEFT JOIN projects p ON p.lead_id = e.emp_id
WHERE p.project_id IS NULL
ORDER BY e.emp_id;
```

<!-- output -->
| emp_id | name |
|---|---|
| 1 | Alice Chen |
| 4 | David Lee |
| 5 | Frank Huang |
| 7 | Henry Tsai |
| 9 | Jack Wang |
| 10 | Kevin Yang |
| 11 | Lily Hsu |
| 12 | Mike Kuo |
| 13 | Kevin Yang |

（9 列）
<!-- /output -->

</details>

**5.** 列出主管和員工在**不同部門**的組合（員工姓名、員工部門 id、主管姓名、主管部門 id）。想一想：Mike 為什麼沒出現？

<details>
<summary>答案</summary>

```sql
SELECT e.name    AS employee,
       e.dept_id AS emp_dept,
       m.name    AS manager,
       m.dept_id AS mgr_dept
FROM employees e
JOIN employees m ON e.manager_id = m.emp_id
WHERE e.dept_id <> m.dept_id
ORDER BY e.emp_id;
```

<!-- output -->
| employee | emp_dept | manager | mgr_dept |
|---|---|---|---|
| Frank Huang | 2 | Alice Chen | 1 |
| Ivy Chang | 3 | Alice Chen | 1 |
| Lily Hsu | 4 | Alice Chen | 1 |

（3 列）
<!-- /output -->

Mike 的主管是 Bob（Engineering），但 Mike 的 `dept_id` 是 `NULL`，`NULL <> 1` 的結果是「未知」，不會被選出來。如果「沒有部門」也算「不同部門」，要用 `e.dept_id IS NOT m.dept_id`（SQLite）或 `IS DISTINCT FROM`（標準 SQL），見第 4 章。

</details>

---

[← 上一章：聚合與分組](02-aggregation-grouping.md) · [回目錄](../README.md) · [下一章：NULL →](04-null.md)
