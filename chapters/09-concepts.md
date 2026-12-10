# 第 9 章 觀念口答題【常考】

> **一句話重點**：觀念題考的是「為什麼」：每個名詞都準備一句定義、一個「為什麼需要它／代價是什麼」、一個例子。這章能在 SQLite 示範的都實際跑給你看。

| 考點 | 優先級 |
|---|---|
| 主鍵與外鍵 | 【常考】 |
| 索引是什麼、代價是什麼 | 【常考】 |
| 正規化的目的 | 【常考】 |
| 交易與 ACID | 【常考】 |
| `DELETE` / `TRUNCATE` / `DROP` | 【常考】 |
| View | 【常考】 |
| DDL / DML | 【常考】 |
| SQL vs NoSQL | 【常考】 |
| 隔離等級、Materialized View | 【加分】 |

---

## 語法與最小範例

### 主鍵與外鍵【常考】

| | 主鍵（Primary Key） | 外鍵（Foreign Key） |
|---|---|---|
| 作用 | 唯一識別表中的每一列 | 指向另一張表的主鍵，保證「參照的東西真的存在」 |
| 規則 | 不能重複、不能是 `NULL`；一張表只有一個（可以由多個欄位組成） | 值必須存在於被參照的表，或是 `NULL` |
| 這份資料 | `employees.emp_id`、`departments.dept_id` | `employees.dept_id → departments.dept_id`、`employees.manager_id → employees.emp_id` |

看表的結構（`pk` 欄是 1 的就是主鍵）：

```sql
PRAGMA table_info(employees);
```

<!-- output -->
| cid | name | type | notnull | dflt_value | pk |
|---|---|---|---|---|---|
| 0 | emp_id | INTEGER | 0 | NULL | 1 |
| 1 | name | TEXT | 1 | NULL | 0 |
| 2 | email | TEXT | 1 | NULL | 0 |
| 3 | dept_id | INTEGER | 0 | NULL | 0 |
| 4 | manager_id | INTEGER | 0 | NULL | 0 |
| 5 | salary | INTEGER | 0 | NULL | 0 |
| 6 | hire_date | TEXT | 1 | NULL | 0 |

（7 列）
<!-- /output -->

看外鍵：

```sql
PRAGMA foreign_key_list(employees);
```

<!-- output -->
| id | seq | table | from | to | on_update | on_delete | match |
|---|---|---|---|---|---|---|---|
| 0 | 0 | employees | manager_id | emp_id | NO ACTION | NO ACTION | NONE |
| 1 | 0 | departments | dept_id | dept_id | NO ACTION | NO ACTION | NONE |

（2 列）
<!-- /output -->

主鍵重複會被拒絕：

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

`PRAGMA` 是 SQLite 專用的指令；其他資料庫用 `information_schema` 或各自的系統表查結構。

### 索引是什麼、代價是什麼【常考】

索引像書最後面的「索引頁」：另外存一份**排好序的欄位值 + 指回原資料的位置**（通常是 B-tree），查詢時不用從頭翻到尾。

`EXPLAIN QUERY PLAN` 看資料庫打算怎麼執行（只要看 `detail` 欄，其他是內部編號）。建索引前是 `SCAN`（整張表掃過），建索引後是 `SEARCH ... USING INDEX`：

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

| 好處 | 代價 |
|---|---|
| `WHERE`、`JOIN`、`ORDER BY` 的欄位查得快 | 多佔儲存空間 |
| 可以保證唯一（`UNIQUE` 索引） | 每次 `INSERT` / `UPDATE` / `DELETE` 都要同步更新索引，**寫入變慢** |
| | 資料少、或欄位值重複很多（例如性別）時幫助不大，最佳化器可能根本不用 |

複合索引 `(dept_id, salary)` 像電話簿「先依姓、再依名」排序：只給 `salary` 用不上，要從最左邊的欄位開始用（陷阱 4）。

### 正規化的目的【常考】

正規化是把資料拆到不同的表，讓**每個事實只存一份**，避免重複造成的不一致。例如部門名稱只存在 `departments`，員工表只記 `dept_id`；如果把 `dept_name` 直接存進每個員工的列，Sales 改名時就要更新 4 列，漏改一列資料就互相矛盾（更新異常），也可能為了新增一個還沒有員工的部門而不知道要放在哪裡（新增異常）。代價是查詢時要 JOIN，所以報表、資料倉儲這種「讀多寫少」的場景常會刻意**反正規化**，用冗餘換查詢速度。

### 交易與 ACID【常考】

交易（transaction）把多個操作綁成一個單位：**全部成功，或全部不算**。

```sql
BEGIN;
UPDATE employees SET salary = salary + 10000 WHERE dept_id = 1;
SELECT name, salary FROM employees WHERE dept_id = 1;
ROLLBACK;
SELECT name, salary FROM employees WHERE dept_id = 1;
```

<!-- output -->
第 1 個查詢的結果：

| name | salary |
|---|---|
| Alice Chen | 160000 |
| Bob Lin | 130000 |
| Carol Wu | 130000 |
| David Lee | 105000 |

（4 列）

第 2 個查詢的結果：

| name | salary |
|---|---|
| Alice Chen | 150000 |
| Bob Lin | 120000 |
| Carol Wu | 120000 |
| David Lee | 95000 |

（4 列）
<!-- /output -->

交易裡看到的是加薪後的值；`ROLLBACK` 之後一切回到原狀。把 `ROLLBACK` 換成 `COMMIT` 才會真正寫入。

| | 意思 | 用轉帳來說 |
|---|---|---|
| **A**tomicity 原子性 | 全部成功或全部失敗，不會只做一半 | 扣款和入帳一定一起發生 |
| **C**onsistency 一致性 | 交易前後都滿足所有規則（約束、外鍵） | 總金額不變、餘額不能是負的 |
| **I**solation 隔離性 | 同時進行的交易互不干擾 | 兩個人同時轉帳，不會讀到對方做一半的資料 |
| **D**urability 持久性 | `COMMIT` 之後就算當機也不會遺失 | 顯示轉帳成功，重開機後還在 |

### DELETE / TRUNCATE / DROP【常考】

| | `DELETE` | `TRUNCATE` | `DROP` |
|---|---|---|---|
| 刪什麼 | 符合 `WHERE` 的列 | 全部的列 | 整張表：資料、結構、索引都沒了 |
| 能加 `WHERE` | ✅ | ❌ | ❌ |
| 類別 | DML | 通常歸 DDL | DDL |
| 速度 | 逐列刪除、逐列記錄，慢 | 快 | 快 |
| 觸發 `ON DELETE` trigger | 會 | 不會（MySQL、PostgreSQL、SQL Server） | — |
| 自動編號 | 不重置 | MySQL、SQL Server 重置；PostgreSQL 預設不重置，要加 `RESTART IDENTITY` | — |
| 能 `ROLLBACK` | 可以 | PostgreSQL、SQL Server 可以；MySQL 不行（會隱含 `COMMIT`） | 看資料庫 |
| SQLite | 支援 | **沒有這個指令**，用不加 `WHERE` 的 `DELETE` | 支援 |

`DELETE` 有 `WHERE` 刪部分，沒有 `WHERE` 刪全部，但表還在：

```sql
DELETE FROM projects WHERE budget < 200000;
SELECT COUNT(*) AS remaining FROM projects;
```

<!-- output -->
| remaining |
|---|
| 4 |

（1 列）
<!-- /output -->

```sql
DELETE FROM projects;
SELECT COUNT(*) AS remaining FROM projects;
```

<!-- output -->
| remaining |
|---|
| 0 |

（1 列）
<!-- /output -->

SQLite 沒有 `TRUNCATE`：

<!-- verify: error -->
```sql
TRUNCATE TABLE projects;
```

<!-- output -->
```text
Error: near "TRUNCATE": syntax error
```
<!-- /output -->

`DROP` 之後表本身就不存在了：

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

SQLite 的 `DROP` 在交易裡也可以 `ROLLBACK`（MySQL 的 DDL 會隱含 `COMMIT`，就不行）：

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

### View【常考】

View 是**存起來的查詢**，用起來像一張表，但本身不存資料，每次查詢時才執行。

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

因為不存資料，底層的表一改，View 查到的結果就跟著變：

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

| 用途 | 說明 |
|---|---|
| 簡化 | 把複雜的 JOIN / 聚合包起來，使用的人只要 `SELECT * FROM view` |
| 權限 | 只開放 View 給某些人，隱藏敏感欄位（例如薪水） |
| 一致 | 「活躍用戶」之類的定義只寫一次，大家用同一份 |

### DDL / DML【常考】

| 類別 | 全名 | 做什麼 | 指令 |
|---|---|---|---|
| DDL | Data Definition Language | 定義**結構** | `CREATE`、`ALTER`、`DROP`、`TRUNCATE` |
| DML | Data Manipulation Language | 操作**資料** | `INSERT`、`UPDATE`、`DELETE`、`SELECT`（有時另稱 DQL） |
| DCL | Data Control Language | 權限 | `GRANT`、`REVOKE` |
| TCL | Transaction Control Language | 交易 | `BEGIN`、`COMMIT`、`ROLLBACK`、`SAVEPOINT` |

DDL 改結構、DML 改資料：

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

### SQL vs NoSQL【常考】

| | 關聯式資料庫（SQL） | NoSQL |
|---|---|---|
| 資料模型 | 表格（列與欄），表之間用外鍵關聯 | 文件（MongoDB）、鍵值（Redis）、寬欄（Cassandra）、圖（Neo4j）等 |
| Schema | 先定義好，寫入時檢查 | 通常比較彈性，讀取時才解讀 |
| 查詢 | SQL，JOIN 很強 | 各自的 API，JOIN 通常弱或沒有，常把相關資料放在一起 |
| 交易 | 完整的 ACID 是強項 | 依產品而定，很多以可用性和水平擴展為優先 |
| 擴展 | 傳統上垂直擴展為主 | 設計上容易水平擴展（分散到多台機器） |
| 適合 | 結構清楚、關聯多、要求一致性：訂單、金流、會員 | 結構多變、量大、存取模式單純：日誌、快取、即時事件 |

實務上常常兩種一起用：交易資料放關聯式資料庫，快取放 Redis，搜尋放搜尋引擎。

---

## 實際執行的例子

### 例 1：外鍵在 SQLite 預設不會檢查

`dept_id = 42` 的部門根本不存在，但插入成功了：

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

SQLite 為了相容舊版，外鍵檢查**預設是關閉的**，每個連線要自己打開：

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

### 例 2：索引能不能用，看你怎麼寫條件

```sql
CREATE INDEX idx_employees_hire ON employees (hire_date);

EXPLAIN QUERY PLAN
SELECT name FROM employees WHERE hire_date >= '2020-01-01' AND hire_date < '2021-01-01';
```

<!-- output -->
| id | parent | notused | detail |
|---|---|---|---|
| 3 | 0 | 164 | SEARCH employees USING INDEX idx_employees_hire (hire_date>? AND hire_date<?) |

（1 列）
<!-- /output -->

範圍條件直接用在欄位上 → `SEARCH ... USING INDEX`。對照陷阱 3：同樣的意思包上函式就用不到了。

### 例 3：用交易保護危險的修改

先在交易裡改、看結果，確定沒問題再 `COMMIT`：

```sql
BEGIN;
UPDATE employees SET salary = ROUND(salary * 1.05) WHERE dept_id = 3;
SELECT name, salary FROM employees WHERE dept_id = 3;
COMMIT;
SELECT COUNT(*) AS sales_over_90k FROM employees WHERE dept_id = 3 AND salary > 90000;
```

<!-- output -->
第 1 個查詢的結果：

| name | salary |
|---|---|
| Ivy Chang | 94500 |
| Jack Wang | 94500 |
| Kevin Yang | 73500 |
| Kevin Yang | 73500 |

（4 列）

第 2 個查詢的結果：

| sales_over_90k |
|---|
| 2 |

（1 列）
<!-- /output -->

---

## 常見陷阱

### 陷阱 1：以為宣告了外鍵就一定會檢查

SQLite 的外鍵預設不檢查（例 1）。用 SQLite 做專案時，每次建立連線都要先執行 `PRAGMA foreign_keys = ON`。其他資料庫雖然預設會檢查，也有 MySQL 的 `foreign_key_checks` 這類可以關掉的設定，匯入資料時常被暫時關閉。

### 陷阱 2：UPDATE / DELETE 忘了 WHERE

❌ 想把 Henry 的薪水設成 80000：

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

13 個人全部變成 80000。

✅ 先用 `SELECT` 加同一個 `WHERE` 確認影響範圍，再改；重要的修改放在交易裡：

```sql
SELECT emp_id, name, salary FROM employees WHERE emp_id = 7;

UPDATE employees SET salary = 80000 WHERE emp_id = 7;

SELECT COUNT(*) AS rows_with_80000 FROM employees WHERE salary = 80000;
```

<!-- output -->
第 1 個查詢的結果：

| emp_id | name | salary |
|---|---|---|
| 7 | Henry Tsai | NULL |

（1 列）

第 2 個查詢的結果：

| rows_with_80000 |
|---|
| 1 |

（1 列）
<!-- /output -->

### 陷阱 3：在有索引的欄位上套函式

❌ 想找 2020 年到職的人：

```sql
CREATE INDEX idx_employees_hire ON employees (hire_date);

EXPLAIN QUERY PLAN
SELECT name FROM employees WHERE strftime('%Y', hire_date) = '2020';
```

<!-- output -->
| id | parent | notused | detail |
|---|---|---|---|
| 2 | 0 | 216 | SCAN employees |

（1 列）
<!-- /output -->

變成 `SCAN`：索引排序的是 `hire_date` 本身，不是 `strftime('%Y', hire_date)` 的結果，資料庫只能每一列都算一次再比。

✅ 改寫成直接比較欄位的範圍條件（例 2）。同理，`LIKE '%abc'`、`LOWER(email) = ...` 也會讓一般索引用不上。

### 陷阱 4：複合索引沒從最左邊的欄位開始用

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

只有 `salary` 的條件是 `SCAN`；有 `dept_id` 時才是 `SEARCH`。索引是先依 `dept_id` 排、同部門內再依 `salary` 排，沒有 `dept_id` 就像只知道名字去查依姓氏排列的電話簿。

### 陷阱 5：在 SQLite 用 TRUNCATE

`TRUNCATE TABLE` 在 SQLite 是語法錯誤（見上面的示範）。清空整張表用 `DELETE FROM 表`；SQLite 對「沒有 `WHERE` 的 `DELETE`」有特別的最佳化，不會逐列刪除。

---

## 面試追問鏈

**Q1：主鍵和外鍵是什麼？**

答：主鍵唯一識別每一列，不能重複也不能是 `NULL`；外鍵指向另一張表的主鍵，保證參照的資料存在。

- 追問：主鍵用自然鍵（例如 email）還是代理鍵（例如自動遞增的 id）？→ 通常用代理鍵：自然鍵可能會變（email 會改）、可能很長；自然鍵另外加 `UNIQUE` 約束。
- 追問：刪除被外鍵參照的資料會怎樣？→ 預設拒絕刪除；可以設定 `ON DELETE CASCADE`（一起刪）或 `ON DELETE SET NULL`（子表欄位設成 `NULL`）。
- 追問：外鍵有什麼代價？→ 每次寫入都要檢查，大量匯入時比較慢；有些系統為了效能或分散式架構不用資料庫外鍵，改在應用程式檢查。

**Q2：索引是什麼？為什麼不每個欄位都加？**

答：索引是另外存一份排序好的欄位值和指向原資料的位置（通常是 B-tree），讓查詢不用掃整張表。代價是佔空間，而且每次寫入都要更新索引，寫入變慢。

- 追問：什麼情況索引會沒用？→ 欄位上套函式、`LIKE` 開頭是 `%`、複合索引沒從最左欄開始、資料量很小或選擇性很低（最佳化器覺得掃全表比較快）。
- 追問：怎麼知道查詢有沒有用到索引？→ 看執行計畫：SQLite 的 `EXPLAIN QUERY PLAN`、PostgreSQL / MySQL 的 `EXPLAIN`。
- 追問：複合索引的欄位順序怎麼決定？→ 等值條件的欄位放前面、範圍條件放後面；最常單獨查詢的欄位放最左邊。

**Q3：正規化的目的是什麼？**

答：讓每個事實只存一份，避免更新、新增、刪除時因為資料重複而不一致。

- 追問：正規化有什麼缺點？→ 表變多，查詢要 JOIN，讀取比較慢、SQL 比較複雜。
- 追問：什麼時候會反正規化？→ 讀多寫少、對查詢速度要求高的場景，例如報表、資料倉儲，用冗餘換速度，但要有機制保持資料同步。

**Q4：什麼是交易？ACID 是什麼？**

答：交易把多個操作綁成一個不可分割的單位。ACID 是原子性（全做或全不做）、一致性（前後都滿足規則）、隔離性（同時進行的交易互不干擾）、持久性（`COMMIT` 後不會遺失）。

- 追問：隔離性有哪些等級？→ 由寬到嚴：Read Uncommitted、Read Committed、Repeatable Read、Serializable。越嚴格越不會讀到別人改到一半的資料，但同時能跑的交易越少。
- 追問：各等級分別防止什麼？→ Read Committed 防止髒讀（讀到別人還沒 `COMMIT` 的資料）；Repeatable Read 再防止不可重複讀（同一交易讀兩次結果不同）；Serializable 再防止幻讀（再查一次多出新的列）。
- 追問：預設是哪一個？→ 看資料庫：PostgreSQL 和 SQL Server 是 Read Committed、MySQL InnoDB 是 Repeatable Read、SQLite 是 Serializable。

**Q5：`DELETE`、`TRUNCATE`、`DROP` 差在哪？**

答：`DELETE` 是 DML，可以加 `WHERE`，逐列刪除；`TRUNCATE` 一次清空整張表，快，但不能加條件；`DROP` 連表的結構一起刪掉。

- 追問：哪個可以 `ROLLBACK`？→ `DELETE` 一定可以。`TRUNCATE` 在 PostgreSQL、SQL Server 可以，在 MySQL 不行（會隱含 `COMMIT`）。
- 追問：自動編號呢？→ `DELETE` 不會重置；`TRUNCATE` 在 MySQL、SQL Server 會重置，PostgreSQL 要加 `RESTART IDENTITY`。
- 追問：為什麼 `TRUNCATE` 比較快？→ 它不逐列刪除、不逐列記錄、也不觸發 `ON DELETE` trigger，而是直接釋放整張表的資料空間。

**Q6：View 是什麼？會存資料嗎？**

答：View 是存起來的查詢，用起來像表，但不存資料，每次查詢時才執行底層的 SQL。

- 追問：用 View 有什麼好處？→ 簡化複雜查詢、統一商業邏輯的定義、權限控管（只開放 View、隱藏敏感欄位）。
- 追問：View 很慢怎麼辦？→ Materialized View（PostgreSQL 等支援）：把結果實際存起來，查詢快，但資料不是即時的，要定期 `REFRESH`。

**Q7：DDL 和 DML 差在哪？**

答：DDL 定義結構（`CREATE`、`ALTER`、`DROP`），DML 操作資料（`INSERT`、`UPDATE`、`DELETE`、`SELECT`）。

- 追問：`TRUNCATE` 算哪一種？→ 多數資料庫歸類為 DDL（例如 MySQL 的文件明確這樣分類），雖然效果是刪資料。
- 追問：還有其他類別嗎？→ DCL（`GRANT`、`REVOKE` 權限）和 TCL（`COMMIT`、`ROLLBACK` 交易控制）。

**Q8：SQL 和 NoSQL 怎麼選？**

答：資料結構清楚、表之間關聯多、需要強一致性和交易（訂單、金流）選關聯式資料庫；結構多變、資料量極大、存取模式單純、需要水平擴展（日誌、快取、事件）可以考慮 NoSQL。

- 追問：NoSQL 就沒有交易嗎？→ 不一定，依產品而定，有些支援單一文件或多文件交易；要看具體產品的文件。
- 追問：可以一起用嗎？→ 很常見：主資料在關聯式資料庫，快取在 Redis，全文搜尋在搜尋引擎，向量檢索在向量資料庫（第 10 章）。

---

## 20 秒口答

先看面試官的問題，自己講一次、控制在 20 秒內，再對照下面的回答。

面試官：主鍵和外鍵是什麼？

主鍵是唯一識別每一列的欄位，不能重複也不能是 NULL；外鍵指向另一張表的主鍵。目的是保證資料完整，外鍵讓資料庫拒絕參照不存在的資料。例如員工的部門編號是外鍵，就不能把員工分到不存在的部門。

面試官：索引是什麼？有什麼代價？

索引是另外存一份排序好的欄位值和指回原資料的位置，通常是 B tree，查詢就不用掃整張表。代價是佔空間，而且每次寫入都要更新索引，寫入會變慢。例如幫部門編號建索引，執行計畫就從全表掃描變成索引搜尋。

面試官：什麼是正規化？

正規化是把資料拆到不同的表，讓每個事實只存一份，避免重複資料造成不一致。代價是查詢要 JOIN，所以讀多寫少的報表有時會刻意反正規化。例如部門名稱只存在部門表，改名時改一列就好，不用改每個員工。

面試官：交易和 ACID 是什麼？

交易是把多個操作綁成一個單位，全部成功或全部不算。ACID 是原子性、一致性、隔離性、持久性，保證不會做一半、前後都符合規則、交易互不干擾、提交後不遺失。例如轉帳的扣款和入帳在同一個交易，中途失敗就整個回復。

面試官：DELETE、TRUNCATE、DROP 差在哪？

DELETE 逐列刪除，可以加 WHERE，也能回復；TRUNCATE 一次清空整張表，比較快，但不能加條件；DROP 連表的結構一起刪掉。TRUNCATE 能不能回復看資料庫，MySQL 不行，PostgreSQL 可以。例如清掉測試資料但保留表，就用 TRUNCATE。

面試官：View 是什麼？有什麼好處？

View 是存起來的查詢，用起來像表，但本身不存資料，每次查詢才執行。好處是簡化複雜查詢、統一商業邏輯，還能只開放 View 來控管權限。例如把各部門人數和平均薪水寫成 View，大家直接查它，不用每次寫 JOIN。

面試官：DDL 和 DML 差在哪？

DDL 是定義結構的語言，像 CREATE、ALTER、DROP；DML 是操作資料的語言，像 INSERT、UPDATE、DELETE 和 SELECT。差別在一個改表的長相，一個改表裡的內容。例如幫員工表加一個職稱欄位是 DDL，把主管們的職稱填上去是 DML。

面試官：SQL 和 NoSQL 怎麼選？

SQL 資料庫用表格和固定的 schema，擅長 JOIN 和 ACID 交易；NoSQL 是文件、鍵值、圖這類資料庫，schema 彈性、容易水平擴展。選擇的關鍵是資料關聯多不多、需不需要強一致性。例如訂單和金流放關聯式資料庫，快取和日誌放 NoSQL。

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

`pragma_table_info()` 是 `PRAGMA table_info` 的表格函式版本，可以搭配 `SELECT` 和 `WHERE`。`from`、`table`、`to` 剛好是 SQL 的關鍵字，所以要用雙引號包起來當欄位名稱（第 1 章陷阱 2：雙引號是識別字）。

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

email 目前有重複，所以只能建一般索引；資料清乾淨後應該改成 `UNIQUE` 索引（第 8 章 8.3）。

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
