# 第 9 章 觀念口答題【常考】

> **一句話重點**：觀念題考的是「為什麼」：每個名詞都準備一句定義、一個「為什麼需要它／代價是什麼」、一個例子。每題直接看得到口答和示範；能在 SQLite 示範的都實際跑過。隔離等級和 Materialized View 是【加分】，放在 9.4、9.6 的追問裡。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 9.1 | [主鍵與外鍵](#91-主鍵與外鍵常考) | 【常考】 | 主鍵唯一識別每一列；外鍵保證參照的資料存在，SQLite 預設不檢查 |
| 9.2 | [索引是什麼、代價是什麼](#92-索引是什麼代價是什麼常考) | 【常考】 | 排好序的副本，讀快寫慢；欄位套函式、複合索引沒從最左邊用就失效 |
| 9.3 | [正規化的目的](#93-正規化的目的常考) | 【常考】 | 每個事實只存一份；代價是要 JOIN |
| 9.4 | [交易與 ACID](#94-交易與-acid常考) | 【常考】 | 全部成功或全部不算；原子性、一致性、隔離性、持久性 |
| 9.5 | [DELETE / TRUNCATE / DROP](#95-delete--truncate--drop常考) | 【常考】 | 刪列、清空、連表一起刪；`TRUNCATE` 能不能 `ROLLBACK` 看資料庫 |
| 9.6 | [View](#96-view常考) | 【常考】 | 存起來的查詢，不存資料 |
| 9.7 | [DDL / DML](#97-ddl--dml常考) | 【常考】 | DDL 改結構、DML 改資料 |
| 9.8 | [SQL vs NoSQL](#98-sql-vs-nosql常考) | 【常考】 | 關聯多、要強一致選 SQL；結構多變、量大、要水平擴展考慮 NoSQL |

---

## 9.1 主鍵與外鍵【常考】

### 題目

面試官：主鍵和外鍵是什麼？

### 口答

主鍵是唯一識別每一列的欄位，不能重複也不能是 NULL；外鍵指向另一張表的主鍵。目的是保證資料完整，外鍵讓資料庫拒絕參照不存在的資料。例如員工的部門編號是外鍵，就不能把員工分到不存在的部門。

### 示範

**主鍵重複會被拒絕**

<!-- verify: error -->
```sql
INSERT INTO employees (emp_id, name, email, hire_date)
VALUES (1, 'Someone', 'someone@corp.com', '2025-01-01');
```

<!-- output -->
```text
Error: UNIQUE constraint failed: employees.emp_id
```
<!-- /output -->

**SQLite 的外鍵預設不檢查：`dept_id = 42` 的部門不存在，卻插入成功**

```sql
INSERT INTO employees (emp_id, name, email, dept_id, hire_date)
VALUES (14, 'Nora Lai', 'nora.lai@corp.com', 42, '2025-01-01');

SELECT emp_id, name, dept_id FROM employees WHERE emp_id = 14;
```

<!-- output -->
| emp_id | name | dept_id |
|---|---|---|
| 14 | Nora Lai | 42 |

（1 列）
<!-- /output -->

**打開外鍵檢查之後就會被拒絕**

<!-- verify: error -->
```sql
PRAGMA foreign_keys = ON;

INSERT INTO employees (emp_id, name, email, dept_id, hire_date)
VALUES (14, 'Nora Lai', 'nora.lai@corp.com', 42, '2025-01-01');
```

<!-- output -->
```text
Error: FOREIGN KEY constraint failed
```
<!-- /output -->

<details>
<summary>說明</summary>

| | 主鍵（Primary Key） | 外鍵（Foreign Key） |
|---|---|---|
| 作用 | 唯一識別表中的每一列 | 指向另一張表的主鍵，保證「參照的東西真的存在」 |
| 規則 | 不能重複、不能是 `NULL`；一張表只有一個（可以由多個欄位組成） | 值必須存在於被參照的表，或是 `NULL` |
| 這份資料 | `employees.emp_id`、`departments.dept_id` | `employees.dept_id → departments.dept_id`、`employees.manager_id → employees.emp_id` |

表結構可以用 `PRAGMA table_info(表)`、`PRAGMA foreign_key_list(表)` 查（練習 1）。`PRAGMA` 是 SQLite 專用的指令；其他資料庫用 `information_schema` 或各自的系統表查結構。

</details>

<details>
<summary>常見錯誤</summary>

**以為宣告了外鍵就一定會檢查**

SQLite 為了相容舊版，外鍵檢查**預設是關閉的**（見示範）。用 SQLite 做專案時，每次建立連線都要先執行 `PRAGMA foreign_keys = ON`。其他資料庫雖然預設會檢查，也有 MySQL 的 `foreign_key_checks` 這類可以關掉的設定，匯入資料時常被暫時關閉。

</details>

<details>
<summary>追問</summary>

- 追問：主鍵用自然鍵（例如 email）還是代理鍵（例如自動遞增的 id）？→ 通常用代理鍵：自然鍵可能會變（email 會改）、可能很長；自然鍵另外加 `UNIQUE` 約束。
- 追問：刪除被外鍵參照的資料會怎樣？→ 預設拒絕刪除（練習 5）；可以設定 `ON DELETE CASCADE`（一起刪）或 `ON DELETE SET NULL`（子表欄位設成 `NULL`）。
- 追問：外鍵有什麼代價？→ 每次寫入都要檢查，大量匯入時比較慢；有些系統為了效能或分散式架構不用資料庫外鍵，改在應用程式檢查。

</details>

---

## 9.2 索引是什麼、代價是什麼【常考】

### 題目

面試官：索引是什麼？有什麼代價？

### 口答

索引是另外存一份排序好的欄位值和指回原資料的位置，通常是 B tree，查詢就不用掃整張表。代價是佔空間，而且每次寫入都要更新索引，寫入會變慢。例如幫部門編號建索引，執行計畫就從全表掃描變成索引搜尋。

### 示範

**建索引前是 `SCAN`，建索引後是 `SEARCH ... USING INDEX`**

```sql
EXPLAIN QUERY PLAN SELECT name FROM employees WHERE dept_id = 2;

CREATE INDEX idx_employees_dept ON employees (dept_id);

EXPLAIN QUERY PLAN SELECT name FROM employees WHERE dept_id = 2;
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
| 3 | 0 | 61 | SEARCH employees USING INDEX idx_employees_dept (dept_id=?) |

（1 列）
<!-- /output -->

<details>
<summary>說明</summary>

索引像書最後面的「索引頁」：另外存一份**排好序的欄位值 + 指回原資料的位置**（通常是 B-tree），查詢時不用從頭翻到尾。`EXPLAIN QUERY PLAN` 看資料庫打算怎麼執行，只要看 `detail` 欄，其他是內部編號。

| 好處 | 代價 |
|---|---|
| `WHERE`、`JOIN`、`ORDER BY` 的欄位查得快 | 多佔儲存空間 |
| 可以保證唯一（`UNIQUE` 索引） | 每次 `INSERT` / `UPDATE` / `DELETE` 都要同步更新索引，**寫入變慢** |
| | 資料少、或欄位值重複很多（例如性別）時幫助不大，最佳化器可能根本不用 |

</details>

<details>
<summary>常見錯誤</summary>

**在有索引的欄位上套函式**

想找 2020 年到職的人，`hire_date` 上有索引：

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

第一個是 `SCAN`：索引排序的是 `hire_date` 本身，不是 `strftime('%Y', hire_date)` 的結果，資料庫只能每一列都算一次再比。改寫成直接比較欄位的範圍條件（第二個）就是 `SEARCH ... USING INDEX`。同理，`LIKE '%abc'`、`LOWER(email) = ...`、隱含的型別轉換也會讓一般索引用不上。

**複合索引沒從最左邊的欄位開始用**

```sql
CREATE INDEX idx_dept_salary ON employees (dept_id, salary);

EXPLAIN QUERY PLAN SELECT name FROM employees WHERE salary > 100000;

EXPLAIN QUERY PLAN SELECT name FROM employees WHERE dept_id = 1 AND salary > 100000;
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
| 3 | 0 | 50 | SEARCH employees USING INDEX idx_dept_salary (dept_id=? AND salary>?) |

（1 列）
<!-- /output -->

只有 `salary` 的條件是 `SCAN`；有 `dept_id` 時才是 `SEARCH`。索引是先依 `dept_id` 排、同部門內再依 `salary` 排，像電話簿「先依姓、再依名」：沒有 `dept_id` 就像只知道名字去查依姓氏排列的電話簿。

</details>

<details>
<summary>追問</summary>

- 追問：複合索引的欄位順序怎麼決定？→ 等值條件的欄位放前面、範圍條件放後面；最常單獨查詢的欄位放最左邊。
- 追問：一定要用函式查詢怎麼辦？→ 有些資料庫支援函式索引（expression index），直接對運算式建索引。
- 追問：其他資料庫怎麼看執行計畫？→ PostgreSQL / MySQL 用 `EXPLAIN`。

</details>

---

## 9.3 正規化的目的【常考】

### 題目

面試官：什麼是正規化？在這份練習資料庫裡，哪裡體現了正規化？

### 口答

正規化是把資料拆到不同的表，讓每個事實只存一份，避免重複資料造成不一致。代價是查詢要 JOIN，所以讀多寫少的報表有時會刻意反正規化。例如部門名稱只存在部門表，改名時改一列就好，不用改每個員工。

### 示範

**部門名稱和地點只存一次，被很多員工參照**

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

<details>
<summary>說明</summary>

- Sales 被 4 列員工資料參照，但 `'Sales'` 和 `'Taichung'` 只存了一次：Sales 改名或搬到別的城市，只要改 `departments` 的一列。
- 如果把 `dept_name` 直接存進每個員工的列，Sales 改名時就要更新 4 列，漏改一列資料就互相矛盾（更新異常）；也可能為了新增一個還沒有員工的部門而不知道要放在哪裡（新增異常）。
- 反過來說，`employees` 裡兩筆一模一樣的 Kevin Yang，正是**沒有約束**造成的重複（[8.3](08-classic-problems.md#83-找出重複的資料必考)）。
- 代價是查詢時要 JOIN，所以報表、資料倉儲這種「讀多寫少」的場景常會刻意**反正規化**，用冗餘換查詢速度，但要有機制保持資料同步。

</details>

---

## 9.4 交易與 ACID【常考】

### 題目

面試官：交易和 ACID 是什麼？例如把 Bob 的薪水調降 5000、Carol 調升 5000，兩個更新必須同時成功或同時失敗。

### 口答

交易是把多個操作綁成一個單位，全部成功或全部不算。ACID 是原子性、一致性、隔離性、持久性，保證不會做一半、前後都符合規則、交易互不干擾、提交後不遺失。例如轉帳的扣款和入帳在同一個交易，中途失敗就整個回復。

### 示範

**兩個更新放在同一個交易裡**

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

<details>
<summary>說明</summary>

任何一步失敗就 `ROLLBACK`，兩個更新都不生效；`ROLLBACK` 之後一切回到原狀（練習 3）。

| | 意思 | 用這個例子來說 |
|---|---|---|
| **A**tomicity 原子性 | 全部成功或全部失敗，不會只做一半 | 扣 Bob 和加 Carol 一定一起發生 |
| **C**onsistency 一致性 | 交易前後都滿足所有規則（約束、外鍵） | 兩人的薪資總和不變 |
| **I**solation 隔離性 | 同時進行的交易互不干擾 | 別人不會讀到只改了一半的狀態 |
| **D**urability 持久性 | `COMMIT` 之後就算當機也不會遺失 | 顯示調整成功，重開機後還在 |

</details>

<details>
<summary>常見錯誤</summary>

**`UPDATE` / `DELETE` 忘了 `WHERE`**

想把 Henry 的薪水設成 80000：

```sql
UPDATE employees SET salary = 80000;
SELECT COUNT(*) AS rows_with_80000 FROM employees WHERE salary = 80000;
```

<!-- output -->
| rows_with_80000 |
|---|
| 13 |

（1 列）
<!-- /output -->

13 個人全部變成 80000。先用 `SELECT` 加同一個 `WHERE`（`WHERE emp_id = 7`）確認影響範圍，再改；重要的修改放在交易裡，確認結果再 `COMMIT`。

</details>

<details>
<summary>追問</summary>

- 追問：隔離性有哪些等級？→ 由寬到嚴：Read Uncommitted、Read Committed、Repeatable Read、Serializable。越嚴格越不會讀到別人改到一半的資料，但同時能跑的交易越少。
- 追問：各等級分別防止什麼？→ Read Committed 防止髒讀（讀到別人還沒 `COMMIT` 的資料）；Repeatable Read 再防止不可重複讀（同一交易讀兩次結果不同）；Serializable 再防止幻讀（再查一次多出新的列）。
- 追問：預設是哪一個？→ 看資料庫：PostgreSQL 和 SQL Server 是 Read Committed、MySQL InnoDB 是 Repeatable Read、SQLite 是 Serializable。
- 追問：應用程式裡怎麼寫？→ 例如 Python `sqlite3` 的 `with conn:`，區塊成功就 commit、發生例外就 rollback（[第 10 章](10-sql-for-ai-engineers.md)）。

</details>

---

## 9.5 DELETE / TRUNCATE / DROP【常考】

### 題目

面試官：`DELETE`、`TRUNCATE`、`DROP` 差在哪？哪些能 `ROLLBACK`？

### 口答

DELETE 逐列刪除，可以加 WHERE，也能回復；TRUNCATE 一次清空整張表，比較快，但不能加條件；DROP 連表的結構一起刪掉。TRUNCATE 能不能回復看資料庫，MySQL 不行，PostgreSQL 可以。例如清掉測試資料但保留表，就用 TRUNCATE。

### 示範

**`DELETE` 有 `WHERE` 刪部分，沒有 `WHERE` 刪全部，但表還在**

```sql
DELETE FROM projects WHERE budget < 200000;
SELECT COUNT(*) AS remaining FROM projects;
DELETE FROM projects;
SELECT COUNT(*) AS remaining FROM projects;
```

<!-- output -->
第 1 個查詢的結果：

| remaining |
|---|
| 4 |

（1 列）

第 2 個查詢的結果：

| remaining |
|---|
| 0 |

（1 列）
<!-- /output -->

**SQLite 沒有 `TRUNCATE`**

<!-- verify: error -->
```sql
TRUNCATE TABLE projects;
```

<!-- output -->
```text
Error: near "TRUNCATE": syntax error
```
<!-- /output -->

**`DROP` 之後表本身就不存在了**

<!-- verify: error -->
```sql
DROP TABLE projects;
SELECT COUNT(*) FROM projects;
```

<!-- output -->
```text
Error: no such table: projects
```
<!-- /output -->

**SQLite 的 `DROP` 在交易裡也可以 `ROLLBACK`**

```sql
BEGIN;
DROP TABLE projects;
ROLLBACK;
SELECT COUNT(*) AS projects_after_rollback FROM projects;
```

<!-- output -->
| projects_after_rollback |
|---|
| 5 |

（1 列）
<!-- /output -->

<details>
<summary>說明</summary>

| | `DELETE` | `TRUNCATE` | `DROP` |
|---|---|---|---|
| 刪什麼 | 符合 `WHERE` 的列 | 全部的列 | 整張表：資料、結構、索引都沒了 |
| 能加 `WHERE` | ✅ | ❌ | ❌ |
| 類別 | DML | 通常歸 DDL | DDL |
| 速度 | 逐列刪除、逐列記錄，慢 | 快 | 快 |
| 觸發 `ON DELETE` trigger | 會 | 不會（MySQL、PostgreSQL、SQL Server） | — |
| 自動編號 | 不重置 | MySQL、SQL Server 重置；PostgreSQL 預設不重置，要加 `RESTART IDENTITY` | — |
| 能 `ROLLBACK` | 可以 | PostgreSQL、SQL Server 可以；MySQL 不行（會隱含 `COMMIT`） | 看資料庫：SQLite 可以，MySQL 的 DDL 會隱含 `COMMIT` 所以不行 |
| SQLite | 支援 | **沒有這個指令** | 支援 |

在 SQLite 清空整張表用 `DELETE FROM 表`；SQLite 對「沒有 `WHERE` 的 `DELETE`」有特別的最佳化，不會逐列刪除。

</details>

<details>
<summary>追問</summary>

- 追問：為什麼 `TRUNCATE` 比較快？→ 它不逐列刪除、不逐列記錄、也不觸發 `ON DELETE` trigger，而是直接釋放整張表的資料空間。
- 追問：不小心 `DROP` 了怎麼辦？→ 靠備份還原；所以正式環境的危險操作要有權限控管和審核。

</details>

---

## 9.6 View【常考】

### 題目

面試官：View 是什麼？有什麼好處？

### 口答

View 是存起來的查詢，用起來像表，但本身不存資料，每次查詢才執行。好處是簡化複雜查詢、統一商業邏輯，還能只開放 View 來控管權限。例如把各部門人數和平均薪水寫成 View，大家直接查它，不用每次寫 JOIN。

### 示範

**把部門統計存成 View**

```sql
CREATE VIEW dept_summary AS
SELECT d.dept_name,
       COUNT(e.emp_id)         AS headcount,
       ROUND(AVG(e.salary), 2) AS avg_salary
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name;

SELECT * FROM dept_summary WHERE headcount > 0;
```

<!-- output -->
| dept_name | headcount | avg_salary |
|---|---|---|
| Engineering | 4 | 121250.0 |
| Data | 3 | 117500.0 |
| Sales | 4 | 80000.0 |
| HR | 1 | 75000.0 |

（4 列）
<!-- /output -->

**View 不存資料：底層的表一改，查到的結果就跟著變**

```sql
CREATE VIEW dept_summary AS
SELECT d.dept_name, ROUND(AVG(e.salary), 2) AS avg_salary
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name;

UPDATE employees SET salary = salary + 5000 WHERE dept_id = 4;

SELECT * FROM dept_summary WHERE dept_name = 'HR';
```

<!-- output -->
| dept_name | avg_salary |
|---|---|
| HR | 80000.0 |

（1 列）
<!-- /output -->

<details>
<summary>說明</summary>

| 用途 | 說明 |
|---|---|
| 簡化 | 把複雜的 JOIN / 聚合包起來，使用的人只要 `SELECT * FROM view` |
| 權限 | 只開放 View 給某些人，隱藏敏感欄位（例如薪水） |
| 一致 | 「活躍用戶」之類的定義只寫一次，大家用同一份 |

</details>

<details>
<summary>追問</summary>

- 追問：View 很慢怎麼辦？→ Materialized View（PostgreSQL 等支援）：把結果實際存起來，查詢快，但資料不是即時的，要定期 `REFRESH`。

</details>

---

## 9.7 DDL / DML【常考】

### 題目

面試官：DDL 和 DML 差在哪？

### 口答

DDL 是定義結構的語言，像 CREATE、ALTER、DROP；DML 是操作資料的語言，像 INSERT、UPDATE、DELETE 和 SELECT。差別在一個改表的長相，一個改表裡的內容。例如幫員工表加一個職稱欄位是 DDL，把主管們的職稱填上去是 DML。

### 示範

**DDL 改結構、DML 改資料**

```sql
ALTER TABLE employees ADD COLUMN title TEXT;                      -- DDL

UPDATE employees SET title = 'Manager'                            -- DML
WHERE emp_id IN (SELECT manager_id FROM employees WHERE manager_id IS NOT NULL);

SELECT name, title FROM employees WHERE title IS NOT NULL;
```

<!-- output -->
| name | title |
|---|---|
| Alice Chen | Manager |
| Bob Lin | Manager |
| Frank Huang | Manager |
| Ivy Chang | Manager |

（4 列）
<!-- /output -->

<details>
<summary>說明</summary>

| 類別 | 全名 | 做什麼 | 指令 |
|---|---|---|---|
| DDL | Data Definition Language | 定義**結構** | `CREATE`、`ALTER`、`DROP`、`TRUNCATE` |
| DML | Data Manipulation Language | 操作**資料** | `INSERT`、`UPDATE`、`DELETE`、`SELECT`（有時另稱 DQL） |
| DCL | Data Control Language | 權限 | `GRANT`、`REVOKE` |
| TCL | Transaction Control Language | 交易 | `BEGIN`、`COMMIT`、`ROLLBACK`、`SAVEPOINT` |

</details>

<details>
<summary>追問</summary>

- 追問：`TRUNCATE` 算哪一種？→ 多數資料庫歸類為 DDL（例如 MySQL 的文件明確這樣分類），雖然效果是刪資料。

</details>

---

## 9.8 SQL vs NoSQL【常考】

### 題目

面試官：SQL 和 NoSQL 怎麼選？

### 口答

SQL 資料庫用表格和固定的 schema，擅長 JOIN 和 ACID 交易；NoSQL 是文件、鍵值、圖這類資料庫，schema 彈性、容易水平擴展。選擇的關鍵是資料關聯多不多、需不需要強一致性。例如訂單和金流放關聯式資料庫，快取和日誌放 NoSQL。

<details>
<summary>說明</summary>

| | 關聯式資料庫（SQL） | NoSQL |
|---|---|---|
| 資料模型 | 表格（列與欄），表之間用外鍵關聯 | 文件（MongoDB）、鍵值（Redis）、寬欄（Cassandra）、圖（Neo4j）等 |
| Schema | 先定義好，寫入時檢查 | 通常比較彈性，讀取時才解讀 |
| 查詢 | SQL，JOIN 很強 | 各自的 API，JOIN 通常弱或沒有，常把相關資料放在一起 |
| 交易 | 完整的 ACID 是強項 | 依產品而定，很多以可用性和水平擴展為優先 |
| 擴展 | 傳統上垂直擴展為主 | 設計上容易水平擴展（分散到多台機器） |
| 適合 | 結構清楚、關聯多、要求一致性：訂單、金流、會員 | 結構多變、量大、存取模式單純：日誌、快取、即時事件 |

實務上常常幾種一起用：主資料在關聯式資料庫，快取在 Redis，全文搜尋在搜尋引擎，向量檢索在向量資料庫（[第 10 章](10-sql-for-ai-engineers.md)）。

</details>

<details>
<summary>追問</summary>

- 追問：NoSQL 就沒有交易嗎？→ 不一定，依產品而定，有些支援單一文件或多文件交易；要看具體產品的文件。

</details>

---

## 練習題

**1.** 用 SQLite 的指令找出 `projects` 表的主鍵欄位，以及它有哪些外鍵。

<details>
<summary>答案</summary>

```sql
SELECT name, type, pk FROM pragma_table_info('projects') WHERE pk > 0;
```

<!-- output -->
| name | type | pk |
|---|---|---|
| project_id | INTEGER | 1 |

（1 列）
<!-- /output -->

```sql
SELECT "from", "table", "to" FROM pragma_foreign_key_list('projects');
```

<!-- output -->
| from | table | to |
|---|---|---|
| lead_id | employees | emp_id |
| dept_id | departments | dept_id |

（2 列）
<!-- /output -->

`pragma_table_info()` 是 `PRAGMA table_info` 的表格函式版本，可以搭配 `SELECT` 和 `WHERE`（`pk` 欄是 1 的就是主鍵）。`from`、`table`、`to` 剛好是 SQL 的關鍵字，所以要用雙引號包起來當欄位名稱（[1.1](01-query-basics.md#11-select--from--where必考) 的常見錯誤：雙引號是識別字）。

</details>

**2.** 幫「用 email 查員工」建立索引，並用執行計畫確認有用到。

<details>
<summary>答案</summary>

```sql
CREATE INDEX idx_employees_email ON employees (email);

EXPLAIN QUERY PLAN SELECT * FROM employees WHERE email = 'grace.liu@corp.com';
```

<!-- output -->
| id | parent | notused | detail |
|---|---|---|---|
| 3 | 0 | 62 | SEARCH employees USING INDEX idx_employees_email (email=?) |

（1 列）
<!-- /output -->

email 目前有重複，所以只能建一般索引；資料清乾淨後應該改成 `UNIQUE` 索引（[8.3](08-classic-problems.md#83-找出重複的資料必考)）。

</details>

**3.** 在交易裡幫 Sales 部門加薪 10%，查看結果後 `ROLLBACK`，再確認資料沒有改變。

<details>
<summary>答案</summary>

```sql
BEGIN;
UPDATE employees SET salary = salary * 1.1 WHERE dept_id = 3;
SELECT name, salary FROM employees WHERE dept_id = 3;
ROLLBACK;
SELECT name, salary FROM employees WHERE dept_id = 3;
```

<!-- output -->
第 1 個查詢的結果：

| name | salary |
|---|---|
| Ivy Chang | 99000.0 |
| Jack Wang | 99000.0 |
| Kevin Yang | 77000 |
| Kevin Yang | 77000 |

（4 列）

第 2 個查詢的結果：

| name | salary |
|---|---|
| Ivy Chang | 90000 |
| Jack Wang | 90000 |
| Kevin Yang | 70000 |
| Kevin Yang | 70000 |

（4 列）
<!-- /output -->

交易裡看到的是加薪後的值；`ROLLBACK` 之後一切回到原狀。把 `ROLLBACK` 換成 `COMMIT` 才會真正寫入。

注意 Ivy 顯示 `99000.0`、Kevin 顯示 `77000`：90000 × 1.1 用浮點數算出來是 99000.00000000001，不是整數，SQLite 就把它當浮點數存進 `INTEGER` 欄位（SQLite 的型別很寬鬆）；70000 × 1.1 剛好等於 77000.0，可以無損轉回整數。這就是金額不該直接乘小數的原因，實務上會 `ROUND`，或用整數的「分」來存。

</details>

**4.** 建立一個 View `high_earners`：薪水 10 萬以上的員工姓名、部門名稱、薪水，然後查詢它。

<details>
<summary>答案</summary>

```sql
CREATE VIEW high_earners AS
SELECT e.name, d.dept_name, e.salary
FROM employees e
JOIN departments d ON d.dept_id = e.dept_id
WHERE e.salary >= 100000;

SELECT * FROM high_earners ORDER BY salary DESC;
```

<!-- output -->
| name | dept_name | salary |
|---|---|---|
| Alice Chen | Engineering | 150000 |
| Grace Liu | Data | 125000 |
| Bob Lin | Engineering | 120000 |
| Carol Wu | Engineering | 120000 |
| Frank Huang | Data | 110000 |

（5 列）
<!-- /output -->

</details>

**5.** 打開外鍵檢查後，試著刪除還有員工的 HR 部門（`dept_id = 4`），會發生什麼事？沒有員工的 Legal 呢？

<details>
<summary>答案</summary>

<!-- verify: error -->
```sql
PRAGMA foreign_keys = ON;
DELETE FROM departments WHERE dept_id = 4;
```

<!-- output -->
```text
Error: FOREIGN KEY constraint failed
```
<!-- /output -->

Lily 還參照著 HR，刪除被拒絕。Legal 沒有任何員工或專案參照它，可以刪：

```sql
PRAGMA foreign_keys = ON;
DELETE FROM departments WHERE dept_id = 5;
SELECT COUNT(*) AS departments_left FROM departments;
```

<!-- output -->
| departments_left |
|---|
| 4 |

（1 列）
<!-- /output -->

</details>

---

[← 上一章：經典題型](08-classic-problems.md) · [回目錄](../README.md) · [下一章：AI 應用工程師會被延伸問的 SQL →](10-sql-for-ai-engineers.md)
