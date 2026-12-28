# SQL 基礎快速上手

> **看到題目 → 先問同分、NULL、空結果 → 選對工具 → 寫出 SQL → 用 20 秒口答講清楚**

這份教材是為了 AI 應用工程師的技術一面準備的，SQL 難度是基礎到中等，不是 DBA 等級。全部章節共用同一份小小的練習資料庫（13 位員工），每段 SQL 都實際跑過，文件中的結果表格是真實輸出（由 [`scripts/verify.py`](../scripts/verify.py) 產生和檢查）。

## 怎麼使用

| 階段 | 做法 |
|---|---|
| **準備** | 照下面的[快速開始](#快速開始)建好資料庫，開一個 SQLite 視窗邊讀邊跑 |
| **學習** | 依[學習順序](#學習順序)讀章節。每個考點先看「題目」自己寫，再看「解法」；卡住就展開「說明」和「常見錯誤」。每章最後的練習題先自己寫，再展開答案 |
| **練口說** | 展開每個考點的「口答與追問」：先看面試官的問題自己講一次，控制在 20 秒內，再對照回答（第 9、10 章這類觀念題，口答直接看得到） |
| **模擬面試** | 照下面的[模擬面試](#模擬面試)：計時、出聲，照評分表打分 |
| **面試前 10 分鐘** | 看 [cheatsheet.md](cheatsheet.md) |
| **不知道對方用哪個資料庫** | 看 [dialects.md](dialects.md) 的總表 |

## 快速開始

需要 SQLite 3.44.0 以上，Python 3.8 以上（只有跑驗證腳本時需要）。結果表格在 SQLite 3.51.0 和 3.50.4 都驗證過，兩者的結果相同。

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
| 沒有部門的員工 | Mike Kuo（`dept_id` 是 `NULL`） | LEFT JOIN（3.1）、`NOT IN` 陷阱（4.6） |
| 沒有員工的部門 | Legal | 反連接（3.3）、`COUNT(*)` vs `COUNT(欄位)`（4.3、8.6） |
| 沒有主管的員工 | Alice Chen（`manager_id` 是 `NULL`） | Self join 要用 LEFT JOIN（3.5）、`NOT IN` 陷阱（8.4） |
| 相同薪水 | Bob = Carol = 120000；Ivy = Jack = 90000（Sales 最高薪同分） | `LIMIT` 切掉同分（1.6）、`RANK` vs `DENSE_RANK`（7.2）、第二高（8.1）、每組最大值（8.2） |
| 薪水是 `NULL` | Henry Tsai | 三值邏輯（4.2）、`AVG` 的分母（4.4） |
| 主管關係 | Grace 薪水比主管 Frank 高；Carol、Jack 和主管同薪 | Self join、`>` vs `>=`（8.5） |
| 重複資料 | `emp_id` 10 和 13：Kevin Yang 被匯入兩次（姓名、email 都一樣） | 找重複、刪除重複（8.3） |
| 部門只有一個人 | HR 只有 Lily | 「沒有第二高」（8.1） |
| 沒有負責人的專案 | RAG Chatbot（`lead_id` 是 `NULL`） | 三表 JOIN（3.6）、`NOT IN` 陷阱（第 4 章練習 5） |
| 到職日期 | 2018 – 2024，兩個 Kevin 同一天 | 日期條件（1.3）、累計加總的同值問題（7.5） |

<details>
<summary>完整資料（建好資料庫後自己跑一次，會得到一樣的結果）</summary>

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

</details>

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
| 8 | [經典題型](chapters/08-classic-problems.md) | 【必考】 | 第二高、每組最大、重複、從未、高於主管、部門統計、前 N 名 | ⬜ |
| 9 | [觀念口答題](chapters/09-concepts.md) | 【常考】 | 主外鍵、索引代價、正規化、ACID、`DELETE`/`TRUNCATE`/`DROP`、View、DDL/DML、SQL vs NoSQL | ⬜ |
| 10 | [AI 應用工程師會被延伸問的 SQL](chapters/10-sql-for-ai-engineers.md) | 【加分】 | 值用參數化、名稱用白名單、LLM 產生的 SQL 用唯讀連線 + 驗證 | ⬜ |

| 其他檔案 | 內容 |
|---|---|
| [cheatsheet.md](cheatsheet.md) | 一頁小抄：子句順序、五個聚合函式、四種 JOIN、`NULL` 規則、`WHERE` vs `HAVING`、五個最常犯的錯誤、題型 → 工具 |
| [dialects.md](dialects.md) | SQLite / MySQL / PostgreSQL / SQL Server 的寫法差異（取前 N 筆、字串串接、日期函式等） |

## 學習順序

### 只有一晚（約 3 小時）

先保住【必考】的經典題和最常犯的錯誤。

| 時間 | 讀什麼 |
|---|---|
| 20 分 | [cheatsheet.md](cheatsheet.md) 整頁，順便建好資料庫 |
| 60 分 | [第 8 章 經典題型](chapters/08-classic-problems.md)：7 題每題先自己寫、自己跑，再看解法；展開「先問清楚」 |
| 50 分 | 第 2、3、4 章：每個考點看題目和解法，展開「常見錯誤」和「口答與追問」 |
| 30 分 | [模擬面試](#模擬面試)的 M3–M12、M21–M24：只看題目，出聲講出答案再對照 |
| 20 分 | 再看一次 cheatsheet 的「五個最常犯的錯誤」 |

### 三天

| 天 | 讀什麼 |
|---|---|
| 第 1 天 | 第 1–4 章（全部【必考】）：每個考點先看題目自己寫，再看解法；每章做練習題 |
| 第 2 天 | 第 5–8 章：第 8 章的 7 題要能不看解法寫出來 |
| 第 3 天 | 第 9–10 章的口答、[dialects.md](dialects.md) 總表、[模擬面試](#模擬面試)題單全部講一輪，最後看 cheatsheet |

### 一週

| 天 | 讀什麼 |
|---|---|
| 第 1 天 | 第 1、2 章 + 練習題 |
| 第 2 天 | 第 3、4 章 + 練習題 |
| 第 3 天 | 第 5、6 章 + 練習題 |
| 第 4 天 | 第 7、8 章 + 練習題，第 8 章每題用兩種寫法 |
| 第 5 天 | 第 9、10 章 + [dialects.md](dialects.md) |
| 第 6 天 | [模擬面試](#模擬面試)題單 30 題：計時、出聲講，照評分表打分 |
| 第 7 天 | 重做狀態是 🟨 的章節和模擬題，最後看 cheatsheet |

## 模擬面試

計時、**出聲**：每題先複述題目、問清楚同分、`NULL`、沒有資料時回傳什麼，再寫 SQL（寫在紙上或 `sqlite3` 互動模式裡）；寫完用練習資料庫跑一次，對照「對應」連到的答案，最後照評分表打分。主管可能的追問在各考點的「口答與追問」摺疊裡。**模擬一場（約 45 分）**：M1–M24 抽 4 題、M25–M30 抽 2 題；沒有人陪就錄音，聽自己有沒有停太久。

評分表（每項 0–2 分，滿分 12）：

| 項目 | 2 分 | 1 分 | 0 分 |
|---|---|---|---|
| 確認需求 | 主動問同分、`NULL`、沒有資料時回傳什麼 | 被問才確認 | 直接開始寫 |
| 正確性 | 一次寫對，或自己找到並修好錯誤 | 被提醒後修好 | 有錯沒發現 |
| 用資料驗證 | 拿埋好的情況（Mike、Legal、Henry、同分）檢查結果和列數 | 只看一般情況 | 沒有驗證 |
| 講得出為什麼 | 用執行順序、三值邏輯解釋寫法；知道哪裡各資料庫不同 | 知道規則但說不出原因 | 背答案 |
| 可讀性 | 每個欄位加表別名、CTE 拆步驟、排版清楚 | 能讀但混亂 | 很難讀 |
| 溝通 | 先講做法、邊寫邊講，口答 20 秒內講完重點 | 寫完才解釋 | 從頭到尾沒說話 |

題單：

| # | 題目 | 對應 |
|---|---|---|
| M1 | 條件組合與多欄排序 | [第 1 章練習 4](chapters/01-query-basics.md#練習題) |
| M2 | `LIKE` 與大小寫 | [1.3 IN / BETWEEN / LIKE](chapters/01-query-basics.md#13-in--between--like必考) |
| M3 | `GROUP BY` + `HAVING` | [2.3 HAVING](chapters/02-aggregation-grouping.md#23-having必考) |
| M4 | `WHERE` 和 `HAVING` 一起用 | [2.4 WHERE vs HAVING](chapters/02-aggregation-grouping.md#24-where-vs-having必考)、[第 2 章練習 5](chapters/02-aggregation-grouping.md#練習題) |
| M5 | 看 SQL 找問題：非聚合欄位 | [2.7 SELECT 裡放了不在 GROUP BY 的欄位](chapters/02-aggregation-grouping.md#27-select-裡放了不在-group-by-的欄位常考) |
| M6 | 多表 JOIN：專案、部門、負責人、負責人的主管 | [第 3 章練習 3](chapters/03-join.md#練習題) |
| M7 | 條件放 `ON` 還是 `WHERE` | [3.4 條件放 ON 還是 WHERE](chapters/03-join.md#34-條件放-on-還是-where必考) |
| M8 | 從沒擔任主管的員工 | [8.4 從沒擔任主管的員工](chapters/08-classic-problems.md#84-從沒擔任主管的員工必考) |
| M9 | 看 SQL 找問題：JOIN 之後數字被放大 | [3.7 JOIN 造成列數膨脹](chapters/03-join.md#37-join-造成列數膨脹常考) |
| M10 | 薪水「不是某個值」的人數，Henry 算不算 | [第 4 章練習 4](chapters/04-null.md#練習題) |
| M11 | 計算缺值比例 | [第 4 章練習 3](chapters/04-null.md#練習題) |
| M12 | `NOT IN` vs `NOT EXISTS` | [4.6 NOT IN 遇到 NULL](chapters/04-null.md#46-not-in-遇到-null必考) |
| M13 | 高於全公司平均、但不是部門最高薪 | [第 5 章練習 3](chapters/05-subquery-cte.md#練習題) |
| M14 | 用 CTE 拆步驟：部門薪水佔比 | [5.5 WITH（CTE）](chapters/05-subquery-cte.md#55-withcte常考) |
| M15 | `IN` vs `EXISTS` | [5.2 IN vs EXISTS](chapters/05-subquery-cte.md#52-in-vs-exists常考) |
| M16 | 用 `CASE` 依年資分組統計 | [第 6 章練習 1](chapters/06-case-set-operations.md#練習題) |
| M17 | 加上合計列 | [第 6 章練習 4](chapters/06-case-set-operations.md#練習題) |
| M18 | 三種排名函式 | [7.2 ROW_NUMBER / RANK / DENSE_RANK](chapters/07-window-functions.md#72-row_number--rank--dense_rank常考) |
| M19 | 佔部門的比例與部門內排名 | [第 7 章練習 3](chapters/07-window-functions.md#練習題) |
| M20 | 分組累計 | [第 7 章練習 4](chapters/07-window-functions.md#練習題) |
| M21 | 第 N 高的薪水 | [8.1 第二高的薪水](chapters/08-classic-problems.md#81-第二高的薪水必考)、[第 8 章練習 1](chapters/08-classic-problems.md#練習題) |
| M22 | 每個部門前 2 高 | [7.4 每個部門薪水前 N 名](chapters/07-window-functions.md#74-每個部門薪水前-n-名常考) |
| M23 | 刪除重複資料 | [8.3 找出重複的資料](chapters/08-classic-problems.md#83-找出重複的資料必考) |
| M24 | 主管的團隊統計 | [第 3 章練習 4](chapters/03-join.md#練習題) |
| M25 | 索引為什麼沒用到 | [9.2 索引是什麼、代價是什麼](chapters/09-concepts.md#92-索引是什麼代價是什麼常考) |
| M26 | 交易與 ACID | [9.4 交易與 ACID](chapters/09-concepts.md#94-交易與-acid常考) |
| M27 | `DELETE` / `TRUNCATE` / `DROP` | [9.5 DELETE / TRUNCATE / DROP](chapters/09-concepts.md#95-delete--truncate--drop常考) |
| M28 | 正規化 | [9.3 正規化的目的](chapters/09-concepts.md#93-正規化的目的常考) |
| M29 | Text-to-SQL 的安全 | [10.3 Text-to-SQL 的流程與風險](chapters/10-sql-for-ai-engineers.md#103-text-to-sql-的流程與風險加分) |
| M30 | 看程式碼找問題：拼字串和排序欄位 | [第 10 章練習 2](chapters/10-sql-for-ai-engineers.md#練習題) |

## 每個考點的結構

每章開頭是「一句話重點」和考點索引表，接著每個考點一節（`## N.M 標題【優先級】`），最後是練習題。

| 部分 | 內容 |
|---|---|
| 題目 | 要寫的查詢；觀念題是面試官的問題 |
| 解法 | 只有 SQL（或 Python）和實際執行的結果，有好幾種寫法時一個一個列 |
| ▶ 先問清楚 | 會影響寫法、該先問面試官的事（同分、`NULL`、沒有資料時），以及沒得問時的假設（有的考點才有） |
| ▶ 說明 | 為什麼這樣寫、規則、對照表、版本需求；方言差異只留一行並連到 dialects.md |
| ▶ 常見錯誤 | 錯的寫法和它實際跑出來的結果或錯誤訊息，以及為什麼錯；正確寫法就是上面的解法（有的考點才有） |
| ▶ 口答與追問 | 面試官的問題和一段約 20 秒的回答（定義 → 為什麼 / 差在哪 → 例子），接著是說明裡沒講到的追問 |

觀念題（第 9 章、10.3、10.4，以及 2.5、2.7、4.2）沒有要寫的查詢，改成「題目 → 口答 → 示範」：口答直接看得到，示範是能在 SQLite 跑的例子（有才放），下面摺「說明」「常見錯誤」「追問」。4.7、6.4 這兩個【加分】考點沒有口答，只摺說明（和追問）。

▶ 的部分都摺在 `<details>` 裡，點開才看得到。練習題的答案每題各自摺起來，先自己寫再看。

## 驗證：verify.py

```bash
python3 scripts/verify.py              # 檢查全部教材：SQL 有錯、輸出和文件不同、版面不對、連結壞掉就失敗
python3 scripts/verify.py --update     # 用真實執行結果重寫文件中的結果表格
python3 scripts/verify.py chapters/03-join.md   # 只檢查某個檔案
```

- 每次執行都從 `data/seed.sql` 在記憶體裡重建資料庫，不會動到你的 `data/practice.db`；每個 SQL 區塊都在獨立的複本上跑，所以 `DELETE`、`DROP` 的示範不會互相影響。
- 每個 ` ```sql ` 區塊都會執行；有回傳資料的區塊，後面接的 `<!-- output -->` … `<!-- /output -->` 必須和真實結果一字不差。
- 區塊前可以加標記：
  - `<!-- verify: error -->`：這段 SQL 必須報錯，文件裡貼的是真實的錯誤訊息。
  - `<!-- verify: skip -->`：不執行，用於其他資料庫的語法和每天結果不同的查詢。
  - `<!-- verify: run -->`：執行 ` ```python ` 區塊，比對它印出來的內容。
- 章節版面：章標題和優先級、只有一段一句話重點、考點索引表要和各考點的編號、標題、優先級、錨點一致、考點從 1 連續編號、「題目 → 解法」（或「題目 → 口答 → 示範」）、解法裡只有程式和結果、摺疊的名稱和順序、練習題的編號和答案摺疊。
- 所有檔案的相對連結都要指到存在的檔案，`#錨點` 要指到存在的標題（照 GitHub 產生錨點的規則）。
- 文件中的錯誤訊息來自 Python 的 `sqlite3` 模組。在 `sqlite3` 命令列裡執行時，訊息內容相同，但會多一個前綴（例如 `in prepare,` 或 `Parse error:`）和標示錯誤位置的箭頭。
- 浮點數的顯示方式和 `sqlite3` 命令列一致（15 位有效數字）。

## 目錄結構

```text
.
├── README.md               # 導覽、練習資料庫、學習順序、模擬面試
├── cheatsheet.md           # 一頁小抄
├── dialects.md             # 方言差異
├── chapters/               # 第 1–10 章：每個考點的題目、解法和摺起來的說明
├── data/seed.sql           # 建立練習資料庫
└── scripts/verify.py       # 驗證 SQL 結果、章節版面和連結
```
