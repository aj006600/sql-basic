# 第 1 章 查詢基礎【必考】

> **一句話重點**：`SELECT` 決定要哪些**欄**、`FROM` 決定從哪張**表**、`WHERE` 決定留下哪些**列**；`ORDER BY` 和 `LIMIT` 最後才決定怎麼排、拿幾筆。

| 考點 | 優先級 |
|---|---|
| `SELECT` / `FROM` / `WHERE` | 【必考】 |
| 比較與邏輯運算（`AND` / `OR` / `NOT` 的優先順序） | 【必考】 |
| `IN` / `BETWEEN` / `LIKE` | 【必考】 |
| `DISTINCT` | 【必考】 |
| `ORDER BY`（`ASC` / `DESC`、多欄排序） | 【必考】 |
| `LIMIT` / `OFFSET` | 【必考】 |
| 欄位與資料表別名 | 【常考】 |

練習資料的設計請看 [README 的練習資料庫](../README.md#練習資料庫)；本章只用到 `employees` 和 `departments`。

---

## 語法與最小範例

### 基本骨架

```text
SELECT 欄位1, 欄位2          -- 要哪些欄（* 代表全部）
FROM 資料表                  -- 從哪張表
WHERE 條件                   -- 只留下符合條件的列
ORDER BY 欄位 [ASC | DESC]   -- 排序，預設 ASC（小到大）
LIMIT n [OFFSET m];          -- 跳過 m 列後取 n 列
```

先看一次完整的員工表，後面所有章節都用這份資料：

```sql
SELECT * FROM employees;
```

<!-- output -->
| emp_id | name | email | dept_id | manager_id | salary | hire_date |
|---|---|---|---|---|---|---|
| 1 | Alice Chen | alice.chen@corp.com | 1 | NULL | 150000 | 2018-03-01 |
| 2 | Bob Lin | bob.lin@corp.com | 1 | 1 | 120000 | 2019-07-15 |
| 3 | Carol Wu | carol.wu@corp.com | 1 | 2 | 120000 | 2020-01-10 |
| 4 | David Lee | david.lee@corp.com | 1 | 2 | 95000 | 2021-05-20 |
| 5 | Frank Huang | frank.huang@corp.com | 2 | 1 | 110000 | 2019-11-11 |
| 6 | Grace Liu | grace.liu@corp.com | 2 | 5 | 125000 | 2020-06-01 |
| 7 | Henry Tsai | henry.tsai@corp.com | 2 | 5 | NULL | 2024-02-01 |
| 8 | Ivy Chang | ivy.chang@corp.com | 3 | 1 | 90000 | 2018-08-08 |
| 9 | Jack Wang | jack.wang@corp.com | 3 | 8 | 90000 | 2021-03-15 |
| 10 | Kevin Yang | kevin.yang@corp.com | 3 | 8 | 70000 | 2023-07-01 |
| 11 | Lily Hsu | lily.hsu@corp.com | 4 | 1 | 75000 | 2020-10-01 |
| 12 | Mike Kuo | mike.kuo@corp.com | NULL | 2 | 60000 | 2024-06-01 |
| 13 | Kevin Yang | kevin.yang@corp.com | 3 | 8 | 70000 | 2023-07-01 |

（13 列）
<!-- /output -->

### SELECT / FROM / WHERE【必考】

```sql
SELECT name, salary
FROM employees
WHERE dept_id = 2;
```

<!-- output -->
| name | salary |
|---|---|
| Frank Huang | 110000 |
| Grace Liu | 125000 |
| Henry Tsai | NULL |

（3 列）
<!-- /output -->

注意 Henry 的薪水是 `NULL`（還沒設定），第 4 章會專門處理。

### 比較與邏輯運算【必考】

| 運算子 | 意思 | 運算子 | 意思 |
|---|---|---|---|
| `=` | 等於 | `<>` 或 `!=` | 不等於（`<>` 是標準寫法） |
| `>` / `>=` | 大於 / 大於等於 | `<` / `<=` | 小於 / 小於等於 |
| `AND` | 兩邊都成立 | `OR` | 任一邊成立 |
| `NOT` | 反轉條件 | 優先順序 | `NOT` > `AND` > `OR` |

```sql
SELECT name, dept_id, salary
FROM employees
WHERE salary >= 100000 AND dept_id <> 1;
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Frank Huang | 2 | 110000 |
| Grace Liu | 2 | 125000 |

（2 列）
<!-- /output -->

### IN / BETWEEN / LIKE【必考】

| 寫法 | 等同於 | 重點 |
|---|---|---|
| `dept_id IN (2, 3)` | `dept_id = 2 OR dept_id = 3` | 清單比對，比一串 `OR` 好讀 |
| `salary BETWEEN 90000 AND 120000` | `salary >= 90000 AND salary <= 120000` | **兩端都包含**，小的要寫前面 |
| `name LIKE 'K%'` | — | `%` = 任意長度字元（含 0 個），`_` = 剛好一個字元 |

```sql
SELECT name, dept_id FROM employees WHERE dept_id IN (2, 4);
```

<!-- output -->
| name | dept_id |
|---|---|
| Frank Huang | 2 |
| Grace Liu | 2 |
| Henry Tsai | 2 |
| Lily Hsu | 4 |

（4 列）
<!-- /output -->

```sql
SELECT name, salary
FROM employees
WHERE salary BETWEEN 90000 AND 120000
ORDER BY salary;
```

<!-- output -->
| name | salary |
|---|---|
| Ivy Chang | 90000 |
| Jack Wang | 90000 |
| David Lee | 95000 |
| Frank Huang | 110000 |
| Bob Lin | 120000 |
| Carol Wu | 120000 |

（6 列）
<!-- /output -->

兩端的 90000（Ivy、Jack）和 120000（Bob、Carol）都有被包含進來。

```sql
SELECT name FROM employees WHERE name LIKE '_o%';   -- 第二個字母是 o
```

<!-- output -->
| name |
|---|
| Bob Lin |

（1 列）
<!-- /output -->

### DISTINCT【必考】

`DISTINCT` 去掉**整列**都重複的結果。`NULL` 在這裡被視為同一個值，所以只會留下一個 `NULL`。

```sql
SELECT DISTINCT dept_id FROM employees ORDER BY dept_id;
```

<!-- output -->
| dept_id |
|---|
| NULL |
| 1 |
| 2 |
| 3 |
| 4 |

（5 列）
<!-- /output -->

### ORDER BY【必考】

```sql
SELECT name, dept_id, salary
FROM employees
ORDER BY dept_id, salary DESC;   -- 先依部門（小到大），同部門再依薪水（大到小）
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Mike Kuo | NULL | 60000 |
| Alice Chen | 1 | 150000 |
| Bob Lin | 1 | 120000 |
| Carol Wu | 1 | 120000 |
| David Lee | 1 | 95000 |
| Grace Liu | 2 | 125000 |
| Frank Huang | 2 | 110000 |
| Henry Tsai | 2 | NULL |
| Ivy Chang | 3 | 90000 |
| Jack Wang | 3 | 90000 |
| Kevin Yang | 3 | 70000 |
| Kevin Yang | 3 | 70000 |
| Lily Hsu | 4 | 75000 |

（13 列）
<!-- /output -->

`DESC` 只作用在它前面那一個欄位，`dept_id` 仍然是預設的 `ASC`。SQLite 把 `NULL` 當成最小值，所以 `ASC` 時 `NULL` 排最前面（各資料庫不同，見 [dialects.md](../dialects.md)）。

### LIMIT / OFFSET【必考】

```sql
SELECT emp_id, name
FROM employees
ORDER BY emp_id
LIMIT 4 OFFSET 4;   -- 跳過前 4 列，取接下來的 4 列（第 2 頁）
```

<!-- output -->
| emp_id | name |
|---|---|
| 5 | Frank Huang |
| 6 | Grace Liu |
| 7 | Henry Tsai |
| 8 | Ivy Chang |

（4 列）
<!-- /output -->

SQL Server 沒有 `LIMIT`，要用 `TOP` 或 `OFFSET ... FETCH`，見 [dialects.md](../dialects.md)。

### 欄位與資料表別名【常考】

```sql
SELECT e.name AS employee_name,
       e.salary * 12 AS annual_salary
FROM employees AS e
WHERE e.dept_id = 3;
```

<!-- output -->
| employee_name | annual_salary |
|---|---|
| Ivy Chang | 1080000 |
| Jack Wang | 1080000 |
| Kevin Yang | 840000 |
| Kevin Yang | 840000 |

（4 列）
<!-- /output -->

- 欄位別名：`AS` 後面的名字會變成結果的欄名，`AS` 可以省略。
- 資料表別名：`FROM employees AS e` 之後用 `e.name` 指定欄位；JOIN 多張表時必用（第 3 章）。
- 別名能用在 `ORDER BY`，但**標準 SQL 不能用在 `WHERE`**，原因是執行順序（第 2 章）。

---

## 實際執行的例子

### 例 1：條件組合 + 排序 + 取前幾筆

「2019 年（含）以後到職、薪水 9 萬以上的員工，薪水高到低，取前 3 位」

```sql
SELECT name, salary, hire_date
FROM employees
WHERE hire_date >= '2019-01-01'
  AND salary >= 90000
ORDER BY salary DESC
LIMIT 3;
```

<!-- output -->
| name | salary | hire_date |
|---|---|---|
| Grace Liu | 125000 | 2020-06-01 |
| Bob Lin | 120000 | 2019-07-15 |
| Carol Wu | 120000 | 2020-01-10 |

（3 列）
<!-- /output -->

日期存成 `'YYYY-MM-DD'` 字串時，字串比較的順序剛好等於日期順序，所以可以直接用 `>=` 比。

### 例 2：多欄排序處理同分

Bob 和 Carol 薪水都是 120000。只依薪水排序時兩人的先後沒有保證，加第二個排序欄位才穩定：

```sql
SELECT name, salary
FROM employees
ORDER BY salary DESC, name ASC
LIMIT 4;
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

### 例 3：DISTINCT 多個欄位

```sql
SELECT DISTINCT name, email
FROM employees
WHERE dept_id = 3;
```

<!-- output -->
| name | email |
|---|---|
| Ivy Chang | ivy.chang@corp.com |
| Jack Wang | jack.wang@corp.com |
| Kevin Yang | kevin.yang@corp.com |

（3 列）
<!-- /output -->

Sales 部門有 4 列資料，但 Kevin Yang 的兩列在 `(name, email)` 上完全相同，所以只剩 3 列（這兩列是刻意埋的重複資料，第 8 章會找出來）。

### 例 4：LIKE 的大小寫

```sql
SELECT name FROM employees WHERE name LIKE 'k%';
```

<!-- output -->
| name |
|---|
| Kevin Yang |
| Kevin Yang |

（2 列）
<!-- /output -->

SQLite 的 `LIKE` 對英文字母**不分大小寫**，所以 `'k%'` 也找得到 Kevin。PostgreSQL 的 `LIKE` 分大小寫（要用 `ILIKE`），MySQL / SQL Server 看 collation，見 [dialects.md](../dialects.md)。

---

## 常見陷阱

### 陷阱 1：AND 比 OR 先算

題目：「找出 Engineering（1）或 Data（2）部門裡，薪水超過 10 萬的人。」

❌ 沒加括號：

```sql
SELECT name, dept_id, salary
FROM employees
WHERE dept_id = 1 OR dept_id = 2 AND salary > 100000;
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Alice Chen | 1 | 150000 |
| Bob Lin | 1 | 120000 |
| Carol Wu | 1 | 120000 |
| David Lee | 1 | 95000 |
| Frank Huang | 2 | 110000 |
| Grace Liu | 2 | 125000 |

（6 列）
<!-- /output -->

David（95000）也被選進來了。因為 `AND` 先算，實際上變成 `dept_id = 1 OR (dept_id = 2 AND salary > 100000)`：Engineering 全部都會進來。

✅ 加括號，或改用 `IN`：

```sql
SELECT name, dept_id, salary
FROM employees
WHERE dept_id IN (1, 2) AND salary > 100000;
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

### 陷阱 2：字串用了雙引號

標準 SQL 裡，**單引號是字串、雙引號是識別字**（欄名、表名）。

❌ 雙引號：

```sql
SELECT * FROM departments WHERE dept_name = "dept_name";
```

<!-- output -->
| dept_id | dept_name | location |
|---|---|---|
| 1 | Engineering | Taipei |
| 2 | Data | Taipei |
| 3 | Sales | Taichung |
| 4 | HR | Kaohsiung |
| 5 | Legal | Taipei |

（5 列）
<!-- /output -->

想找名字叫 `dept_name` 的部門，結果 5 列全部回傳：`"dept_name"` 被當成**欄位**，變成「欄位等於自己」，每一列都成立（PostgreSQL、SQL Server 也是這樣解讀）。如果雙引號裡的名字不是欄位，例如 `"Sales"`，SQLite 會退一步把它當字串，PostgreSQL 則報「欄位不存在」；MySQL 預設反而把雙引號當字串。行為各家不同，所以一律用單引號。

✅ 字串一律用單引號：

```sql
SELECT * FROM departments WHERE dept_name = 'Sales';
```

<!-- output -->
| dept_id | dept_name | location |
|---|---|---|
| 3 | Sales | Taichung |

（1 列）
<!-- /output -->

### 陷阱 3：以為 DISTINCT 只作用在一個欄位

❌ 想要「有哪些部門」，卻多選了 `name`：

```sql
SELECT DISTINCT dept_id, name FROM employees WHERE dept_id = 1;
```

<!-- output -->
| dept_id | name |
|---|---|
| 1 | Alice Chen |
| 1 | Bob Lin |
| 1 | Carol Wu |
| 1 | David Lee |

（4 列）
<!-- /output -->

`DISTINCT` 看的是整列 `(dept_id, name)`，每個人名字都不同，所以部門重複出現 4 次。

✅ 只選要去重的欄位：

```sql
SELECT DISTINCT dept_id FROM employees WHERE dept_id = 1;
```

<!-- output -->
| dept_id |
|---|
| 1 |

（1 列）
<!-- /output -->

### 陷阱 4：LIMIT 沒有搭配 ORDER BY

❌ 「薪水最高的 3 個人」只寫 `LIMIT`：

```sql
SELECT name, salary FROM employees LIMIT 3;
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Bob Lin | 120000 |
| Carol Wu | 120000 |

（3 列）
<!-- /output -->

沒有 `ORDER BY` 時，資料庫回傳的順序**沒有任何保證**（這裡剛好是插入順序），所以這不是「最高的 3 個人」。

✅ 先排序再取（第 3 名 Bob 和 Carol 同分，誰被取到要靠第二個排序欄位決定，見例 2 和練習題 4）：

```sql
SELECT name, salary FROM employees ORDER BY salary DESC LIMIT 3;
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Grace Liu | 125000 |
| Bob Lin | 120000 |

（3 列）
<!-- /output -->

---

## 面試追問鏈

**Q1：為什麼正式程式碼不建議寫 `SELECT *`？**

答：會多傳不需要的欄位（浪費 I/O 和網路）、表結構一改程式就可能壞掉（欄位順序或數量變了）、也讓資料庫比較難只靠索引就回答查詢。

- 追問：那什麼時候可以用？→ 互動式探索資料、或 `EXISTS (SELECT * ...)` 這種只關心「有沒有列」的子查詢。
- 追問：`COUNT(*)` 的 `*` 和 `SELECT *` 一樣嗎？→ 不一樣。`COUNT(*)` 是數「列數」，不會真的把所有欄位讀出來，也不受 `NULL` 影響（第 4 章）。

**Q2：`BETWEEN` 有包含邊界嗎？**

答：兩端都包含，`BETWEEN a AND b` 等於 `>= a AND <= b`。

- 追問：欄位是「日期 + 時間」時用 `BETWEEN '2020-01-01' AND '2020-12-31'` 有什麼問題？→ `'2020-12-31 15:00'` 比 `'2020-12-31'` 大，最後一天幾乎都會漏掉。改用半開區間：`>= '2020-01-01' AND < '2021-01-01'`。
- 追問：`BETWEEN 120000 AND 90000` 會怎樣？→ 不會報錯但回傳 0 列，因為等於 `>= 120000 AND <= 90000`，小的必須寫前面。

**Q3：`LIKE '%abc%'` 有什麼效能問題？**

答：開頭就是 `%` 時，一般的 B-tree 索引用不上，只能全表掃描。

- 追問：哪種寫法用得到索引？→ 前綴比對 `LIKE 'abc%'`，在資料庫的 collation 允許時可以用索引做範圍查詢。
- 追問：真的需要「包含某字」的搜尋怎麼辦？→ 用全文檢索（SQLite FTS5、PostgreSQL `tsvector`、MySQL `FULLTEXT`）或外部搜尋引擎。

**Q4：分頁怎麼寫？資料量很大時有什麼問題？**

答：`ORDER BY id LIMIT 20 OFFSET 40` 取第 3 頁。

- 追問：`OFFSET 1000000` 為什麼慢？→ 資料庫還是要先產生並丟掉前 100 萬列。
- 追問：怎麼改善？→ Keyset pagination：記住上一頁最後一筆的 id，下一頁用 `WHERE id > 上一頁最後的 id ORDER BY id LIMIT 20`，可以直接靠索引定位。

---

## 20 秒口答

先看面試官的問題，自己講一次、控制在 20 秒內，再對照下面的回答。

面試官：一個基本的 SELECT 查詢由哪幾個部分組成？

SELECT、FROM、WHERE 是查詢的骨架，FROM 選資料表，WHERE 篩選要留下的列，SELECT 決定要顯示哪些欄位。簡單說就是 WHERE 管列、SELECT 管欄。例如從員工表留下部門二的人，只顯示姓名和薪水。

面試官：AND 和 OR 混在一起用要注意什麼？

AND 的優先順序比 OR 高，所以兩個混在一起又沒加括號，很容易篩錯。我的習慣是混用時一律加括號，或改用 IN。例如工程部或資料部、而且薪水超過十萬，沒加括號的話工程部每個人都會被選進來。

面試官：IN、BETWEEN、LIKE 各在什麼時候用？

IN 是比對一串清單，BETWEEN 是範圍而且兩端都包含，LIKE 做模糊比對，百分比代表任意長度、底線代表剛好一個字。要注意 BETWEEN 用在含時間的欄位時，最後一天常會漏掉。所以我會改寫成大於等於起點、小於隔天。

面試官：DISTINCT 是對什麼去重？

DISTINCT 會去掉完全重複的列，看的是 SELECT 裡所有欄位的組合，不是單一欄位。所以只想知道有哪些部門，就只能選部門這一欄。如果選部門加姓名，每個人名字不同，部門還是會重複出現。

面試官：ORDER BY 多個欄位時怎麼排？DESC 作用在哪？

ORDER BY 決定結果的順序，預設由小到大，DESC 只作用在它前面那一個欄位。多欄排序是第一欄相同才比第二欄，這也是處理同分的方法。例如薪水由高到低、同薪水再依姓名排，結果才會穩定。

面試官：LIMIT 要注意什麼？怎麼做分頁？

LIMIT 只取前幾筆，搭配 OFFSET 跳過前面的列就能分頁。它一定要搭配 ORDER BY，因為沒有排序時資料庫不保證回傳順序。例如要取薪水最高的三個人，就要先依薪水由高到低排，再 LIMIT 三。

面試官：別名是什麼？可以用在 WHERE 嗎？

別名是幫欄位或資料表取暫時的名字，欄位別名會變成結果的欄名，表別名讓多表查詢更簡潔。標準 SQL 裡欄位別名能用在 ORDER BY，但不能用在 WHERE，因為 WHERE 比 SELECT 先執行。例如薪水乘十二取名年薪，就能拿來排序。

---

## 練習題

**1.** 列出所有位在 Taipei 的部門名稱。

<details>
<summary>答案</summary>

```sql
SELECT dept_name FROM departments WHERE location = 'Taipei';
```

<!-- output -->
| dept_name |
|---|
| Engineering |
| Data |
| Legal |

（3 列）
<!-- /output -->

</details>

**2.** 找出 2020 年內到職的員工姓名和到職日，依到職日由早到晚排序。

<details>
<summary>答案</summary>

```sql
SELECT name, hire_date
FROM employees
WHERE hire_date >= '2020-01-01' AND hire_date < '2021-01-01'
ORDER BY hire_date;
```

<!-- output -->
| name | hire_date |
|---|---|
| Carol Wu | 2020-01-10 |
| Grace Liu | 2020-06-01 |
| Lily Hsu | 2020-10-01 |

（3 列）
<!-- /output -->

用半開區間比 `BETWEEN '2020-01-01' AND '2020-12-31'` 安全：之後欄位如果改存日期時間也不會漏掉 12/31 當天。

</details>

**3.** 找出名字以 K 開頭，**或** email 裡包含 `lin` 的員工（列出 emp_id、name、email）。

<details>
<summary>答案</summary>

```sql
SELECT emp_id, name, email
FROM employees
WHERE name LIKE 'K%' OR email LIKE '%lin%'
ORDER BY emp_id;
```

<!-- output -->
| emp_id | name | email |
|---|---|---|
| 2 | Bob Lin | bob.lin@corp.com |
| 10 | Kevin Yang | kevin.yang@corp.com |
| 13 | Kevin Yang | kevin.yang@corp.com |

（3 列）
<!-- /output -->

</details>

**4.** 列出薪水最高的 3 位員工（姓名、薪水），薪水相同時依姓名排序。看完結果想一想：這個答案「公平」嗎？

<details>
<summary>答案</summary>

```sql
SELECT name, salary
FROM employees
ORDER BY salary DESC, name
LIMIT 3;
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Grace Liu | 125000 |
| Bob Lin | 120000 |

（3 列）
<!-- /output -->

Carol 和 Bob 同樣是 120000，但 `LIMIT 3` 硬切成 3 列，Carol 只因為名字排在後面就被切掉。題目如果是「薪水排名前 3 的人（同分都要列）」，要用第 7 章的 `DENSE_RANK()` 或第 8 章的寫法。面試時遇到「前 N 名」先問清楚同分怎麼處理。

</details>

**5.** 列出「不在 Engineering（1）也不在 Sales（3）」的員工姓名和部門 id。先寫寫看，再檢查 Mike（沒有部門）有沒有出現，他應該出現嗎？

<details>
<summary>答案</summary>

直覺寫法：

```sql
SELECT name, dept_id FROM employees WHERE dept_id NOT IN (1, 3);
```

<!-- output -->
| name | dept_id |
|---|---|
| Frank Huang | 2 |
| Grace Liu | 2 |
| Henry Tsai | 2 |
| Lily Hsu | 4 |

（4 列）
<!-- /output -->

Mike 的 `dept_id` 是 `NULL`，`NULL NOT IN (1, 3)` 的結果是「未知」而不是「成立」，所以他被排除了。如果「沒有部門」也算「不在這兩個部門」，要明確加上：

```sql
SELECT name, dept_id
FROM employees
WHERE dept_id NOT IN (1, 3) OR dept_id IS NULL;
```

<!-- output -->
| name | dept_id |
|---|---|
| Frank Huang | 2 |
| Grace Liu | 2 |
| Henry Tsai | 2 |
| Lily Hsu | 4 |
| Mike Kuo | NULL |

（5 列）
<!-- /output -->

這是第 4 章 NULL 三值邏輯的預告。

</details>

---

[回目錄](../README.md) · [下一章：聚合與分組 →](02-aggregation-grouping.md)
