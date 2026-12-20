# 第 3 章 JOIN【必考】

> **一句話重點**：`JOIN` 用 `ON` 的條件把兩張表的列配對起來；四種 JOIN 的差別只在於「**配對不到的列要不要留下來**」，留下來的那一邊用 `NULL` 補欄位。本章兩個對不到的情況：**Mike 沒有部門**（`dept_id` 是 `NULL`）、**Legal 部門沒有員工**。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 3.1 | [四種 JOIN 的差別](#31-四種-join-的差別必考) | 【必考】 | INNER 只留配對成功的，LEFT / RIGHT 留一邊全部，FULL 兩邊都留；對不到的那邊補 `NULL` |
| 3.2 | [ON 的角色](#32-on-的角色必考) | 【必考】 | `ON` 決定哪兩列算配對；條件寫錯不會報錯，沒有條件就是每列配每列 |
| 3.3 | [反連接：找出沒有對應的資料](#33-反連接找出沒有對應的資料必考) | 【必考】 | `LEFT JOIN` 後篩右表主鍵 `IS NULL`；不能檢查本來就可能是 `NULL` 的欄位 |
| 3.4 | [條件放 ON 還是 WHERE](#34-條件放-on-還是-where必考) | 【必考】 | LEFT JOIN 時，右表的條件放 `ON`、左表的條件放 `WHERE` |
| 3.5 | [Self join：員工與主管](#35-self-join員工與主管必考) | 【必考】 | 同一張表取兩個別名；用 LEFT JOIN 才留得住沒有主管的人 |
| 3.6 | [三張表的 JOIN](#36-三張表的-join常考) | 【常考】 | 一個接一個配對，每一段各自選 INNER 或 LEFT |
| 3.7 | [JOIN 造成列數膨脹](#37-join-造成列數膨脹常考) | 【常考】 | 一對多會複製列，兩個一對多會相乘；先各自聚合再 JOIN |

---

## 3.1 四種 JOIN 的差別【必考】

### 題目

列出每位員工的姓名和所屬部門名稱，分別用 `INNER`、`LEFT`、`RIGHT`、`FULL OUTER JOIN` 寫，比較結果差在哪。

### 解法

**四種 JOIN 的列數**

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
FROM employees e FULL OUTER JOIN departments d ON e.dept_id = d.dept_id;
```

<!-- output -->
| join_type | row_count |
|---|---|
| INNER JOIN | 12 |
| LEFT JOIN | 13 |
| RIGHT JOIN | 13 |
| FULL OUTER JOIN | 14 |

（4 列）
<!-- /output -->

**INNER JOIN**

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

**LEFT JOIN**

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

**RIGHT JOIN**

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

**FULL OUTER JOIN**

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

<details>
<summary>說明</summary>

```text
SELECT ...
FROM 左表 AS a
[INNER | LEFT | RIGHT | FULL OUTER] JOIN 右表 AS b
  ON a.欄位 = b.欄位;
```

| JOIN | 留下哪些列 | 對不到時 | 這份資料的列數 |
|---|---|---|---|
| `INNER JOIN`（可簡寫 `JOIN`） | 兩邊都配對成功的 | 兩邊都丟掉 | 12：13 個員工扣掉 Mike；Legal 沒人，也不會出現 |
| `LEFT JOIN` | 左表全部 | 右表欄位補 `NULL` | 13：員工全留，Mike 的部門名稱是 `NULL` |
| `RIGHT JOIN` | 右表全部 | 左表欄位補 `NULL` | 13：12 個有部門的員工 + Legal（員工欄位是 `NULL`） |
| `FULL OUTER JOIN` | 兩邊全部 | 哪邊對不到就補哪邊 | 14：12 + Mike + Legal |

- `RIGHT JOIN` 等於把兩張表換位置的 `LEFT JOIN`：`FROM departments d LEFT JOIN employees e ON e.dept_id = d.dept_id` 的結果和上面的 RIGHT JOIN 一樣。實務上大家統一寫 LEFT JOIN，比較好讀。
- **版本需求**：SQLite 從 3.39.0（2022-06）才支援 `RIGHT JOIN` 和 `FULL OUTER JOIN`，更舊的版本會報語法錯誤。MySQL 的 JOIN 語法沒有 `FULL OUTER JOIN`，見 [dialects.md](../dialects.md#10-join-支援)。

不支援 `FULL OUTER JOIN` 時的替代寫法：**LEFT JOIN 的全部結果** + **右表對不到的列**，用 `UNION ALL` 接起來，一樣是 14 列：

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

</details>

<details>
<summary>常見錯誤</summary>

**用 `UNION` 模擬 FULL OUTER JOIN**

網路上常見的「LEFT JOIN `UNION` RIGHT JOIN」：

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

只有 13 列，應該是 14 列。`UNION` 會去掉重複列，兩個 Kevin Yang（同名的兩筆資料）在 `(name, dept_name)` 上完全相同，被合併成一列了。要用「說明」裡的 `UNION ALL` 寫法，每一列只出現一次，也不會誤刪。

</details>

<details>
<summary>口答與追問</summary>

**面試官：INNER、LEFT、RIGHT、FULL JOIN 差在哪？**

INNER JOIN 只留兩邊都配對成功的列，LEFT JOIN 留左表全部，RIGHT 留右表全部，FULL 兩邊都留。差別只在配對不到的列要不要留，留下的那邊欄位補 NULL。例如員工接部門，沒有部門的員工只會出現在 LEFT 和 FULL 的結果裡。

- 追問：LEFT JOIN 的結果列數一定等於左表列數嗎？→ 不一定，是**大於等於**。左表一列可能配對到右表好幾列（一對多），就會變成好幾列（3.7）。

</details>

---

## 3.2 ON 的角色【必考】

### 題目

員工表（13 列）和部門表（5 列）不加任何配對條件接在一起，會得到幾列？

### 解法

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

<details>
<summary>說明</summary>

`ON` 決定「哪兩列算配對成功」。拿掉配對條件就是 `CROSS JOIN`（笛卡兒積）：每個員工都和每個部門配一次，13 × 5 = 65 列。

`ON` 不一定是「主鍵 = 外鍵」，任何條件都可以，例如 `e.salary > m.salary`、`a.date BETWEEN b.start AND b.end`。但條件寫錯，結果就會悄悄變錯，不會報錯。

</details>

<details>
<summary>常見錯誤</summary>

**欄位名稱有歧義**

兩張表都有 `dept_id`，沒寫是哪一張的：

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

JOIN 時每個欄位都加上表別名（`e.name`、`e.dept_id`、`d.dept_name`），就算沒有歧義也加，比較好讀。

</details>

<details>
<summary>口答與追問</summary>

**面試官：ON 的條件寫錯或沒寫會怎樣？**

ON 是 JOIN 的配對條件，決定左表哪一列和右表哪一列算配對成功。條件寫錯不會報錯，只會悄悄算出錯的結果，沒有條件就變成每列配每列的笛卡兒積。例如員工十三人、部門五個，沒有條件就會得到六十五列。

</details>

---

## 3.3 反連接：找出沒有對應的資料【必考】

### 題目

找出沒有任何員工的部門。

### 解法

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

<details>
<summary>說明</summary>

用 LEFT JOIN 把部門全留下來，配對不到員工的部門，員工那一邊的欄位全是 `NULL`；再挑出這些列，就是「沒有對應」的資料，這叫反連接（anti-join）。

`IS NULL` 要檢查**右表一定不會是 `NULL` 的欄位**（主鍵或 `ON` 裡用的欄位），它只有在沒配對到時才會是 `NULL`。

同一題還有兩種寫法：`NOT EXISTS`（[第 5 章](05-subquery-cte.md)）語意最直接、也不怕 `NULL`；`NOT IN` 只要子查詢結果有一個 `NULL`（例如 Mike 的 `dept_id`）就回傳 0 列（[第 4 章](04-null.md)）。

</details>

<details>
<summary>常見錯誤</summary>

**檢查了本來就可能是 `NULL` 的欄位**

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

</details>

<details>
<summary>口答與追問</summary>

**面試官：怎麼找出沒有對應資料的列？**

找沒有對應資料的經典寫法，是 LEFT JOIN 之後篩右表主鍵是 NULL 的列，這叫反連接。關鍵是檢查右表一定有值的欄位，不能檢查本來就可能是 NULL 的欄位。例如找沒有員工的部門，要檢查員工編號是不是 NULL。

- 追問：`LEFT JOIN ... IS NULL`、`NOT EXISTS`、`NOT IN` 哪個效能好？→ 取決於資料庫和資料，要看執行計畫（`EXPLAIN`）。`NOT EXISTS` 的語意最直接，也不怕 `NULL`，是最穩的預設選擇。

</details>

---

## 3.4 條件放 ON 還是 WHERE【必考】

### 題目

列出**所有**部門，以及各部門薪水 10 萬以上的員工；沒有這種員工的部門也要列出。

### 解法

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

<details>
<summary>說明</summary>

條件寫在 `ON` 只影響「怎麼配對」，部門一個都不會少。條件寫在 `WHERE` 是 JOIN 完才篩，LEFT JOIN 補出來的 `NULL` 列一碰到 `e.salary >= 100000` 就是 UNKNOWN，被篩掉，效果等於 INNER JOIN（見常見錯誤）。

| | INNER JOIN | LEFT JOIN（右表的條件） |
|---|---|---|
| 寫在 `ON` | 結果相同 | 只影響配對，左表全部保留 |
| 寫在 `WHERE` | 結果相同 | JOIN 完再篩，補 `NULL` 的列被丟掉 → 變成 INNER JOIN |

規則：LEFT JOIN 時，**對左表**的條件放 `WHERE`，**對右表**的條件放 `ON`（除非就是要用 `IS NULL` 找對不到的列，3.3）。

</details>

<details>
<summary>常見錯誤</summary>

**LEFT JOIN 後把右表的條件寫在 `WHERE`**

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

Sales、HR、Legal 不見了，LEFT JOIN 等於白寫。

</details>

<details>
<summary>口答與追問</summary>

**面試官：LEFT JOIN 的條件放 ON 和放 WHERE 有什麼差別？**

條件寫在 ON 和 WHERE，對 INNER JOIN 沒差，但對 LEFT JOIN 差很多。因為 WHERE 在 JOIN 之後才執行，會把補 NULL 的列篩掉，LEFT JOIN 就變成 INNER JOIN。所以要保留左表全部，右表的條件要放 ON。

- 追問：那左表的條件呢？例如只列 Taipei 的部門。→ 放 `WHERE d.location = 'Taipei'`。放在 `ON` 不會減少左表的列，只會讓不符合的部門配對不到員工，部門還是全部列出來。

</details>

---

## 3.5 Self join：員工與主管【必考】

### 題目

列出每位員工的姓名和主管的姓名；沒有主管的人也要列出。

### 解法

```sql
SELECT e.name AS employee,
       m.name AS manager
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

<details>
<summary>說明</summary>

同一張表用兩個別名，當成兩張表來 JOIN：`e` 是員工、`m` 是主管，配對條件是「員工的 `manager_id` = 主管的 `emp_id`」。

用 LEFT JOIN 是為了保留**沒有主管**的 Alice；改成 INNER JOIN，Alice 就會消失。

</details>

<details>
<summary>口答與追問</summary>

**面試官：什麼是 self join？用在哪裡？**

Self join 是同一張表取兩個別名，當成兩張表來 JOIN，最常用在階層關係。員工表裡有主管編號，就能用它去對同一張表的員工編號，找到主管的名字。我會用 LEFT JOIN，這樣最上層沒有主管的人也不會消失。

</details>

---

## 3.6 三張表的 JOIN【常考】

### 題目

列出每個專案的名稱、所屬部門名稱、負責人姓名；沒有負責人的專案也要列出。

### 解法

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

<details>
<summary>說明</summary>

一個 JOIN 接一個，每次都把「目前的結果」和下一張表配對，每一段各自選 INNER 或 LEFT。部門那一段用 `JOIN`，因為每個專案都有部門；負責人那一段用 `LEFT JOIN`，因為 RAG Chatbot 還沒有負責人（`lead_id` 是 `NULL`），用 INNER JOIN 它就會被丟掉。

</details>

<details>
<summary>口答與追問</summary>

**面試官：三張表 JOIN 要注意什麼？**

三張表的 JOIN 是一個接一個，拿目前結果和下一張表配對。要注意每一段選 INNER 還是 LEFT，任何一段用 INNER 都可能丟掉前面保留的列。例如專案接部門再接負責人，負責人那段要用 LEFT，沒有負責人的專案才不會消失。

</details>

---

## 3.7 JOIN 造成列數膨脹【常考】

### 題目

列出每個部門的名稱、人數、專案總預算；沒有員工或沒有專案的部門顯示 0。

### 解法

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

<details>
<summary>說明</summary>

一對多 JOIN 時，「一」那邊的每一列會**重複**出現「多」那邊的次數。從同一張表同時接兩個一對多的關係，次數會**相乘**，之後的 `COUNT`、`SUM` 就重複計算了（見常見錯誤）。所以先把員工、專案各自聚合成「一個部門一列」，再 JOIN 回部門表。

`COUNT(DISTINCT ...)` 能救計數，但救不了加總：`SUM(DISTINCT budget)` 會把**金額剛好相同**的兩個專案當成一個。

`FROM` 裡的子查詢在[第 5 章](05-subquery-cte.md)，`COALESCE` 在[第 4 章](04-null.md)。

</details>

<details>
<summary>常見錯誤</summary>

**JOIN 兩個一對多之後才聚合**

```sql
SELECT d.dept_name,
       COUNT(e.emp_id) AS headcount,
       SUM(p.budget)   AS total_budget
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
LEFT JOIN projects  p ON p.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount | total_budget |
|---|---|---|
| Engineering | 8 | 3200000 |
| Data | 6 | 1650000 |
| Sales | 4 | 600000 |
| HR | 1 | NULL |
| Legal | 0 | NULL |

（5 列）
<!-- /output -->

Engineering 實際上是 4 個人、2 個專案、總預算 800000，但 JOIN 之後每個人都配上 2 個專案，變成 4 × 2 = 8 列，人數變成 8，預算被重複加了 4 次。

</details>

<details>
<summary>口答與追問</summary>

**面試官：為什麼 JOIN 之後筆數會變多？**

JOIN 會膨脹，是因為一對多的時候，一那邊的每一列會被複製成多那邊的筆數。同時接兩個一對多的表，筆數還會相乘，之後的 SUM 或 COUNT 就重複計算了。解法是先各自聚合到同一個粒度，例如一個部門一列，再來 JOIN。

- 追問：怎麼發現有膨脹？→ JOIN 前後各 `COUNT(*)` 一次，或確認 JOIN 欄位在右表是不是唯一。

</details>

---

## 練習題

**1.** 列出在 Taipei 辦公的員工姓名、部門名稱和地點。

<details>
<summary>答案</summary>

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

</details>

**2.** 找出沒有負責任何專案的員工。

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

**3.** 列出每個專案的名稱、部門名稱、負責人姓名，以及負責人的主管姓名；沒有負責人的專案也要列出。

<details>
<summary>答案</summary>

```sql
SELECT p.project_name,
       d.dept_name,
       l.name AS lead_name,
       m.name AS lead_manager
FROM projects p
JOIN departments d    ON d.dept_id = p.dept_id
LEFT JOIN employees l ON l.emp_id = p.lead_id
LEFT JOIN employees m ON m.emp_id = l.manager_id
ORDER BY p.project_id;
```

<!-- output -->
| project_name | dept_name | lead_name | lead_manager |
|---|---|---|---|
| Search Revamp | Engineering | Bob Lin | Alice Chen |
| Mobile App | Engineering | Carol Wu | Bob Lin |
| Churn Model | Data | Grace Liu | Frank Huang |
| RAG Chatbot | Data | NULL | NULL |
| Q4 Campaign | Sales | Ivy Chang | Alice Chen |

（5 列）
<!-- /output -->

`employees` 用了兩次，一次當負責人 `l`、一次當主管 `m`。兩段都要用 `LEFT JOIN`：RAG Chatbot 沒有負責人，`l.manager_id` 也是 `NULL`，第二段用 `JOIN` 一樣會讓它消失。專案有 5 個，每個專案最多一個負責人、一個主管，結果應該剛好 5 列，多了就是 JOIN 條件有問題。

</details>

**4.** 列出每位主管的姓名、直屬部屬人數、部屬的平均薪水（不含主管自己），依人數由多到少排序。

<details>
<summary>答案</summary>

```sql
SELECT m.name                  AS manager,
       COUNT(e.emp_id)         AS reports,
       ROUND(AVG(e.salary), 2) AS team_avg_salary
FROM employees m
JOIN employees e ON e.manager_id = m.emp_id
GROUP BY m.emp_id, m.name
ORDER BY reports DESC, m.name;
```

<!-- output -->
| manager | reports | team_avg_salary |
|---|---|---|
| Alice Chen | 4 | 98750.0 |
| Bob Lin | 3 | 91666.67 |
| Ivy Chang | 3 | 76666.67 |
| Frank Huang | 2 | 125000.0 |

（4 列）
<!-- /output -->

`m` 是主管、`e` 是部屬，配對條件是 `e.manager_id = m.emp_id`。分組用 `m.emp_id`，不是只用名字，避免同名的人被併在一起。Frank 團隊的平均只算了 Grace：Henry 的薪水是 `NULL`，`AVG` 會跳過。要列出沒有部屬的人（顯示 0）就改成 `LEFT JOIN`，人數用 `COUNT(e.emp_id)`；要算間接部屬，得用 `WITH RECURSIVE` 往下展開組織樹。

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

Mike 的主管是 Bob（Engineering），但 Mike 的 `dept_id` 是 `NULL`，`NULL <> 1` 的結果是「未知」，不會被選出來。如果「沒有部門」也算「不同部門」，要用 `e.dept_id IS NOT m.dept_id`（SQLite）或 `IS DISTINCT FROM`（標準 SQL），見[第 4 章](04-null.md)。

</details>

---

[← 上一章：聚合與分組](02-aggregation-grouping.md) · [回目錄](../README.md) · [下一章：NULL →](04-null.md)
