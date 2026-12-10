# SQL 方言差異：SQLite / MySQL / PostgreSQL / SQL Server

> **一句話重點**：面試開始先問「你們用哪一個資料庫？」；不知道就寫標準 SQL，寫到有差異的地方主動說一句「這裡 MySQL 和 PostgreSQL 寫法不同」，反而是加分。

**怎麼查證的**

- SQLite 的範例都在本機 SQLite 3.51.0 實際執行（和其他章節一樣由 `scripts/verify.py` 驗證）。
- 其他三個資料庫無法在本機執行，內容依官方文件確認（2026-12）：
  - MySQL：8.4 LTS 參考手冊
  - PostgreSQL：當前版本文件
  - SQL Server：learn.microsoft.com 上的 T-SQL 文件
- 有版本限制的地方會標出最低版本。
- 文件語法裡沒有、但也沒明說「不支援」的功能，寫成「語法中沒有」。

## 總表

| 項目 | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| 取前 N 筆 | `LIMIT n` | `LIMIT n` | `LIMIT n` / `FETCH FIRST n ROWS ONLY` | `TOP (n)` / `OFFSET ... FETCH` |
| 同分一起取 | 無 → 用 `RANK()` | 語法中沒有 → 用 `RANK()` | `FETCH FIRST n ROWS WITH TIES`（13+） | `TOP (n) WITH TIES` |
| 字串串接 | `\|\|`、`concat()`（3.44+） | `CONCAT()`（`\|\|` 預設是 OR！） | `\|\|`、`concat()` | `+`、`CONCAT()` |
| 今天 | `date('now')`（UTC） | `CURDATE()` | `CURRENT_DATE` | `CAST(GETDATE() AS date)` |
| 取年份 | `strftime('%Y', d)`（回傳字串） | `YEAR(d)` | `EXTRACT(YEAR FROM d)` | `YEAR(d)` |
| 加 30 天 | `date(d, '+30 days')` | `DATE_ADD(d, INTERVAL 30 DAY)` | `d + 30` | `DATEADD(day, 30, d)` |
| 相差天數 | `julianday(b) - julianday(a)` | `DATEDIFF(b, a)` | `b - a` | `DATEDIFF(day, a, b)` |
| NULL 取代 | `COALESCE` / `IFNULL` | `COALESCE` / `IFNULL` | `COALESCE` | `COALESCE` / `ISNULL(a, b)` |
| `LIKE` 分大小寫嗎 | 否（限 ASCII） | 否（預設 collation） | **是**（`ILIKE` 不分） | 看 collation，預設通常否 |
| `7 / 2` | `3` | `3.5000`（小數） | `3` | `3` |
| `ASC` 時 `NULL` 在 | 最前 | 最前 | **最後** | 最前 |
| `FULL OUTER JOIN` | 3.39.0+ | 語法中沒有 | ✅ | ✅ |
| 字串聚合 | `group_concat(x, ', ')` | `GROUP_CONCAT(x SEPARATOR ', ')` | `string_agg(x, ', ')` | `STRING_AGG(x, ', ')`（2017+） |
| 自動編號主鍵 | `INTEGER PRIMARY KEY` | `AUTO_INCREMENT` | `GENERATED ... AS IDENTITY`（10+） | `IDENTITY(1,1)` |
| 識別字引號 | `"x"`（也接受 `` `x` ``、`[x]`） | `` `x` `` | `"x"` | `[x]` / `"x"` |
| `TRUNCATE` | 沒有 | 有，不能 `ROLLBACK` | 有，可以 `ROLLBACK` | 有，可以 `ROLLBACK` |

下面逐項說明，附上 SQLite 的實際執行結果。

---

## 1. 取前 N 筆、分頁、同分

SQLite、MySQL、PostgreSQL 都用 `LIMIT`：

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

SQL Server 沒有 `LIMIT`，用 `TOP`（官方建議一律加括號）：

<!-- verify: skip (SQL Server) -->
```sql
SELECT TOP (3) name, salary FROM employees ORDER BY salary DESC;
```

**同分一起帶出來**：SQLite 的結果只有 Bob，Carol 也是 120000 卻被切掉了。

<!-- verify: skip (SQL Server) -->
```sql
SELECT TOP (3) WITH TIES name, salary FROM employees ORDER BY salary DESC;
```

<!-- verify: skip (PostgreSQL 13+) -->
```sql
SELECT name, salary FROM employees ORDER BY salary DESC FETCH FIRST 3 ROWS WITH TIES;
```

SQLite、MySQL 沒有這個語法，用視窗函式（MySQL 8.0+）：

```sql
SELECT name, salary
FROM (SELECT name, salary, RANK() OVER (ORDER BY salary DESC) AS rnk
      FROM employees WHERE salary IS NOT NULL) AS t
WHERE rnk <= 3;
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

**分頁**（第 3 頁、每頁 10 筆）：

| 資料庫 | 寫法 | 注意 |
|---|---|---|
| SQLite / MySQL / PostgreSQL | `LIMIT 10 OFFSET 20` | |
| MySQL（也可以） | `LIMIT 20, 10` | **offset 在前**，很容易寫反；SQLite 也接受但官方不建議 |
| PostgreSQL / SQL Server（標準） | `OFFSET 20 ROWS FETCH NEXT 10 ROWS ONLY` | SQL Server 2012+，而且**必須有 `ORDER BY`** |

## 2. 字串串接

| 資料庫 | 運算子 | 函式 | 遇到 `NULL` |
|---|---|---|---|
| SQLite | `\|\|` | `concat()`、`concat_ws()`（3.44.0+） | `\|\|` → `NULL`；`concat()` 忽略 `NULL` |
| MySQL | ⚠️ `\|\|` 預設是**邏輯 OR**（要開 `PIPES_AS_CONCAT` 模式才是串接） | `CONCAT()`、`CONCAT_WS()` | `CONCAT()` 任一參數 `NULL` → `NULL`；`CONCAT_WS()` 會跳過 `NULL` |
| PostgreSQL | `\|\|` | `concat()`、`concat_ws()` | `concat()` 忽略 `NULL` |
| SQL Server | `+`（2025 版起也有 `\|\|`） | `CONCAT()`、`CONCAT_WS()`（2017+） | `+` → `NULL`；`CONCAT()` 把 `NULL` 當空字串 |

SQLite 實測：

```sql
SELECT 'a' || NULL               AS pipes_with_null,
       concat('a', NULL, 'b')    AS concat_with_null,
       name || ' <' || email || '>' AS label
FROM employees
WHERE emp_id = 1;
```

<!-- output -->
| pipes_with_null | concat_with_null | label |
|---|---|---|
| NULL | ab | Alice Chen <alice.chen@corp.com> |

（1 列）
<!-- /output -->

面試時寫 `CONCAT()` 最保險，但要記得 MySQL 的 `CONCAT()` 遇到 `NULL` 會整個變 `NULL`，可以先 `COALESCE`。

## 3. 日期函式

| 要做的事 | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| 今天 | `date('now')` | `CURDATE()` | `CURRENT_DATE` | `CAST(GETDATE() AS date)`；2025 版起有 `CURRENT_DATE` |
| 現在時間 | `datetime('now')` | `NOW()` | `now()` | `GETDATE()` |
| 取年份 | `strftime('%Y', d)` | `YEAR(d)` | `EXTRACT(YEAR FROM d)` | `YEAR(d)` |
| 加 30 天 | `date(d, '+30 days')` | `DATE_ADD(d, INTERVAL 30 DAY)` | `d + 30`（`date + integer`） | `DATEADD(day, 30, d)` |
| 相差幾天（b − a） | `julianday(b) - julianday(a)` | `DATEDIFF(b, a)` | `b - a` | `DATEDIFF(day, a, b)` |
| 格式化成 `YYYY-MM` | `strftime('%Y-%m', d)` | `DATE_FORMAT(d, '%Y-%m')` | `to_char(d, 'YYYY-MM')` | `FORMAT(d, 'yyyy-MM')` |
| 截到月初 | `date(d, 'start of month')` | （沒有 `DATE_TRUNC`） | `date_trunc('month', d)`（回傳 timestamp） | `DATETRUNC(month, d)`（2022+） |

⚠️ **`DATEDIFF` 的參數順序**：MySQL 是 `DATEDIFF(較晚, 較早)`，SQL Server 是 `DATEDIFF(單位, 較早, 較晚)`，剛好相反。

⚠️ SQLite 的 `date('now')` 是 **UTC**，`strftime('%Y', ...)` 回傳的是**字串** `'2020'`，比較時要寫 `= '2020'`。

SQLite 實測（用固定日期，結果才不會每天不同）：

```sql
SELECT strftime('%Y', '2024-06-15')                       AS year_text,
       date('2024-01-31', '+30 days')                     AS plus_30_days,
       julianday('2024-06-15') - julianday('2024-01-01')  AS days_between,
       strftime('%Y-%m', '2024-06-15')                    AS year_month,
       date('2024-06-15', 'start of month')               AS month_start;
```

<!-- output -->
| year_text | plus_30_days | days_between | year_month | month_start |
|---|---|---|---|---|
| 2024 | 2024-03-01 | 166.0 | 2024-06 | 2024-06-01 |

（1 列）
<!-- /output -->

「今天」的寫法（結果每天不同，所以不列輸出）：

<!-- verify: skip (output changes every day) -->
```sql
SELECT date('now') AS today_utc, date('now', 'localtime') AS today_local;
```

## 4. NULL 相關函式

| 函式 | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| `COALESCE(a, b, ...)`（標準） | ✅ | ✅ | ✅ | ✅ |
| `IFNULL(a, b)` | ✅ | ✅ | ❌ 用 `COALESCE` | ❌ 用 `ISNULL` |
| `ISNULL(...)` | — | ⚠️ **一個參數**：`ISNULL(x)` 回傳 1 / 0，是「判斷」不是「取代」 | ⚠️ `x ISNULL` 是後置的判斷式 | `ISNULL(a, b)`：取代，型別依第一個參數 |
| `NULLIF(a, b)` | ✅ | ✅ | ✅ | ✅ |

同一個 `ISNULL` 在三個資料庫意思都不一樣，所以一律寫 `COALESCE`。

## 5. 大小寫

| | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| `LIKE` | 不分大小寫（只限 ASCII 字母） | 不分（預設 collation `utf8mb4_0900_ai_ci`） | **分**；不分要用 `ILIKE` | 看 collation；英文環境預設 `..._CI_AS` 不分 |
| `=` 比較字串 | **分** | 不分（預設 collation） | 分 | 看 collation，預設通常不分 |

SQLite 實測：`=` 分大小寫、`LIKE` 不分：

```sql
SELECT 'Sales' = 'sales'    AS equals,
       'Sales' LIKE 'sales' AS likes;
```

<!-- output -->
| equals | likes |
|---|---|
| 0 | 1 |

（1 列）
<!-- /output -->

同一句 `WHERE dept_name = 'sales'`，在 MySQL 找得到、在 SQLite 和 PostgreSQL 找不到。

## 6. 整數除法與 AVG

| | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| `7 / 2` | `3` | `3.5000`（DECIMAL，不捨去） | `3` | `3` |
| 整數除法運算子 | `/` | `DIV` | `/`、`div()` | `/` |
| `AVG(整數欄位)` 的型別 | 浮點數 | DECIMAL | numeric | ⚠️ **整數**（小數被捨去） |

SQLite 實測：

```sql
SELECT 7 / 2       AS int_div,
       7 / 2.0     AS real_div,
       1.0 * 7 / 2 AS cast_first;
```

<!-- output -->
| int_div | real_div | cast_first |
|---|---|---|
| 3 | 3.5 | 3.5 |

（1 列）
<!-- /output -->

算比例時一律先乘 `1.0`（或 `CAST(... AS DECIMAL)`），在每個資料庫都對。SQL Server 的 `AVG(salary)` 如果 `salary` 是 `int`，結果也是 `int`，要寫 `AVG(CAST(salary AS decimal(12, 2)))`。

## 7. NULL 在排序中的位置

| | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| `ORDER BY x ASC` | `NULL` 最前 | `NULL` 最前 | `NULL` **最後** | `NULL` 最前 |
| `NULLS FIRST / LAST` | ✅（3.30.0+） | 語法中沒有 | ✅ | 語法中沒有 |

SQLite 實測：

```sql
SELECT name, salary FROM employees WHERE dept_id = 2 ORDER BY salary;
```

<!-- output -->
| name | salary |
|---|---|
| Henry Tsai | NULL |
| Frank Huang | 110000 |
| Grace Liu | 125000 |

（3 列）
<!-- /output -->

```sql
SELECT name, salary FROM employees WHERE dept_id = 2 ORDER BY salary NULLS LAST;
```

<!-- output -->
| name | salary |
|---|---|
| Frank Huang | 110000 |
| Grace Liu | 125000 |
| Henry Tsai | NULL |

（3 列）
<!-- /output -->

沒有 `NULLS LAST` 的資料庫，可以用 `ORDER BY CASE WHEN salary IS NULL THEN 1 ELSE 0 END, salary`。

## 8. GROUP BY 的嚴格程度

`SELECT` 裡放了不在 `GROUP BY`、也不在聚合函式裡的欄位（第 2 章陷阱 3）：

| 資料庫 | 行為 |
|---|---|
| SQLite | 允許（文件稱為 bare column，是 SQLite 專屬的擴充），值取自組內任意一列 |
| MySQL | 預設報錯（`ONLY_FULL_GROUP_BY`，5.7.5 起預設開啟）：`ERROR 1055 (42000): Expression #2 of SELECT list is not in GROUP BY clause and contains nonaggregated column ... which is not functionally dependent on columns in GROUP BY clause; this is incompatible with sql_mode=only_full_group_by` |
| PostgreSQL | 報錯（SQLSTATE `42803` grouping_error）；例外：如果 `GROUP BY` 了主鍵，同一張表的其他欄位可以直接選 |
| SQL Server | 報錯：`Column '...' is invalid in the select list because it is not contained in either an aggregate function or the GROUP BY clause.`（錯誤 8120） |

## 9. SELECT 別名能用在哪裡

| 子句 | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| `WHERE` | ✅（SQLite 的寬鬆規則） | ❌ | ❌ | ❌ |
| `GROUP BY` | ✅ | ✅ | ✅ | ❌ |
| `HAVING` | ✅ | ✅ | ❌ | ❌ |
| `ORDER BY` | ✅ | ✅ | ✅ | ✅ |

只有 `ORDER BY` 是四個都可以，其他地方要能跨資料庫就把運算式再寫一次，或包一層子查詢。

## 10. JOIN 支援

| | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| `RIGHT JOIN` | 3.39.0+ | ✅ | ✅ | ✅ |
| `FULL OUTER JOIN` | 3.39.0+ | 語法中沒有 | ✅ | ✅ |

沒有 `FULL OUTER JOIN` 時的替代寫法見第 3 章：`LEFT JOIN` 的結果 `UNION ALL` 右表對不到的列（不要用 `UNION`）。

## 11. 字串聚合（把多列串成一個字串）

| 資料庫 | 寫法 |
|---|---|
| SQLite | `group_concat(x, ', ')`；3.44.0+ 也有 `string_agg(x, ', ')` |
| MySQL | `GROUP_CONCAT(x ORDER BY x SEPARATOR ', ')`，⚠️ 結果預設最長 1024 字元（`group_concat_max_len`），超過會被截斷 |
| PostgreSQL | `string_agg(x, ', ' ORDER BY x)` |
| SQL Server | `STRING_AGG(x, ', ') WITHIN GROUP (ORDER BY x)`（2017+） |

SQLite 實測：

```sql
SELECT dept_id, group_concat(name, ', ') AS members
FROM employees
WHERE dept_id IN (1, 2)
GROUP BY dept_id;
```

<!-- output -->
| dept_id | members |
|---|---|
| 1 | Alice Chen, Bob Lin, Carol Wu, David Lee |
| 2 | Frank Huang, Grace Liu, Henry Tsai |

（2 列）
<!-- /output -->

## 12. 自動編號主鍵

| 資料庫 | 寫法 |
|---|---|
| SQLite | `id INTEGER PRIMARY KEY`（自動編號；`AUTOINCREMENT` 只是保證編號不重複使用，官方建議沒必要就不要加） |
| MySQL | `id INT AUTO_INCREMENT PRIMARY KEY` |
| PostgreSQL | `id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY`（10+），舊寫法 `SERIAL` |
| SQL Server | `id INT IDENTITY(1,1) PRIMARY KEY` |

## 13. 識別字（表名、欄位名）的引號

| 資料庫 | 寫法 | 注意 |
|---|---|---|
| SQLite | `"x"`（也接受 `` `x` `` 和 `[x]`） | 雙引號裡的名字如果不是欄位，會退回當成字串（第 1 章陷阱 2） |
| MySQL | `` `x` `` | 雙引號預設是**字串**，開 `ANSI_QUOTES` 模式才是識別字 |
| PostgreSQL | `"x"` | 加了雙引號就分大小寫；沒加引號的名字一律轉小寫 |
| SQL Server | `[x]`，或 `"x"`（`QUOTED_IDENTIFIER ON`，預設） | |

字串一律用**單引號**，四個資料庫都一樣。

## 14. TRUNCATE

| | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| 支援 | ❌ 用 `DELETE FROM t`（有「truncate 最佳化」） | ✅ | ✅ | ✅ |
| 能 `ROLLBACK` | — | ❌（隱含 `COMMIT`） | ✅ | ✅ |
| 重置自動編號 | — | ✅ | 預設不重置，加 `RESTART IDENTITY` | ✅（回到 seed） |
| 觸發 `ON DELETE` trigger | — | ❌ | ❌（會觸發 `ON TRUNCATE` trigger） | ❌ |

## 15. 功能的最低版本

| 功能 | SQLite | MySQL | PostgreSQL | SQL Server |
|---|---|---|---|---|
| 視窗函式 | 3.25.0 | 8.0 | 8.4 | 很早就有；`ROWS` / `RANGE` frame 要 2012 |
| CTE（`WITH`） | 3.8.3 | 8.0 | 8.4 | 很早就有 |
| `RIGHT` / `FULL OUTER JOIN` | 3.39.0 | `RIGHT` 有，`FULL` 語法中沒有 | ✅ | ✅ |

面試官如果說「我們還在用 MySQL 5.7」，代表**沒有視窗函式也沒有 CTE**，前 N 名要改用相關子查詢（第 8 章 Q7）。

---

[回目錄](README.md)
