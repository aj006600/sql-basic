# 模擬面試題庫（30 題）

> 用法：先看題目、自己寫出答案（或對著空氣講出來），再展開「參考解答」對照。每題都包含**參考解答**（SQL 都對練習資料庫實際跑過）、**評分重點**（面試官在看什麼）、**追問**、**20 秒口答**。

| 章節 | 題號 |
|---|---|
| [查詢基礎](#查詢基礎) | Q1–Q2 |
| [聚合與分組](#聚合與分組) | Q3–Q5 |
| [JOIN](#join) | Q6–Q9 |
| [NULL](#null) | Q10–Q12 |
| [子查詢與 CTE](#子查詢與-cte) | Q13–Q15 |
| [CASE WHEN 與集合運算](#case-when-與集合運算) | Q16–Q17 |
| [視窗函式](#視窗函式) | Q18–Q20 |
| [經典題型](#經典題型) | Q21–Q24 |
| [觀念口答](#觀念口答) | Q25–Q28 |
| [AI 應用延伸](#ai-應用延伸) | Q29–Q30 |

---

## 查詢基礎

### Q1. 條件組合與多欄排序

**題目**：列出 2020 年（含）以後到職、薪水在 9 萬到 12 萬之間（含）的員工姓名、薪水、到職日，薪水高到低，同薪水依姓名排序。

<details>
<summary>參考解答</summary>

```sql
SELECT name, salary, hire_date
FROM employees
WHERE hire_date >= '2020-01-01'
  AND salary BETWEEN 90000 AND 120000
ORDER BY salary DESC, name;
```

<!-- output -->
| name | salary | hire_date |
|---|---|---|
| Carol Wu | 120000 | 2020-01-10 |
| David Lee | 95000 | 2021-05-20 |
| Jack Wang | 90000 | 2021-03-15 |

（3 列）
<!-- /output -->

**評分重點**

- 知道 `BETWEEN` 兩端都包含（120000 的 Carol、90000 的 Jack 都要出現）。
- 日期用 `>=` 比較，沒有用 `BETWEEN '2020-01-01' AND '2020-12-31'` 之類漏掉邊界的寫法。
- 多欄排序寫法正確：`DESC` 只作用在 `salary`。

**追問**

- 如果 `hire_date` 是「日期 + 時間」，要找 2020 年內到職的人怎麼寫？→ 半開區間：`hire_date >= '2020-01-01' AND hire_date < '2021-01-01'`。
- `salary BETWEEN 120000 AND 90000` 會怎樣？→ 不報錯但 0 列，小的要寫前面。

**20 秒口答**

我會在 WHERE 放兩個條件，到職日大於等於 2020 年一月一日，薪水用 BETWEEN 九萬到十二萬，因為 BETWEEN 兩端都包含。排序先依薪水由高到低，同薪水再依姓名。如果到職日有時間部分，我會改用小於隔年一月一日的半開區間。

</details>

### Q2. LIKE 與大小寫

**題目**：名字裡有字母 a（大小寫都算）的員工有幾位？如果資料庫是 PostgreSQL，寫法要改嗎？

<details>
<summary>參考解答</summary>

```sql
SELECT COUNT(*) AS name_has_a
FROM employees
WHERE name LIKE '%a%';
```

<!-- output -->
| name_has_a |
|---|
| 10 |

（1 列）
<!-- /output -->

SQLite 的 `LIKE` 對英文字母不分大小寫，所以 `Alice` 的大寫 A 也算。可以跨資料庫的寫法是先統一大小寫：

```sql
SELECT COUNT(*) AS name_has_a
FROM employees
WHERE LOWER(name) LIKE '%a%';
```

<!-- output -->
| name_has_a |
|---|
| 10 |

（1 列）
<!-- /output -->

**評分重點**

- `%` 和 `_` 的意思正確。
- 主動提到 `LIKE` 是否分大小寫**各資料庫不同**：PostgreSQL 分（可用 `ILIKE`），MySQL / SQL Server 看 collation。

**追問**

- `LIKE '%a%'` 有什麼效能問題？→ 開頭是 `%` 用不到一般索引，只能全表掃描；`LOWER(name)` 也一樣讓索引失效。
- 要找名字裡真的有底線 `_` 的資料怎麼辦？→ `_` 是萬用字元，要用 `ESCAPE`，例如 `LIKE '%\_%' ESCAPE '\'`。

**20 秒口答**

我會用 LIKE 搭配前後各一個百分比，找名字裡有 a 的人再計數。要注意 LIKE 分不分大小寫各家不同，SQLite 不分，PostgreSQL 會分。所以要跨資料庫，我會先把名字轉小寫再比對，或在 PostgreSQL 用 ILIKE。

</details>

---

## 聚合與分組

### Q3. GROUP BY + HAVING

**題目**：列出每個部門的人數、最高薪、最低薪，只顯示人數至少 3 人的部門。

<details>
<summary>參考解答</summary>

```sql
SELECT dept_id,
       COUNT(*)    AS headcount,
       MAX(salary) AS highest,
       MIN(salary) AS lowest
FROM employees
GROUP BY dept_id
HAVING COUNT(*) >= 3
ORDER BY dept_id;
```

<!-- output -->
| dept_id | headcount | highest | lowest |
|---|---|---|---|
| 1 | 4 | 150000 | 95000 |
| 2 | 3 | 125000 | 110000 |
| 3 | 4 | 90000 | 70000 |

（3 列）
<!-- /output -->

**評分重點**

- 人數條件放 `HAVING`，不是 `WHERE`。
- `SELECT` 裡只有分組欄位和聚合函式。
- 知道 Data 的最低薪是 110000：`MIN` 跳過 Henry 的 `NULL`。

**追問**

- `HAVING headcount >= 3` 可以嗎？→ SQLite、MySQL 可以；PostgreSQL、SQL Server 不行，寫完整的 `COUNT(*)` 最保險。
- 要顯示部門名稱呢？→ JOIN `departments`，`GROUP BY` 加上 `dept_name`。

**20 秒口答**

我會依部門 GROUP BY，用 COUNT 星號算人數，MAX 和 MIN 算最高和最低薪。人數至少三人是對分組結果的條件，所以放在 HAVING，不能放 WHERE。另外 MIN 和 MAX 會跳過 NULL，所以薪水還沒設定的人不影響結果。

</details>

### Q4. WHERE 和 HAVING 一起用

**題目**：只看 2020 年（含）以後到職的員工，找出平均薪水超過 9 萬的部門，列出部門 id、計入的人數、平均薪水。

<details>
<summary>參考解答</summary>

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

**評分重點**

- 能說清楚：「2020 年以後到職」是對**列**的條件 → `WHERE`；「平均超過 9 萬」是對**組**的條件 → `HAVING`。
- 注意 Data 計入 2 人（Grace、Henry），但平均只用 Grace 的薪水，因為 Henry 是 `NULL`。

**追問**

- 把到職日條件移到 `HAVING` 可以嗎？→ `HAVING` 裡不能直接用沒分組的 `hire_date`（標準 SQL 會報錯）；而且語意也不同：`WHERE` 決定誰參加計算。
- `counted` 想要只算有薪水的人？→ 改成 `COUNT(salary)`。

**20 秒口答**

WHERE 在分組前篩列，決定哪些人參加計算，所以 2020 年以後到職放在 WHERE。HAVING 在分組後篩組，平均薪水超過九萬是組的條件，所以放 HAVING。要注意 AVG 會跳過 NULL，人數用 COUNT 星號和用 COUNT 薪水，結果會不一樣。

</details>

### Q5. 看 SQL 找問題：非聚合欄位

**題目**：下面這段 SQL 想找「每個部門薪水最高的人」。它在 SQLite 能執行，在 PostgreSQL 會報錯。為什麼？結果可靠嗎？怎麼改？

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
<summary>參考解答</summary>

`name` 既不在 `GROUP BY`、也不在聚合函式裡。一組有很多人，標準 SQL 不知道要顯示誰，所以 PostgreSQL、SQL Server、MySQL（預設 `ONLY_FULL_GROUP_BY`）都會報錯。SQLite 允許這種「裸欄位」，搭配 `MAX` 時會取最大值那一列，但同分時只給其中一個：Sales 的 Ivy 和 Jack 都是 90000，上面的結果只會有一個人。

改寫：先算每組的最大值，再 JOIN 回來：

```sql
SELECT e.dept_id, e.name, e.salary
FROM employees e
JOIN (SELECT dept_id, MAX(salary) AS max_salary
      FROM employees
      GROUP BY dept_id) m
  ON m.dept_id = e.dept_id AND m.max_salary = e.salary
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

**評分重點**

- 說得出標準 SQL 的規則：`SELECT` 只能有分組欄位和聚合函式。
- 知道 SQLite 能跑不代表正確，並指出**同分**的問題。
- 能給出可以跨資料庫的寫法（子查詢 JOIN 或 `RANK()`）。

**追問**

- 用視窗函式怎麼寫？→ CTE 裡算 `RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC)`，外層取 `= 1`。
- 為什麼 Mike 也出現了？→ 他的 `dept_id` 是 `NULL`，`GROUP BY` 讓所有 `NULL` 自成一組；JOIN 時 `NULL = NULL` 不成立，所以改寫後的版本裡他不會出現。

**20 秒口答**

問題是姓名不在 GROUP BY 也不在聚合函式裡，一組有很多人，不知道該顯示誰，所以 PostgreSQL 會報錯。SQLite 能跑，但同分時只會給一個人。我會先用子查詢算出每個部門的最高薪，再 JOIN 回員工表比對，或用 RANK 取第一名。

</details>

---

## JOIN

### Q6. 多表 JOIN

**題目**：列出每個專案的名稱、部門名稱、負責人姓名，以及負責人的主管姓名。沒有負責人的專案也要列出。

<details>
<summary>參考解答</summary>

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

**評分重點**

- `employees` 用了兩次（負責人、主管），別名清楚。
- 負責人和主管兩段都用 `LEFT JOIN`：RAG Chatbot 沒有負責人，任何一段用 INNER JOIN 都會讓它消失。
- `ON` 的配對欄位正確（`l.manager_id = m.emp_id`，不是反過來）。

**追問**

- 第二段 `LEFT JOIN` 改成 `JOIN` 會怎樣？→ RAG Chatbot 的 `l.manager_id` 是 `NULL`，配對不到，整列被丟掉。
- 怎麼確認結果列數是對的？→ 專案有 5 個、每個專案最多一個負責人和一個主管，所以應該剛好 5 列，多了就是 JOIN 條件有問題。

**20 秒口答**

我從專案表出發，先 JOIN 部門表，再把員工表當成負責人 JOIN 一次、當成主管再 JOIN 一次。負責人和主管這兩段都用 LEFT JOIN，因為有專案還沒有負責人，用 INNER JOIN 它就會消失。最後檢查列數應該剛好等於專案數。

</details>

### Q7. 條件放 ON 還是 WHERE

**題目**：列出**所有**部門，以及各部門薪水 10 萬以上的員工；沒有這種員工的部門也要出現。先說說看如果把條件寫在 `WHERE` 會怎樣。

<details>
<summary>參考解答</summary>

寫在 `WHERE`：Sales、HR、Legal 都會消失，因為 `WHERE` 在 JOIN 之後執行，補 `NULL` 的列碰到 `e.salary >= 100000` 是 UNKNOWN，被篩掉，等於 INNER JOIN。

正確寫法：右表的條件放進 `ON`：

```sql
SELECT d.dept_name, e.name, e.salary
FROM departments d
LEFT JOIN employees e
  ON e.dept_id = d.dept_id
 AND e.salary >= 100000
ORDER BY d.dept_id, e.name;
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

**評分重點**

- 能解釋**為什麼**：`WHERE` 在 JOIN 之後執行。
- 知道規則：LEFT JOIN 時，右表的條件放 `ON`、左表的條件放 `WHERE`。

**追問**

- 如果要「只列 Taipei 的部門」呢？→ 那是左表的條件，放 `WHERE d.location = 'Taipei'`。
- INNER JOIN 的條件放 `ON` 或 `WHERE` 有差嗎？→ 結果一樣。

**20 秒口答**

條件寫在 WHERE 的話，因為 WHERE 在 JOIN 之後才執行，LEFT JOIN 補出來的 NULL 列會被篩掉，結果變成 INNER JOIN，沒有高薪員工的部門就消失了。所以右表的條件要放進 ON，只影響配對；左表的條件才放 WHERE。

</details>

### Q8. 自我反連接

**題目**：找出從來沒有擔任任何人主管的員工。

<details>
<summary>參考解答</summary>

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

如果寫成 `NOT IN`，會一列都查不到：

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

Alice 沒有主管，`manager_id` 有一個 `NULL`，`NOT IN` 就不可能成立。

**評分重點**

- 認出這是「反連接」，選 `NOT EXISTS` 或 `LEFT JOIN ... IS NULL`。
- 知道 `NOT IN` 遇到 `NULL` 的陷阱，而且能指出這份資料裡 `NULL` 從哪來。

**追問**

- 用 `LEFT JOIN` 怎麼寫？→ `FROM employees e LEFT JOIN employees r ON r.manager_id = e.emp_id WHERE r.emp_id IS NULL`。
- 一定要用 `NOT IN` 的話？→ 子查詢加 `WHERE manager_id IS NOT NULL`。

**20 秒口答**

這是反連接，我會用 NOT EXISTS，檢查沒有任何員工的主管編號等於這個人。不用 NOT IN，因為最上層主管的主管編號是 NULL，子查詢有一個 NULL，NOT IN 就回傳零列。另一種寫法是自己 LEFT JOIN 自己，再篩配對不到的列。

</details>

### Q9. 看 SQL 找問題：數字被放大

**題目**：下面這段 SQL 想算「每個部門的人數和專案總預算」，但 Engineering 算出 8 人、總預算 320 萬，實際是 4 人、80 萬。為什麼？怎麼改？

```sql
SELECT d.dept_name,
       COUNT(e.emp_id) AS headcount,
       SUM(p.budget)   AS total_budget
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
LEFT JOIN projects  p ON p.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name;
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

<details>
<summary>參考解答</summary>

部門對員工是一對多、部門對專案也是一對多，同時 JOIN 會變成「員工 × 專案」：Engineering 4 人 × 2 個專案 = 8 列，每個專案的預算被加了 4 次。

先把兩邊各自聚合成「一個部門一列」，再 JOIN：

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

**評分重點**

- 說得出「一對多 JOIN 會複製列」，兩個一對多會相乘。
- 修法是**先聚合再 JOIN**，而不是只加 `DISTINCT`。

**追問**

- `COUNT(DISTINCT e.emp_id)` 和 `SUM(DISTINCT p.budget)` 能修嗎？→ 計數可以，加總不行：兩個專案預算剛好相同就會被當成一個。
- 怎麼在寫的時候就發現？→ JOIN 前後各 `COUNT(*)` 比較，或想清楚每張表在 JOIN 欄位上是不是唯一。

**20 秒口答**

數字被放大是因為部門對員工、部門對專案都是一對多，同時 JOIN 就變成員工乘以專案，每個專案的預算被重複加了好幾次。正確做法是先把員工和專案各自聚合成一個部門一列，再 JOIN。COUNT DISTINCT 救得了人數，救不了加總。

</details>

---

## NULL

### Q10. 兩個看起來一樣的查詢

**題目**：下面兩個查詢都想算「薪水不是 90000 的人數」，結果為什麼不同？

```sql
SELECT COUNT(*) AS not_90k FROM employees WHERE salary <> 90000;
```

<!-- output -->
| not_90k |
|---|
| 10 |

（1 列）
<!-- /output -->

```sql
SELECT COUNT(*) - (SELECT COUNT(*) FROM employees WHERE salary = 90000) AS not_90k
FROM employees;
```

<!-- output -->
| not_90k |
|---|
| 11 |

（1 列）
<!-- /output -->

<details>
<summary>參考解答</summary>

差了 Henry：他的薪水是 `NULL`，`NULL <> 90000` 是 UNKNOWN，第一個查詢不會算他；第二個是「全部 13 人減掉 90000 的 2 人」，把 Henry 算進去了。

哪個才對取決於定義：薪水不知道的人，算不算「不是 90000」？確定要算的話：

```sql
SELECT COUNT(*) AS not_90k_or_unknown
FROM employees
WHERE salary <> 90000 OR salary IS NULL;
```

<!-- output -->
| not_90k_or_unknown |
|---|
| 11 |

（1 列）
<!-- /output -->

**評分重點**

- 能用三值邏輯解釋：和 `NULL` 比較是 UNKNOWN，`WHERE` 只留 TRUE。
- 會反問需求方：`NULL` 要怎麼算。

**追問**

- `WHERE NOT (salary = 90000)` 呢？→ 一樣不含 Henry，`NOT UNKNOWN` 還是 UNKNOWN。
- 標準 SQL 有沒有把 `NULL` 當一般值比較的運算子？→ `IS DISTINCT FROM`：`salary IS DISTINCT FROM 90000` 會包含 Henry。

**20 秒口答**

差別在薪水是 NULL 的那個人。第一個查詢用不等於，和 NULL 比較的結果是 UNKNOWN，WHERE 只保留 TRUE，所以他不會被算到；第二個查詢是全部人數減掉九萬的人數，就把他算進去了。哪個正確要看需求，我會先確認 NULL 要不要算。

</details>

### Q11. 計算缺值比例

**題目**：計算每個部門「薪水還沒設定」的人數和比例（%，取到小數點後一位）。

<details>
<summary>參考解答</summary>

```sql
SELECT dept_id,
       COUNT(*)                                                 AS headcount,
       COUNT(*) - COUNT(salary)                                 AS missing,
       ROUND(100.0 * (COUNT(*) - COUNT(salary)) / COUNT(*), 1)  AS missing_pct
FROM employees
GROUP BY dept_id
ORDER BY dept_id;
```

<!-- output -->
| dept_id | headcount | missing | missing_pct |
|---|---|---|---|
| NULL | 1 | 0 | 0.0 |
| 1 | 4 | 0 | 0.0 |
| 2 | 3 | 1 | 33.3 |
| 3 | 4 | 0 | 0.0 |
| 4 | 1 | 0 | 0.0 |

（5 列）
<!-- /output -->

**評分重點**

- 用 `COUNT(*) - COUNT(salary)` 算缺值，理解兩者差在 `NULL`。
- 乘 `100.0` 避免整數除法變成 0。

**追問**

- 改用 `SUM(CASE WHEN salary IS NULL THEN 1 ELSE 0 END)` 可以嗎？→ 可以，結果一樣，意圖更明確。
- 要包含沒有員工的部門？→ 從 `departments` `LEFT JOIN`，分母改 `COUNT(e.emp_id)`，而且要處理分母是 0：`NULLIF(COUNT(e.emp_id), 0)`。

**20 秒口答**

缺值人數就是 COUNT 星號減掉 COUNT 薪水，因為 COUNT 欄位會跳過 NULL。比例是缺值人數除以總人數再乘一百，分子要先乘一百點零，避免整數除法變成零。如果要包含沒有員工的部門，還要用 NULLIF 處理分母是零。

</details>

### Q12. NOT IN vs NOT EXISTS

**題目**：用這份資料舉例說明 `NOT IN` 和 `NOT EXISTS` 什麼時候結果不同。

<details>
<summary>參考解答</summary>

「沒有員工的部門」：

```sql
SELECT dept_name FROM departments
WHERE dept_id NOT IN (SELECT dept_id FROM employees);
```

<!-- output -->
| dept_name |
|---|

（0 列）
<!-- /output -->

```sql
SELECT d.dept_name FROM departments d
WHERE NOT EXISTS (SELECT 1 FROM employees e WHERE e.dept_id = d.dept_id);
```

<!-- output -->
| dept_name |
|---|
| Legal |

（1 列）
<!-- /output -->

Mike 的 `dept_id` 是 `NULL`。`5 NOT IN (1, 2, 3, 4, NULL)` 展開成 `5 <> 1 AND ... AND 5 <> NULL`，最後一項是 UNKNOWN，整個條件不可能是 TRUE。`NOT EXISTS` 只問「有沒有配對的列」，不受 `NULL` 影響。

**評分重點**

- 能把 `NOT IN` 展開成 `AND` 串來解釋。
- 說出 `IN` 沒有這個問題（`OR` 串只要一個 TRUE）。
- 結論：找「不存在」預設用 `NOT EXISTS`。

**追問**

- 子查詢的欄位如果有 `NOT NULL` 約束，`NOT IN` 就安全嗎？→ 是，但之後 schema 改了就會出錯，`NOT EXISTS` 比較穩。

**20 秒口答**

子查詢結果裡有 NULL 時，兩者就不同。NOT IN 是一串不等於用 AND 接起來，和 NULL 比的那項是 UNKNOWN，整串不可能成立，所以回傳零列；NOT EXISTS 只看有沒有配對的列。這份資料有員工沒有部門，用 NOT IN 就什麼都查不到。

</details>

---

## 子查詢與 CTE

### Q13. 兩個子查詢的組合

**題目**：找出薪水高於全公司平均，但**不是**自己部門最高薪的員工。

<details>
<summary>參考解答</summary>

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

**評分重點**

- 第一個是一般的純量子查詢，第二個是**相關**子查詢（用到外層的 `e.dept_id`），而且內外層都有別名。
- 「不是部門最高」寫成 `< MAX(...)`。

**追問**

- 用視窗函式改寫？→ CTE 裡算 `AVG(salary) OVER ()` 和 `MAX(salary) OVER (PARTITION BY dept_id)`，外層比較。
- 內層的 `e2.dept_id = e.dept_id` 少了別名會怎樣？→ 變成內層自己比自己，算出來的是全公司最高薪。

**20 秒口答**

我會用兩個子查詢，一個算全公司平均，另一個是相關子查詢，用外層員工的部門算部門最高薪。條件是薪水大於公司平均、而且小於部門最高薪。內外層一定要取不同的別名，否則部門條件會變成自己比自己。

</details>

### Q14. 用 CTE 拆步驟

**題目**：用 CTE 算出每個部門的薪水總額，以及佔全公司（有部門的員工）薪水總額的百分比。

<details>
<summary>參考解答</summary>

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

**評分重點**

- 每個 CTE 一個步驟，命名清楚；後面的 CTE 引用前面的。
- 說明分母的口徑：這裡排除了沒有部門的 Mike。

**追問**

- 不用 CTE 怎麼寫？→ 視窗函式：`SUM(total) OVER ()` 直接拿到總額。
- CTE 會比子查詢慢嗎？→ 看資料庫；PostgreSQL 會把只被引用一次、沒有副作用的 CTE 併進主查詢一起最佳化。

**20 秒口答**

我會拆成兩個 CTE，第一個算每個部門的薪水總額，第二個把它加總成全公司總額，最後接起來算百分比。好處是每一步都有名字，由上往下讀就懂。要注意分母的口徑，這裡沒有部門的員工不算在內，我會主動說明。

</details>

### Q15. IN vs EXISTS

**題目**：「至少有一位員工薪水超過 12 萬的部門」，用 `IN` 和 `EXISTS` 各寫一次，並說明差別。

<details>
<summary>參考解答</summary>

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

**評分重點**

- `IN`：值在不在清單裡，子查詢獨立；`EXISTS`：有沒有符合的列，通常是相關子查詢。
- 主動提到否定版的差異（`NOT IN` 遇到 `NULL`）。
- 效能不要背口訣，說「看執行計畫」。

**追問**

- 用 JOIN 寫要注意什麼？→ 一個部門有多個高薪員工時會重複，要 `DISTINCT`。

**20 秒口答**

IN 是先算出有高薪員工的部門清單，再看部門編號在不在清單裡；EXISTS 是對每個部門檢查有沒有符合條件的員工。這題兩者結果一樣，差別在否定版，NOT IN 遇到 NULL 會失效，NOT EXISTS 不會。效能我會看執行計畫，不死背。

</details>

---

## CASE WHEN 與集合運算

### Q16. 用 CASE 分組統計

**題目**：以 2025-01-01 為基準，把員工分成「滿 5 年」、「2 到 5 年」、「未滿 2 年」三組，統計各組人數。

<details>
<summary>參考解答</summary>

```sql
SELECT CASE
           WHEN hire_date <= date('2025-01-01', '-5 years') THEN '5+ years'
           WHEN hire_date <= date('2025-01-01', '-2 years') THEN '2-5 years'
           ELSE '< 2 years'
       END AS tenure,
       COUNT(*) AS headcount
FROM employees
GROUP BY tenure
ORDER BY MIN(hire_date);
```

<!-- output -->
| tenure | headcount |
|---|---|
| 5+ years | 4 |
| 2-5 years | 5 |
| < 2 years | 4 |

（3 列）
<!-- /output -->

**評分重點**

- `CASE` 的條件由嚴到寬排列（先判斷滿 5 年）。
- 日期計算的寫法：SQLite 的 `date(..., '-5 years')`，其他資料庫是 `DATEADD` / `INTERVAL`。
- `ORDER BY MIN(hire_date)` 讓組別依年資排序，而不是依字母。

**追問**

- `GROUP BY tenure` 用別名在 SQL Server 可以嗎？→ 不行，要把整個 `CASE` 再寫一次。
- 想把三組攤成三個欄位？→ 條件聚合：`COUNT(CASE WHEN ... THEN 1 END)` 各寫一個。

**20 秒口答**

我會用 CASE WHEN 依到職日分成三組，條件從最嚴格的滿五年開始寫，因為 CASE 會回傳第一個成立的分支。分好組之後 GROUP BY 這個 CASE 的結果，再 COUNT 人數。日期加減在各資料庫寫法不同，SQLite 用 date 函式加修飾詞。

</details>

### Q17. 加上合計列

**題目**：列出每個部門的人數（含沒有員工的部門），最後再加一列 `Total`，顯示有部門的員工總數。

<details>
<summary>參考解答</summary>

```sql
SELECT dept_name, headcount
FROM (
    SELECT 0 AS is_total, d.dept_id, d.dept_name, COUNT(e.emp_id) AS headcount
    FROM departments d
    LEFT JOIN employees e ON e.dept_id = d.dept_id
    GROUP BY d.dept_id, d.dept_name
    UNION ALL
    SELECT 1, NULL, 'Total', COUNT(*)
    FROM employees
    WHERE dept_id IS NOT NULL
) AS t
ORDER BY is_total, dept_id;
```

<!-- output -->
| dept_name | headcount |
|---|---|
| Engineering | 4 |
| Data | 3 |
| Sales | 4 |
| HR | 1 |
| Legal | 0 |
| Total | 12 |

（6 列）
<!-- /output -->

**評分重點**

- 用 `UNION ALL` 把明細和合計疊起來，兩邊欄位數、型別對齊。
- 用一個排序用的欄位（`is_total`）確保合計在最後；`ORDER BY` 寫在最外層。
- 用 `UNION ALL` 而不是 `UNION`：不需要去重，也比較快。

**追問**

- 有沒有內建的寫法？→ 有些資料庫支援 `GROUP BY ROLLUP` 自動產生小計列；SQLite 沒有，所以用 `UNION ALL` 自己加。
- 為什麼合計用 `COUNT(*)` 而不是加總上面的數字？→ 都可以；直接從原表算比較直覺，也能順便驗證明細加起來對不對（4 + 3 + 4 + 1 + 0 = 12）。

**20 秒口答**

我會用 UNION ALL 把兩個查詢疊起來，上面是每個部門的人數，下面是一列 Total。為了讓合計排在最後，兩邊都加一個排序用的欄位，最外層再 ORDER BY。用 UNION ALL 而不是 UNION，因為不需要去重，也比較快。

</details>

---

## 視窗函式

### Q18. 三種排名函式

**題目**：用 Sales 部門的薪水示範 `ROW_NUMBER`、`RANK`、`DENSE_RANK` 的差別。

<details>
<summary>參考解答</summary>

```sql
SELECT name,
       salary,
       ROW_NUMBER() OVER (ORDER BY salary DESC, emp_id) AS row_num,
       RANK()       OVER (ORDER BY salary DESC)         AS rnk,
       DENSE_RANK() OVER (ORDER BY salary DESC)         AS dense_rnk
FROM employees
WHERE dept_id = 3
ORDER BY salary DESC, emp_id;
```

<!-- output -->
| name | salary | row_num | rnk | dense_rnk |
|---|---|---|---|---|
| Ivy Chang | 90000 | 1 | 1 | 1 |
| Jack Wang | 90000 | 2 | 1 | 1 |
| Kevin Yang | 70000 | 3 | 3 | 2 |
| Kevin Yang | 70000 | 4 | 3 | 2 |

（4 列）
<!-- /output -->

**評分重點**

- 能看著結果說明：同分時 `ROW_NUMBER` 硬給不同號碼、`RANK` 同號後跳號（1, 1, 3, 3）、`DENSE_RANK` 同號不跳號（1, 1, 2, 2）。
- `ROW_NUMBER` 加了第二排序欄位，結果才穩定。

**追問**

- 「Sales 第二高的薪水」用哪個？→ `DENSE_RANK() = 2` → 70000。
- 「Sales 薪水排名前 2 的人」呢？→ 先問同分怎麼算；`RANK() <= 2` 是 Ivy、Jack 兩人。

**20 秒口答**

三個都依排序編號，差別在同分。Sales 有兩個九萬、兩個七萬，ROW_NUMBER 是一二三四，RANK 是一一三三，同號後跳號，DENSE_RANK 是一一二二，同號不跳號。所以找第幾高的薪水用 DENSE_RANK，每組只取一筆用 ROW_NUMBER。

</details>

### Q19. 佔部門的比例與部門內排名

**題目**：列出 Engineering 和 Data 每個人的薪水、佔自己部門薪水總額的比例（%），以及部門內的薪水排名。

<details>
<summary>參考解答</summary>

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

**評分重點**

- `SUM(...) OVER (PARTITION BY ...)` 讓每一列都拿到部門總額，不用另外 JOIN。
- 注意 Henry：`salary` 是 `NULL`，比例是 `NULL`；`RANK` 的 `DESC` 在 SQLite 把 `NULL` 排最後。

**追問**

- 用 `GROUP BY` 做得到嗎？→ 要先 `GROUP BY` 算部門總額，再 JOIN 回員工表，比較囉嗦。
- 比例加起來是 100 嗎？→ 四捨五入後不一定剛好 100。

**20 秒口答**

我會用 SUM 搭配 OVER PARTITION BY 部門，讓每個人旁邊都有自己部門的薪水總額，再用自己的薪水去除。排名用 RANK 一樣依部門分組，依薪水由高到低。視窗函式的好處是保留每一列，不用像 GROUP BY 那樣先聚合再 JOIN 回來。

</details>

### Q20. 分組累計

**題目**：依到職日，算出每個部門「到這個人為止」的累計人數。

<details>
<summary>參考解答</summary>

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

**評分重點**

- `PARTITION BY` 讓每個部門各自從 1 開始。
- `ORDER BY` 加上 `emp_id`：Sales 的兩個 Kevin 同一天到職，不加的話兩列會拿到一樣的累計值。

**追問**

- 不加 `emp_id` 會怎樣？為什麼？→ 有 `ORDER BY` 時預設範圍包含排序值相同的列，同一天的兩人都會是 4。
- 想要「累計薪資」？→ 把 `COUNT(*)` 換成 `SUM(salary)`。

**20 秒口答**

我用 COUNT 星號搭配 OVER，PARTITION BY 部門讓每個部門各自重新累計，ORDER BY 到職日決定累計的順序。要注意同一天到職的人，預設會被一起算，所以我在排序裡再加上員工編號，讓每一列都是逐筆累計。

</details>

---

## 經典題型

### Q21. 第 N 高的薪水

**題目**：寫出全公司第 3 高的薪水；如果第 N 高不存在（例如第 10 高），要回傳 `NULL`。

<details>
<summary>參考解答</summary>

```sql
SELECT (
    SELECT DISTINCT salary
    FROM employees
    WHERE salary IS NOT NULL
    ORDER BY salary DESC
    LIMIT 1 OFFSET 2          -- 第 N 高 → OFFSET N-1
) AS third_highest;
```

<!-- output -->
| third_highest |
|---|
| 120000 |

（1 列）
<!-- /output -->

只有 9 種不同的薪水，第 10 高不存在：

```sql
SELECT (
    SELECT DISTINCT salary
    FROM employees
    WHERE salary IS NOT NULL
    ORDER BY salary DESC
    LIMIT 1 OFFSET 9
) AS tenth_highest;
```

<!-- output -->
| tenth_highest |
|---|
| NULL |

（1 列）
<!-- /output -->

**評分重點**

- `DISTINCT`：120000 有兩個人，不加的話「第 3 高」和「第 4 高」都會是 120000。
- 外層包成純量子查詢：沒有資料時回傳一列 `NULL`，而不是 0 列。
- 排除 `NULL`：在 PostgreSQL 的 `DESC` 排序中 `NULL` 會排第一。

**追問**

- 用視窗函式怎麼寫？→ `DENSE_RANK() OVER (ORDER BY salary DESC) = N`，外面包 `MAX()`，同樣能在沒有資料時回傳 `NULL`。
- 要寫成函式（N 是參數）？→ 應用程式裡用參數化查詢把 N−1 帶進 `OFFSET ?`。

**20 秒口答**

第 N 高是第 N 個不同的薪水，所以我先 DISTINCT，由高到低排，用 OFFSET N 減一取一筆，再包成純量子查詢，沒有資料時才會回傳 NULL 而不是零列。我也會排除 NULL 的薪水，因為有些資料庫會把 NULL 排在最前面。

</details>

### Q22. 每個部門前 2 高

**題目**：列出每個部門薪水前 2 高的員工（同薪水的人都要列出），顯示部門名稱。

<details>
<summary>參考解答</summary>

```sql
WITH ranked AS (
    SELECT e.dept_id, e.name, e.salary,
           DENSE_RANK() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC) AS rnk
    FROM employees e
    WHERE e.salary IS NOT NULL
)
SELECT d.dept_name, r.name, r.salary, r.rnk
FROM ranked r
JOIN departments d ON d.dept_id = r.dept_id
WHERE r.rnk <= 2
ORDER BY d.dept_id, r.rnk, r.name;
```

<!-- output -->
| dept_name | name | salary | rnk |
|---|---|---|---|
| Engineering | Alice Chen | 150000 | 1 |
| Engineering | Bob Lin | 120000 | 2 |
| Engineering | Carol Wu | 120000 | 2 |
| Data | Grace Liu | 125000 | 1 |
| Data | Frank Huang | 110000 | 2 |
| Sales | Ivy Chang | 90000 | 1 |
| Sales | Jack Wang | 90000 | 1 |
| Sales | Kevin Yang | 70000 | 2 |
| Sales | Kevin Yang | 70000 | 2 |
| HR | Lily Hsu | 75000 | 1 |

（10 列）
<!-- /output -->

**評分重點**

- 視窗函式在 CTE 裡算、外層篩選（不能直接放 `WHERE`）。
- 先問「前 2 高」的定義，再選 `DENSE_RANK`（前 2 個薪水等級）或 `RANK`（名次前 2）。
- 知道 Sales 會出現 4 列：90000 兩人、70000 兩人（其中一筆是重複資料）。

**追問**

- MySQL 5.7 沒有視窗函式怎麼辦？→ 相關子查詢：「同部門裡比我高的不同薪水少於 2 個」。
- 改成 `RANK() <= 2` 結果會差在哪？→ Sales 只剩 Ivy、Jack（下一名是第 3 名）；Engineering 一樣是 Alice、Bob、Carol。

**20 秒口答**

我在 CTE 裡用 DENSE_RANK，依部門分組、薪水由高到低排名，外層篩排名小於等於二，再 JOIN 部門表拿名稱。用 DENSE_RANK 是因為同薪水都要列，而且算的是前兩個薪水等級。如果面試官指的是名次前二，就改用 RANK。

</details>

### Q23. 刪除重複資料

**題目**：email 有重複。先列出「會被刪掉的列」（每個 email 保留 `emp_id` 最小的），再執行刪除並驗證。

<details>
<summary>參考解答</summary>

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

**評分重點**

- 先 `SELECT` 確認範圍，再用同一個條件 `DELETE`。
- 放在交易裡，刪完檢查（沒有重複了），沒問題才 `COMMIT`。
- 這裡的 `NOT IN` 是安全的：`MIN(emp_id)` 是主鍵，不會有 `NULL`。

**追問**

- 用視窗函式怎麼找要刪的列？→ `ROW_NUMBER() OVER (PARTITION BY email ORDER BY emp_id) > 1` 的列。
- 刪完之後怎麼避免再發生？→ 加 `UNIQUE` 約束（索引）。
- 如果 email 大小寫不同（`Kevin.Yang@...`）？→ 分組前先 `LOWER(TRIM(email))`。

**20 秒口答**

我會先用 SELECT 找出要刪的列，條件是編號不在每個 email 的最小編號清單裡，確認無誤後，在交易裡用同樣的條件 DELETE。刪完再檢查一次沒有重複的 email，才 COMMIT。最後我會建議加上唯一約束，避免重複資料再出現。

</details>

### Q24. 主管的團隊統計

**題目**：列出每位主管的姓名、直屬部屬人數、部屬的平均薪水（不含主管自己），依人數由多到少排序。

<details>
<summary>參考解答</summary>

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

**評分重點**

- Self join 的方向正確：`e.manager_id = m.emp_id`，`m` 是主管、`e` 是部屬。
- `GROUP BY` 用 `m.emp_id`（不是只用名字，避免同名的人被併在一起）。
- 看得出 Frank 團隊的平均只算了 Grace（Henry 的薪水是 `NULL`）。

**追問**

- 要包含沒有部屬的人（顯示 0）？→ `LEFT JOIN`，人數用 `COUNT(e.emp_id)`。
- 要算「整個團隊」（包含間接部屬）？→ 需要 `WITH RECURSIVE` 往下展開組織樹。

**20 秒口答**

這是 self join，員工表當成主管 m 和部屬 e，用部屬的主管編號對到主管的員工編號，再依主管分組算人數和平均薪水。分組用主管的編號而不是名字，避免同名的人被併在一起。AVG 會跳過薪水是 NULL 的部屬。

</details>

---

## 觀念口答

### Q25. 索引為什麼沒用到

**題目**：`hire_date` 上有索引，為什麼 `WHERE strftime('%Y', hire_date) = '2020'` 還是很慢？怎麼改？

<details>
<summary>參考解答</summary>

```sql
CREATE INDEX idx_employees_hire ON employees (hire_date);

EXPLAIN QUERY PLAN
SELECT name FROM employees WHERE strftime('%Y', hire_date) = '2020';

EXPLAIN QUERY PLAN
SELECT name FROM employees WHERE hire_date >= '2020-01-01' AND hire_date < '2021-01-01';
```

<!-- output -->
第 1 個查詢的結果：

| id | parent | notused | detail |
|---|---|---|---|
| 2 | 0 | 216 | SCAN employees |

（1 列）

第 2 個查詢的結果：

| id | parent | notused | detail |
|---|---|---|---|
| 3 | 0 | 164 | SEARCH employees USING INDEX idx_employees_hire (hire_date>? AND hire_date<?) |

（1 列）
<!-- /output -->

索引排序的是 `hire_date` 本身，不是 `strftime('%Y', hire_date)` 的結果，所以第一個只能 `SCAN` 每一列；改寫成對欄位本身的範圍條件，就能 `SEARCH ... USING INDEX`。

**評分重點**

- 知道「在索引欄位上套函式」會讓索引失效，並給出範圍條件的改寫。
- 會用執行計畫（`EXPLAIN`）驗證，而不是用猜的。

**追問**

- 還有哪些情況用不到索引？→ `LIKE '%xx'`、複合索引沒用到最左欄位、隱含型別轉換、資料太少或選擇性太低。
- 一定要用函式查詢怎麼辦？→ 有些資料庫支援函式索引（expression index），直接對運算式建索引。

**20 秒口答**

因為索引排序的是到職日本身，套上取年份的函式後，資料庫只能每一列都算一次再比，變成全表掃描。改法是寫成對欄位本身的範圍條件，大於等於 2020 年一月一日、小於隔年一月一日，就能用到索引，我會用 EXPLAIN 確認。

</details>

### Q26. 交易

**題目**：把 Bob 的薪水調降 5000、Carol 調升 5000，兩個更新必須同時成功或同時失敗。寫出 SQL 並解釋 ACID。

<details>
<summary>參考解答</summary>

```sql
BEGIN;
UPDATE employees SET salary = salary - 5000 WHERE emp_id = 2;
UPDATE employees SET salary = salary + 5000 WHERE emp_id = 3;
COMMIT;
SELECT emp_id, name, salary FROM employees WHERE emp_id IN (2, 3);
```

<!-- output -->
| emp_id | name | salary |
|---|---|---|
| 2 | Bob Lin | 115000 |
| 3 | Carol Wu | 125000 |

（2 列）
<!-- /output -->

任何一步失敗就 `ROLLBACK`，兩個更新都不生效（Atomicity）；交易前後總薪資不變、約束都成立（Consistency）；其他人不會讀到只改了一半的狀態（Isolation）；`COMMIT` 之後就算當機也不會遺失（Durability）。

**評分重點**

- 交易的邊界正確：兩個 `UPDATE` 都在 `BEGIN` 和 `COMMIT` 之間。
- ACID 每個字母都能用這個例子解釋，而不是背定義。

**追問**

- 隔離等級有哪些？→ Read Uncommitted、Read Committed、Repeatable Read、Serializable，越嚴格越安全、併發越低。
- 應用程式裡怎麼寫？→ 例如 Python `sqlite3` 的 `with conn:`，區塊成功就 commit、例外就 rollback。

**20 秒口答**

我會把兩個 UPDATE 包在同一個交易裡，BEGIN 開始、兩個都成功才 COMMIT，任何一個失敗就 ROLLBACK。這就是原子性；一致性是前後總薪資不變；隔離性是別人看不到改一半的狀態；持久性是提交之後不會遺失。

</details>

### Q27. DELETE / TRUNCATE / DROP

**題目**：`DELETE`、`TRUNCATE`、`DROP` 差在哪？哪些能 `ROLLBACK`？

<details>
<summary>參考解答</summary>

| | `DELETE` | `TRUNCATE` | `DROP` |
|---|---|---|---|
| 刪什麼 | 符合條件的列 | 全部的列 | 整張表（結構 + 資料） |
| `WHERE` | 可以 | 不行 | — |
| 速度 | 逐列，慢 | 快 | 快 |
| 自動編號 | 不重置 | MySQL、SQL Server 重置；PostgreSQL 要加 `RESTART IDENTITY` | — |
| `ROLLBACK` | 可以 | PostgreSQL、SQL Server 可以；MySQL 不行 | 看資料庫 |

SQLite 沒有 `TRUNCATE`，用不加 `WHERE` 的 `DELETE`。

**評分重點**

- 三者的範圍差異（列 / 全部列 / 整張表）。
- 知道 `TRUNCATE` 能不能回復**依資料庫而定**，不要一概而論。

**追問**

- 為什麼 `TRUNCATE` 比較快？→ 不逐列刪除、不逐列記錄、不觸發 `ON DELETE` trigger。
- 不小心 `DROP` 了怎麼辦？→ 靠備份還原；所以正式環境的危險操作要有權限控管和審核。

**20 秒口答**

DELETE 是逐列刪除，可以加條件，也能回復；TRUNCATE 一次清空整張表，比較快，但不能加條件，能不能回復要看資料庫，MySQL 不行，PostgreSQL 可以；DROP 是連表的結構一起刪掉。SQLite 沒有 TRUNCATE，用不加條件的 DELETE。

</details>

### Q28. 正規化

**題目**：什麼是正規化？在這份練習資料庫裡，哪裡體現了正規化？

<details>
<summary>參考解答</summary>

正規化是把資料拆到不同的表，讓每個事實只存一份，避免重複造成不一致。這份資料庫裡，部門名稱和地點只存在 `departments`，員工表只記 `dept_id`：

```sql
SELECT d.dept_name, d.location, COUNT(e.emp_id) AS employees_referencing
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name, d.location
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | location | employees_referencing |
|---|---|---|
| Engineering | Taipei | 4 |
| Data | Taipei | 3 |
| Sales | Taichung | 4 |
| HR | Kaohsiung | 1 |
| Legal | Taipei | 0 |

（5 列）
<!-- /output -->

Sales 被 4 列員工資料參照，但 `'Sales'` 和 `'Taichung'` 只存了一次；Sales 搬到別的城市時只要改 `departments` 的一列。反過來說，`employees` 裡兩筆一模一樣的 Kevin Yang 正是**沒有約束**造成的重複。

**評分重點**

- 一句話說出目的：每個事實只存一份 → 避免更新異常。
- 能說出代價（要 JOIN）和反正規化的場景（報表、資料倉儲）。

**追問**

- 什麼時候會刻意反正規化？→ 讀多寫少、查詢速度優先的場景，用冗餘換掉 JOIN。

**20 秒口答**

正規化是把資料拆到不同的表，讓每個事實只存一份，避免重複資料更新時不一致。這份資料的部門名稱和地點只存在部門表，員工只記部門編號，部門搬家只要改一列。代價是查詢要 JOIN，所以報表有時會刻意反正規化。

</details>

---

## AI 應用延伸

### Q29. Text-to-SQL 的安全

**題目**：你在做一個內部的 Text-to-SQL 工具，讓同事用自然語言查資料。怎麼避免模型產生的 SQL 傷害資料庫、或給出錯的答案？

<details>
<summary>參考解答</summary>

| 層次 | 做法 |
|---|---|
| 資料庫權限 | 專用的**唯讀帳號**，只能看必要的表或 View（隱藏薪資、個資等敏感欄位） |
| 執行前檢查 | 只接受單一 `SELECT`；包成子查詢加 `LIMIT`；設定 timeout |
| 提升正確率 | prompt 給 schema、欄位說明、範例值、資料庫方言、few-shot 範例；把錯誤訊息回傳給模型修正 |
| 結果驗證 | 檢查空結果、`NULL`、列數是否合理；把 SQL 一起顯示給使用者；用「問題 → 標準答案」的測試集評估執行結果 |

**評分重點**

- 把**資料庫層的唯讀權限**當成最後防線，而不是只靠字串檢查。
- 意識到最常見的風險是「能跑但答案錯」（JOIN 膨脹、`NULL`），不只是惡意 SQL。
- 提到評估方法：比對執行結果，而不是比對 SQL 字串。

**追問**

- 使用者在問題裡藏指令（prompt injection）怎麼辦？→ 權限已經限制了能做的事；另外不要讓模型同時有寫入或對外發送的能力。
- schema 很大放不進 prompt？→ 先用檢索找出相關的表和欄位，只放相關的部分。

**20 秒口答**

我會做三層防護。第一層是資料庫權限，給工具一個只能讀特定 View 的帳號；第二層是執行前檢查，只接受單一 SELECT，限制筆數和時間；第三層是驗證結果，檢查空值和列數，並把 SQL 給使用者看。

</details>

### Q30. 看程式碼找問題

**題目**：下面的 Python 函式有兩個問題，找出來並修正。

<!-- verify: skip (intentionally vulnerable example) -->
```python
def search(conn, keyword, sort_by):
    sql = f"SELECT name, salary FROM employees WHERE name LIKE '%{keyword}%' ORDER BY {sort_by}"
    return conn.execute(sql).fetchall()
```

<details>
<summary>參考解答</summary>

1. `keyword` 直接拼進 SQL → SQL injection，例如輸入 `' OR '1'='1' --` 就會改變查詢。值要用參數。
2. `sort_by` 是欄位名稱，**不能**用參數代入，也不能直接拼使用者輸入 → 用白名單。

<!-- verify: run -->
```python
import sqlite3

SORTABLE = {"name", "salary", "hire_date"}

def search(conn, keyword, sort_by):
    if sort_by not in SORTABLE:
        raise ValueError(f"cannot sort by {sort_by!r}")
    sql = f"SELECT name, salary FROM employees WHERE name LIKE ? ORDER BY {sort_by}"
    return conn.execute(sql, (f"%{keyword}%",)).fetchall()

conn = sqlite3.connect("data/practice.db")
print(search(conn, "an", "salary"))
print(search(conn, "' OR '1'='1' --", "name"))
try:
    search(conn, "a", "salary; DROP TABLE employees")
except ValueError as exc:
    print("rejected:", exc)
```

<!-- output -->
```text
[('Kevin Yang', 70000), ('Kevin Yang', 70000), ('Ivy Chang', 90000), ('Jack Wang', 90000), ('Frank Huang', 110000)]
[]
rejected: cannot sort by 'salary; DROP TABLE employees'
```
<!-- /output -->

惡意輸入在參數化後只是一個奇怪的關鍵字，查不到任何人；排序欄位不在白名單就直接拒絕。

**評分重點**

- 兩個問題都要找到：值的注入、名稱的注入。
- 知道參數只能代表**值**，名稱要靠白名單。
- `%` 萬用字元放在參數值裡（`f"%{keyword}%"`），而不是寫在 SQL 字串裡。

**追問**

- 換成 PostgreSQL（psycopg）要改什麼？→ 佔位符號從 `?` 改成 `%s`，概念完全一樣。
- 使用者輸入的 `%`、`_` 會被當成萬用字元，要怎麼處理？→ 先跳脫這兩個字元，再搭配 `ESCAPE`。

**20 秒口答**

第一個問題是關鍵字直接用字串拼進 SQL，會被 SQL injection，要改成參數化查詢，把百分比符號放在參數值裡。第二個問題是排序欄位也是直接拼接，但欄位名稱不能用參數代入，所以我會用白名單檢查，不在清單裡就拒絕。

</details>

---

[回目錄](README.md)
