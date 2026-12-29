# SQL 基礎快速上手

> **重整中**：新版一章一章從舊版搬過來，只留面試會考、容易答錯的內容，太細的不收。

每章是濃縮的教學：一條規則、一個最小範例（結果直接顯示在下面）、最常見的錯和改法。

| 章 | 內容 |
|---:|---|
| 1 | [查詢基礎](01-query-basics.md) |
| 2 | [Aggregate function 與 GROUP BY](02-aggregation.md) |
| 3 | [JOIN](03-join.md) |
| 4 | [NULL](04-null.md) |
| 5 | [Subquery 與 CTE](05-subquery-cte.md) |
| 6 | [CASE WHEN 與 UNION](06-case-union.md) |
| 7 | [Window function](07-window-functions.md) |
| 8 | [資料庫觀念](08-database-concepts.md) |

舊版的完整內容在 [legacy/](legacy/README.md)，新版完成後會移除。

## 練習資料庫

所有範例都查同一個小資料庫，由 [`data/seed.sql`](data/seed.sql) 建立（SQLite）。每章開頭會列出那一章用到的表和欄位。

| 表 | 欄位 | 關聯 |
|---|---|---|
| `departments`（5 列） | `dept_id`（primary key）、`dept_name`、`location` | |
| `employees`（13 列） | `emp_id`（primary key）、`name`、`email`、`dept_id`、`manager_id`、`salary`、`hire_date` | `dept_id` 指到 `departments`，`manager_id` 指到同一張表裡的主管 |
| `projects`（5 列） | `project_id`（primary key）、`project_name`、`dept_id`、`lead_id`、`budget` | `dept_id` 指到 `departments`，`lead_id` 指到負責的員工 |

自己跑範例：

```bash
sqlite3 data/practice.db < data/seed.sql        # 建立；資料改壞了，再執行一次就會重建
sqlite3 -box -nullvalue NULL data/practice.db   # 進入互動模式，NULL 顯示成 NULL
```

## 驗證

每段 SQL 都實際執行過，結果表格和錯誤訊息是 **SQLite 3.50.4**（Python 3.13.7 的 `sqlite3` 模組）的真實結果：

```bash
python3 scripts/verify.py            # 檢查新版的章節
python3 scripts/verify.py --update   # 用實際執行結果改寫輸出
```

練習用的 SQLite 比標準 SQL 寬鬆：`SELECT` 放沒分組的欄位、`WHERE` 用 `SELECT` 的 alias，在 SQLite 都能跑。章節裡寫的是標準 SQL 的行為，這類錯誤引用 **PostgreSQL 16.2** 實際執行的錯誤訊息（MySQL 8.4 也會報錯），不在 verify.py 的檢查範圍內。
