# SQL 基礎快速上手

> **看到題目 → 先問同分、NULL、空結果 → 選對工具 → 寫出 SQL → 用 20 秒口答講清楚**

這份教材是為了 AI 應用工程師的技術一面準備的，SQL 難度是基礎到中等，不是 DBA 等級。全部章節共用同一份小小的練習資料庫（13 位員工），每段 SQL 都實際跑過，文件中的結果表格是真實輸出（由 [`scripts/verify.py`](scripts/verify.py) 產生和檢查）。

## 怎麼使用

| 階段 | 做法 |
|---|---|
| **準備** | 照下面的[快速開始](#快速開始)建好資料庫，開一個 SQLite 視窗邊讀邊跑 |
| **學習** | 依 [學習順序](#學習順序) 讀章節；每章最後的練習題先自己寫，再展開答案 |
| **練口說** | 每章的「20 秒口答」：先看面試官的問題自己講一次，再對照回答，每段控制在 20 秒內 |
| **模擬面試** | [mock-interview.md](mock-interview.md) 30 題：先看題目自己講，再展開對照評分重點 |
| **面試前 10 分鐘** | 看 [cheatsheet.md](cheatsheet.md) |
| **不知道對方用哪個資料庫** | 看 [dialects.md](dialects.md) 的總表 |

## 快速開始

需要 SQLite 3.44.0 以上，Python 3.8 以上（只有跑驗證腳本時需要）。本教材在 SQLite 3.51.0 驗證。

```bash
# 確認版本
sqlite3 --version
python3 -c "import sqlite3; print(sqlite3.sqlite_version)"

# 建立資料庫（在 repo 根目錄執行）
sqlite3 data/practice.db < data/seed.sql

# 進入互動模式：表格框線顯示，NULL 顯示成 NULL（預設是空白，很容易看漏）
sqlite3 -box -nullvalue NULL data/practice.db
```

互動模式裡常用的指令：

| 指令 | 作用 |
|---|---|
| `.tables` | 列出所有資料表 |
| `.schema employees` | 看建表語法 |
| `.mode box` / `.nullvalue NULL` | 進入後才想到要切換顯示方式時用 |
| `.read 檔案.sql` | 執行一個 SQL 檔 |
| `.quit` | 離開 |

**重置資料庫**：練習時改壞了資料（`DELETE`、`DROP`、`UPDATE`），重新執行建庫指令就好，`seed.sql` 會先刪掉舊的表再重建：

```bash
sqlite3 data/practice.db < data/seed.sql
```

`data/practice.db` 已列在 `.gitignore`，不會被 commit。

> 版本太舊（例如沒有 `RIGHT JOIN`、`concat()`）時，可以用 Homebrew 安裝新版 SQLite（`brew install sqlite`），再依 brew 的提示把它加進 `PATH`。

## 練習資料庫

三張表，資料少到可以心算：

| 表 | 欄位 | 關聯 |
|---|---|---|
| `departments`（5 列） | `dept_id`（PK）、`dept_name`、`location` | |
| `employees`（13 列） | `emp_id`（PK）、`name`、`email`、`dept_id`、`manager_id`、`salary`、`hire_date` | `dept_id → departments`、`manager_id → employees`（自己參照自己） |
| `projects`（5 列） | `project_id`（PK）、`project_name`、`dept_id`、`lead_id`、`budget` | `dept_id → departments`、`lead_id → employees` |

刻意埋進去的情況，各章會反覆用到：

| 情況 | 資料 | 用在 |
|---|---|---|
| 沒有部門的員工 | Mike Kuo（`dept_id` 是 `NULL`） | LEFT JOIN、`NOT IN` 陷阱 |
| 沒有員工的部門 | Legal | 反連接、`COUNT(*)` vs `COUNT(欄位)` |
| 相同薪水 | Bob = Carol = 120000；Ivy = Jack = 90000（Sales 最高薪同分） | `RANK` vs `DENSE_RANK`、每組最大值、第二高 |
| 薪水是 `NULL` | Henry Tsai | 三值邏輯、`AVG` 的分母 |
| 主管關係 | Grace 薪水比主管 Frank 高；Carol、Jack 和主管同薪 | Self join、`>` vs `>=` |
| 重複資料 | `emp_id` 10 和 13：Kevin Yang 被匯入兩次（姓名、email 都一樣） | 找重複、刪除重複 |
| 部門只有一個人 | HR 只有 Lily | 「沒有第二高」 |
| 沒有負責人的專案 | RAG Chatbot（`lead_id` 是 `NULL`） | 三表 JOIN、`NOT IN` 陷阱 |
| 到職日期 | 2018 – 2024，兩個 Kevin 同一天 | 日期條件、累計加總的同值問題 |

完整資料（建好資料庫後自己跑一次，會得到一樣的結果）：

```sql
SELECT * FROM departments;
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

```sql
SELECT * FROM projects;
```

<!-- output -->
| project_id | project_name | dept_id | lead_id | budget |
|---|---|---|---|---|
| 101 | Search Revamp | 1 | 2 | 500000 |
| 102 | Mobile App | 1 | 3 | 300000 |
| 103 | Churn Model | 2 | 6 | 200000 |
| 104 | RAG Chatbot | 2 | NULL | 350000 |
| 105 | Q4 Campaign | 3 | 8 | 150000 |

（5 列）
<!-- /output -->

## 章節總表

圖例：【必考】一定要會 · 【常考】很常出現 · 【加分】點到為止。狀態欄自己更新：⬜ 未讀 · 🟨 讀過但不熟 · ✅ 熟練

| # | 章節 | 優先級 | 一句話重點 | 狀態 |
|---:|---|---|---|:---:|
| 1 | [查詢基礎](chapters/01-query-basics.md) | 【必考】 | `WHERE` 篩列、`SELECT` 挑欄；`LIMIT` 一定要配 `ORDER BY`；`AND` 比 `OR` 先算 | ⬜ |
| 2 | [聚合與分組](chapters/02-aggregation-grouping.md) | 【必考】 | 執行順序 From → Where → Group → Having → Select → Order → Limit 解釋一切；`WHERE` 篩列、`HAVING` 篩組 | ⬜ |
| 3 | [JOIN](chapters/03-join.md) | 【必考】 | 四種 JOIN 只差在「配不到的列留不留」；右表條件放 `ON`；一對多會膨脹 | ⬜ |
| 4 | [NULL](chapters/04-null.md) | 【必考】 | `NULL` 是「不知道」，比較結果都是 UNKNOWN；用 `IS NULL`；`NOT IN` 遇到 `NULL` 會 0 列 | ⬜ |
| 5 | [子查詢與 CTE](chapters/05-subquery-cte.md) | 【常考】 | 先算中間結果再用；找「不存在」用 `NOT EXISTS`；CTE 讓查詢由上往下讀 | ⬜ |
| 6 | [CASE WHEN 與集合運算](chapters/06-case-set-operations.md) | 【常考】 | `CASE` 由上往下第一個成立；條件計數 `SUM(CASE ... 1 ELSE 0)`；預設用 `UNION ALL` | ⬜ |
| 7 | [視窗函式](chapters/07-window-functions.md) | 【常考】 | 不壓縮列的聚合；`ROW_NUMBER` / `RANK` / `DENSE_RANK` 只差在同分；要篩選就包一層 | ⬜ |
| 8 | [經典題型](chapters/08-classic-problems.md) | 【必考】 | 第二高、每組最大、重複、不存在、高於主管、部門統計、前 N 名 | ⬜ |
| 9 | [觀念口答題](chapters/09-concepts.md) | 【常考】 | 主外鍵、索引代價、正規化、ACID、`DELETE`/`TRUNCATE`/`DROP`、View、DDL/DML、SQL vs NoSQL | ⬜ |
| 10 | [AI 應用工程師會被延伸問的 SQL](chapters/10-sql-for-ai-engineers.md) | 【加分】 | 值用參數化、名稱用白名單、LLM 產生的 SQL 用唯讀連線 + 驗證 | ⬜ |

| 其他檔案 | 內容 |
|---|---|
| [cheatsheet.md](cheatsheet.md) | 一頁小抄：子句順序、五個聚合函式、四種 JOIN、`NULL` 規則、`WHERE` vs `HAVING`、五個最常犯的錯誤 |
| [mock-interview.md](mock-interview.md) | 模擬題庫 30 題，依章節分組，每題有參考解答、評分重點、追問、20 秒口答 |
| [dialects.md](dialects.md) | SQLite / MySQL / PostgreSQL / SQL Server 的寫法差異（取前 N 筆、字串串接、日期函式等） |

## 學習順序

### 只有一晚（約 3 小時）

先保住【必考】的經典題，再補最常見的陷阱。

| 時間 | 讀什麼 |
|---|---|
| 20 分 | [cheatsheet.md](cheatsheet.md) 整頁，順便建好資料庫 |
| 60 分 | [第 8 章 經典題型](chapters/08-classic-problems.md)：7 題每題都自己跑一次 |
| 50 分 | 第 2、3、4 章：只看「常見陷阱」和「20 秒口答」 |
| 30 分 | [mock-interview.md](mock-interview.md) 的 Q3–Q12、Q21–Q24：只看題目，自己講出答案再對照 |
| 20 分 | 再看一次 cheatsheet 的「五個最常犯的錯誤」 |

### 三天

| 天 | 讀什麼 |
|---|---|
| 第 1 天 | 第 1–4 章（全部【必考】）：每章讀完做練習題 |
| 第 2 天 | 第 5–8 章：第 8 章的 7 題要能不看答案寫出來 |
| 第 3 天 | 第 9–10 章的 20 秒口答、[dialects.md](dialects.md) 總表、[mock-interview.md](mock-interview.md) 30 題全部講一輪，最後看 cheatsheet |

### 一週

| 天 | 讀什麼 |
|---|---|
| 第 1 天 | 第 1、2 章 + 練習題 |
| 第 2 天 | 第 3、4 章 + 練習題 |
| 第 3 天 | 第 5、6 章 + 練習題 |
| 第 4 天 | 第 7、8 章 + 練習題，第 8 章每題用兩種寫法 |
| 第 5 天 | 第 9、10 章 + [dialects.md](dialects.md) |
| 第 6 天 | [mock-interview.md](mock-interview.md) 30 題：計時、出聲講，再對照每題的 20 秒口答 |
| 第 7 天 | 重做狀態是 🟨 的章節練習題和模擬題，最後看 cheatsheet |

## 每章的結構

| 段落 | 內容 |
|---|---|
| **一句話重點** | 這章最精簡的結論，複習時先看這行 |
| **語法與最小範例** | 語法骨架 + 最小可執行範例，每個考點標上【必考】【常考】【加分】 |
| **實際執行的例子** | 用練習資料庫跑的較完整例子，附真實結果 |
| **常見陷阱** | 先給錯誤寫法和它的結果或錯誤訊息，再給正確寫法 |
| **面試追問鏈** | 每個主問題後面接 2–3 個可能的追問，都有答案 |
| **20 秒口答** | 每個考點一個面試官的問題，下面接一段約 20 秒的回答，照「定義 → 為什麼 / 差在哪 → 例子」；先看問題自己講，再對照 |
| **練習題** | 5 題由易到難，答案摺在 `<details>` 裡 |

## 驗證：verify.py

```bash
python3 scripts/verify.py              # 檢查全部教材：SQL 有錯、或輸出和文件不同就失敗
python3 scripts/verify.py --update     # 用真實執行結果重寫文件中的結果表格
python3 scripts/verify.py chapters/03-join.md   # 只檢查某個檔案
```

- 每次執行都從 `data/seed.sql` 在記憶體裡重建資料庫，不會動到你的 `data/practice.db`；每個 SQL 區塊都在獨立的複本上跑，所以 `DELETE`、`DROP` 的示範不會互相影響。
- 每個 ` ```sql ` 區塊都會執行；有回傳資料的區塊，後面接的 `<!-- output -->` … `<!-- /output -->` 必須和真實結果一字不差。
- 區塊前可以加標記：
  - `<!-- verify: error -->`：這段 SQL 必須報錯，文件裡貼的是真實的錯誤訊息。
  - `<!-- verify: skip -->`：不執行，用於其他資料庫的語法和每天結果不同的查詢。
  - `<!-- verify: run -->`：執行 ` ```python ` 區塊，比對它印出來的內容。
- 文件中的錯誤訊息來自 Python 的 `sqlite3` 模組。在 `sqlite3` 命令列裡執行時，訊息內容相同，但會多一個前綴（例如 `in prepare,` 或 `Parse error:`）和標示錯誤位置的箭頭。
- 浮點數的顯示方式和 `sqlite3` 命令列一致（15 位有效數字）。

## 目錄結構

```text
.
├── README.md               # 導覽、練習資料庫、學習順序
├── cheatsheet.md           # 一頁小抄
├── mock-interview.md       # 模擬題庫 30 題
├── dialects.md             # 方言差異
├── chapters/               # 第 1–10 章
├── data/seed.sql           # 建立練習資料庫
└── scripts/verify.py       # 驗證所有 SQL 區塊
```
