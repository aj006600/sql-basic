# SQL 基礎快速上手

> AI 應用工程師面試前的 SQL 基礎：每章只留最常見、最重要的觀念，用一條規則、一個最小範例、一個最常見的錯講完。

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

第 1–4 章是寫查詢的基本功，第 5–7 章是 subquery、CASE WHEN 和 window function，第 8 章是常被問的資料庫觀念。依順序讀；每章開頭先列出用到的資料，範例的結果就寫在 SQL 下面，先自己想一下會查出什麼，再看結果。

**時間不夠時**：先讀第 1–4 章和第 8 章，再讀這幾節：[5.4 CTE](05-subquery-cte.md#54-cte幫-subquery-取名字) → [7.2 三種排名](07-window-functions.md#72-row_numberrankdense_rank) → [7.3 每組前 N 名](07-window-functions.md#73-每組前-n-名) → [5.1 先算出一個值再比](05-subquery-cte.md#51-先算出一個值再比) → [5.3 IN 和 EXISTS](05-subquery-cte.md#53-in-和-exists) → [6.3 UNION 和 UNION ALL](06-case-union.md#63-union-和-union-all)。7.3 會用到 5.4 的 CTE，所以 5.4 放在它前面。8.3 標「補充」的 isolation 等級可以先跳過。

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

所有結果表格和錯誤訊息都是 **SQLite 3.50.4**（Python 3.13.7 的 `sqlite3` 模組）實際執行的結果，由 [`scripts/verify.py`](scripts/verify.py) 產生和檢查：

```bash
python3 scripts/verify.py            # 檢查所有章節
python3 scripts/verify.py --update   # 用實際執行結果改寫輸出
```

verify 也會檢查每章的版面（標題、一句話重點、節號連續、不用 emoji 圖示）、每個連結都找得到，以及這份 README 有列出每一章。

練習用的 SQLite 比標準 SQL 寬鬆：`SELECT` 放沒分組的欄位、`WHERE` 用 `SELECT` 的 alias，在 SQLite 都能跑。章節裡寫的是標準 SQL 的行為，這類錯誤引用 **PostgreSQL 16.2** 實際執行的錯誤訊息（MySQL 8.4 也會報錯），不在 verify.py 的檢查範圍內。
