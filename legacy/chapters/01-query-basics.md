# 第 1 章 查詢基礎【必考】

> **一句話重點**：`SELECT` 決定要哪些**欄**、`FROM` 決定從哪張**表**、`WHERE` 決定留下哪些**列**；`ORDER BY` 和 `LIMIT` 最後才決定怎麼排、拿幾筆。本章只用到 `employees` 和 `departments`，資料內容見 [README 的練習資料庫](../README.md#練習資料庫)。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 1.1 | [SELECT / FROM / WHERE](#11-select--from--where必考) | 【必考】 | `WHERE` 管列、`SELECT` 管欄 |
| 1.2 | [AND / OR 的優先順序](#12-and--or-的優先順序必考) | 【必考】 | `AND` 比 `OR` 先算；混用時加括號或改用 `IN` |
| 1.3 | [IN / BETWEEN / LIKE](#13-in--between--like必考) | 【必考】 | `IN` 比對清單；`BETWEEN` 兩端都包含；`LIKE` 的 `%` 是任意長度、`_` 是一個字元 |
| 1.4 | [DISTINCT](#14-distinct必考) | 【必考】 | 去掉整列都重複的結果，看的是所有選取欄位的組合 |
| 1.5 | [ORDER BY](#15-order-by必考) | 【必考】 | `DESC` 只作用在前一個欄位；同分要加第二個排序欄位才穩定 |
| 1.6 | [LIMIT / OFFSET](#16-limit--offset必考) | 【必考】 | 一定要搭配 `ORDER BY`；同分會被硬切 |
| 1.7 | [欄位與資料表別名](#17-欄位與資料表別名常考) | 【常考】 | `AS` 取暫時的名字；標準 SQL 的 `WHERE` 不能用欄位別名 |

---

## 1.1 SELECT / FROM / WHERE【必考】

### 題目

列出 Data 部門（`dept_id = 2`）員工的姓名和薪水。

### 解法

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

<details>
<summary>說明</summary>

```text
SELECT 欄位1, 欄位2          -- 要哪些欄（* 代表全部）
FROM 資料表                  -- 從哪張表
WHERE 條件                   -- 只留下符合條件的列
ORDER BY 欄位 [ASC | DESC]   -- 排序，預設 ASC（小到大）
LIMIT n [OFFSET m];          -- 跳過 m 列後取 n 列
```

Henry 的薪水是 `NULL`（還沒設定），[第 4 章](04-null.md)會專門處理。

</details>

<details>
<summary>常見錯誤</summary>

**字串用了雙引號**

標準 SQL 裡，**單引號是字串、雙引號是識別字**（欄名、表名）。想找名字叫 `dept_name` 的部門：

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

5 列全部回傳：`"dept_name"` 被當成**欄位**，變成「欄位等於自己」，每一列都成立（PostgreSQL、SQL Server 也是這樣解讀）。如果雙引號裡的名字不是欄位，例如 `"Sales"`，SQLite 會退一步把它當字串，PostgreSQL 則報「欄位不存在」；MySQL 預設反而把雙引號當字串。行為各家不同，所以字串一律用單引號：`WHERE dept_name = 'Sales'`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：一個基本的 SELECT 查詢由哪幾個部分組成？**

SELECT、FROM、WHERE 是查詢的骨架，FROM 選資料表，WHERE 篩選要留下的列，SELECT 決定要顯示哪些欄位。簡單說就是 WHERE 管列、SELECT 管欄。例如從員工表留下部門二的人，只顯示姓名和薪水。

- 追問：為什麼正式程式碼不建議寫 `SELECT *`？→ 會多傳不需要的欄位（浪費 I/O 和網路）、表結構一改程式就可能壞掉（欄位順序或數量變了）、也讓資料庫比較難只靠索引就回答查詢。互動式探索資料、或 `EXISTS (SELECT * ...)` 這種只關心「有沒有列」的子查詢才適合用。
- 追問：`COUNT(*)` 的 `*` 和 `SELECT *` 一樣嗎？→ 不一樣。`COUNT(*)` 是數「列數」，不會真的把所有欄位讀出來，也不受 `NULL` 影響（[第 4 章](04-null.md)）。

</details>

---

## 1.2 AND / OR 的優先順序【必考】

### 題目

找出 Engineering（1）或 Data（2）部門裡，薪水超過 10 萬的人。

### 解法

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

<details>
<summary>說明</summary>

| 運算子 | 意思 | 運算子 | 意思 |
|---|---|---|---|
| `=` | 等於 | `<>` 或 `!=` | 不等於（`<>` 是標準寫法） |
| `>` / `>=` | 大於 / 大於等於 | `<` / `<=` | 小於 / 小於等於 |
| `AND` | 兩邊都成立 | `OR` | 任一邊成立 |
| `NOT` | 反轉條件 | 優先順序 | `NOT` > `AND` > `OR` |

`AND` 比 `OR` 先算，所以 `OR` 和 `AND` 混用時要加括號：`(dept_id = 1 OR dept_id = 2) AND salary > 100000`。改用 `IN` 就不用擔心括號。

</details>

<details>
<summary>常見錯誤</summary>

**沒加括號**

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

</details>

<details>
<summary>口答與追問</summary>

**面試官：AND 和 OR 混在一起用要注意什麼？**

AND 的優先順序比 OR 高，所以兩個混在一起又沒加括號，很容易篩錯。我的習慣是混用時一律加括號，或改用 IN。例如工程部或資料部、而且薪水超過十萬，沒加括號的話工程部每個人都會被選進來。

</details>

---

## 1.3 IN / BETWEEN / LIKE【必考】

### 題目

分別找出：Data 或 HR 部門（`dept_id` 是 2 或 4）的員工；薪水在 9 萬到 12 萬之間（含）的員工；名字第二個字母是 `o` 的員工。

### 解法

**IN**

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

**BETWEEN**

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

**LIKE**

```sql
SELECT name FROM employees WHERE name LIKE '_o%';
```

<!-- output -->
| name |
|---|
| Bob Lin |

（1 列）
<!-- /output -->

<details>
<summary>說明</summary>

| 寫法 | 等同於 | 重點 |
|---|---|---|
| `dept_id IN (2, 4)` | `dept_id = 2 OR dept_id = 4` | 清單比對，比一串 `OR` 好讀 |
| `salary BETWEEN 90000 AND 120000` | `salary >= 90000 AND salary <= 120000` | **兩端都包含**（90000 的 Ivy、Jack 和 120000 的 Bob、Carol 都在）；小的要寫前面，寫反不會報錯，只會回傳 0 列 |
| `name LIKE '_o%'` | — | `%` = 任意長度字元（含 0 個），`_` = 剛好一個字元 |

- 欄位是「日期 + 時間」時，`BETWEEN '2020-01-01' AND '2020-12-31'` 會漏掉最後一天：`'2020-12-31 15:00'` 比 `'2020-12-31'` 大。改用半開區間 `>= '2020-01-01' AND < '2021-01-01'`（練習 2）。
- SQLite 的 `LIKE` 對英文字母**不分大小寫**，`'k%'` 也找得到 Kevin；PostgreSQL 分大小寫（要用 `ILIKE`），MySQL、SQL Server 看 collation，見 [dialects.md](../dialects.md#5-大小寫)。要跨資料庫都不分大小寫，先統一大小寫再比：`LOWER(name) LIKE '%a%'`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：IN、BETWEEN、LIKE 各在什麼時候用？**

IN 是比對一串清單，BETWEEN 是範圍而且兩端都包含，LIKE 做模糊比對，百分比代表任意長度、底線代表剛好一個字。要注意 BETWEEN 用在含時間的欄位時，最後一天常會漏掉。所以我會改寫成大於等於起點、小於隔天。

- 追問：`LIKE '%abc%'` 有什麼效能問題？→ 開頭就是 `%` 時，一般的 B-tree 索引用不上，只能全表掃描；`LOWER(name)` 也一樣會讓索引失效。前綴比對 `LIKE 'abc%'` 在 collation 允許時可以用索引做範圍查詢。
- 追問：真的需要「包含某字」的搜尋怎麼辦？→ 用全文檢索（SQLite FTS5、PostgreSQL `tsvector`、MySQL `FULLTEXT`）或外部搜尋引擎。
- 追問：要找名字裡真的有底線 `_` 的資料怎麼辦？→ `_` 是萬用字元，要用 `ESCAPE`，例如 `LIKE '%\_%' ESCAPE '\'`。

</details>

---

## 1.4 DISTINCT【必考】

### 題目

列出員工表裡出現過哪些部門 id。

### 解法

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

<details>
<summary>說明</summary>

`DISTINCT` 去掉**整列**都重複的結果，看的是 `SELECT` 裡所有欄位的組合。`NULL` 在這裡被視為同一個值，所以只會留下一個 `NULL`（Mike 沒有部門）。

</details>

<details>
<summary>常見錯誤</summary>

**以為 `DISTINCT` 只作用在一個欄位**

想要「有哪些部門」，卻多選了 `name`：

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

`DISTINCT` 看的是整列 `(dept_id, name)`，每個人名字都不同，所以部門重複出現 4 次。要去重的欄位才放進 `SELECT`。

</details>

<details>
<summary>口答與追問</summary>

**面試官：DISTINCT 是對什麼去重？**

DISTINCT 會去掉完全重複的列，看的是 SELECT 裡所有欄位的組合，不是單一欄位。所以只想知道有哪些部門，就只能選部門這一欄。如果選部門加姓名，每個人名字不同，部門還是會重複出現。

</details>

---

## 1.5 ORDER BY【必考】

### 題目

列出所有員工的姓名、部門 id、薪水，先依部門由小到大，同部門再依薪水由高到低。

### 解法

```sql
SELECT name, dept_id, salary
FROM employees
ORDER BY dept_id, salary DESC;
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

<details>
<summary>說明</summary>

- `DESC` 只作用在它前面那一個欄位，`dept_id` 仍然是預設的 `ASC`。
- 多欄排序是第一欄相同才比第二欄。只依薪水排序時，同為 120000 的 Bob 和 Carol 誰先誰後沒有保證，加上第二個排序欄位（例如 `name`）結果才穩定。
- SQLite 把 `NULL` 當成最小值，所以 `ASC` 時 Mike 的 `NULL` 排最前面；各資料庫不同，見 [dialects.md](../dialects.md#7-null-在排序中的位置)。

</details>

<details>
<summary>口答與追問</summary>

**面試官：ORDER BY 多個欄位時怎麼排？DESC 作用在哪？**

ORDER BY 決定結果的順序，預設由小到大，DESC 只作用在它前面那一個欄位。多欄排序是第一欄相同才比第二欄，這也是處理同分的方法。例如薪水由高到低、同薪水再依姓名排，結果才會穩定。

</details>

---

## 1.6 LIMIT / OFFSET【必考】

### 題目

列出薪水最高的 3 位員工（姓名、薪水），薪水相同時依姓名排序；再依 `emp_id` 排序，每頁 4 筆，取出第 2 頁的員工。

### 解法

**前 3 名**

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

**分頁**

```sql
SELECT emp_id, name
FROM employees
ORDER BY emp_id
LIMIT 4 OFFSET 4;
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

<details>
<summary>先問清楚</summary>

「前 3 名」遇到同分怎麼算？Carol 和 Bob 同樣是 120000，`LIMIT 3` 硬切成 3 列，Carol 只因為名字排在後面就被切掉。題目如果是「名次前 3 的人（同分都要列）」，要用[第 7 章](07-window-functions.md)的 `RANK()` / `DENSE_RANK()`。

</details>

<details>
<summary>說明</summary>

- `LIMIT n OFFSET m`：跳過前 m 列，取接下來的 n 列。第 k 頁是 `OFFSET (k - 1) × 每頁筆數`。
- SQL Server 沒有 `LIMIT`，要用 `TOP` 或 `OFFSET ... FETCH`，見 [dialects.md](../dialects.md#1-取前-n-筆分頁同分)。

</details>

<details>
<summary>常見錯誤</summary>

**`LIMIT` 沒有搭配 `ORDER BY`**

「薪水最高的 3 個人」只寫 `LIMIT`：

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

</details>

<details>
<summary>口答與追問</summary>

**面試官：LIMIT 要注意什麼？怎麼做分頁？**

LIMIT 只取前幾筆，搭配 OFFSET 跳過前面的列就能分頁。它一定要搭配 ORDER BY，因為沒有排序時資料庫不保證回傳順序。例如要取薪水最高的三個人，就要先依薪水由高到低排，再 LIMIT 三。

- 追問：`OFFSET 1000000` 為什麼慢？→ 資料庫還是要先產生並丟掉前 100 萬列。
- 追問：怎麼改善？→ Keyset pagination：記住上一頁最後一筆的 id，下一頁用 `WHERE id > 上一頁最後的 id ORDER BY id LIMIT 20`，可以直接靠索引定位。

</details>

---

## 1.7 欄位與資料表別名【常考】

### 題目

列出 Sales 部門（`dept_id = 3`）員工的姓名和薪水乘以 12 的值，欄名分別取為 `employee_name`、`annual_salary`。

### 解法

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

<details>
<summary>說明</summary>

- 欄位別名：`AS` 後面的名字會變成結果的欄名，`AS` 可以省略。
- 資料表別名：`FROM employees AS e` 之後用 `e.name` 指定欄位；JOIN 多張表時必用（[第 3 章](03-join.md)）。
- 別名能用在 `ORDER BY`，但**標準 SQL 不能用在 `WHERE`**，原因是執行順序（[第 2 章](02-aggregation-grouping.md)）。

</details>

<details>
<summary>口答與追問</summary>

**面試官：別名是什麼？可以用在 WHERE 嗎？**

別名是幫欄位或資料表取暫時的名字，欄位別名會變成結果的欄名，表別名讓多表查詢更簡潔。標準 SQL 裡欄位別名能用在 ORDER BY，但不能用在 WHERE，因為 WHERE 比 SELECT 先執行。例如薪水乘十二取名年薪，就能拿來排序。

</details>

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

用半開區間比 `BETWEEN '2020-01-01' AND '2020-12-31'` 安全：之後欄位如果改存日期時間也不會漏掉 12/31 當天。日期存成 `'YYYY-MM-DD'` 字串時，字串比較的順序剛好等於日期順序，所以可以直接用 `>=`、`<` 比。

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

**4.** 列出 2020 年（含）以後到職、薪水在 9 萬到 12 萬之間（含）的員工姓名、薪水、到職日，薪水高到低，同薪水依姓名排序。

<details>
<summary>答案</summary>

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

`BETWEEN` 兩端都包含，120000 的 Carol 和 90000 的 Jack 都要出現；`DESC` 只作用在 `salary`。

</details>

**5.** 列出「不在 Engineering（1）也不在 Sales（3）」的員工姓名和部門 id。先寫寫看，再檢查 Mike（沒有部門）有沒有出現：Mike 應該出現嗎？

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

Mike 的 `dept_id` 是 `NULL`，`NULL NOT IN (1, 3)` 的結果是「未知」而不是「成立」，所以被排除了。如果「沒有部門」也算「不在這兩個部門」，要明確加上：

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

這是[第 4 章](04-null.md) NULL 三值邏輯的預告。

</details>

---

[回目錄](../README.md) · [下一章：聚合與分組 →](02-aggregation-grouping.md)
