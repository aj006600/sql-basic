# SQL 面試小抄

> 面試前 10 分鐘看這一頁。細節在各章，方言差異在 [dialects.md](dialects.md)。

## 1. 子句順序

| 書寫順序 | SELECT | FROM / JOIN | WHERE | GROUP BY | HAVING | ORDER BY | LIMIT |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **執行順序** | **5** | **1** | **2** | **3** | **4** | **6** | **7** |

口訣：**From → Where → Group → Having → Select → Order → Limit**。後面的步驟才看得到前面的結果：

- `WHERE` 看不到聚合、也看不到 `SELECT` 的別名。
- `ORDER BY` 都看得到。
- 視窗函式在 `SELECT` 才算，要篩選就得包一層子查詢。

## 2. 五個聚合函式

| 函式 | 作用 | `NULL` | 沒有任何值時 |
|---|---|---|---|
| `COUNT(*)` | 列數 | 照算 | 0 |
| `COUNT(col)` | 非 `NULL` 的個數 | 跳過 | 0 |
| `SUM(col)` | 加總 | 跳過 | `NULL` → 用 `COALESCE(SUM(col), 0)` |
| `AVG(col)` | 平均（分母不含 `NULL`） | 跳過 | `NULL` |
| `MAX` / `MIN` | 最大 / 最小（數字、字串、日期） | 跳過 | `NULL` |

## 3. 四種 JOIN

| JOIN | 留下 | 對不到的那邊 |
|---|---|---|
| `INNER JOIN` | 兩邊都配對成功的列 | 丟掉 |
| `LEFT JOIN` | 左表全部 | 右表欄位補 `NULL` |
| `RIGHT JOIN` | 右表全部（= 換邊的 LEFT JOIN） | 左表欄位補 `NULL` |
| `FULL OUTER JOIN` | 兩邊全部 | 哪邊對不到補哪邊（MySQL 沒有 → `LEFT JOIN` + `UNION ALL` 右表對不到的列） |

- 反連接（找「沒有」）：`LEFT JOIN ... WHERE 右表.主鍵 IS NULL`，或 `NOT EXISTS`。
- 一對多 JOIN 會**複製列**，之後的 `SUM` / `COUNT` 會被放大：先聚合再 JOIN。
- LEFT JOIN 後數右表筆數用 `COUNT(右表.主鍵)`，不是 `COUNT(*)`。

## 4. NULL 規則

- `NULL` = 不知道。和它比較（`=`、`<>`、`>`）結果都是 UNKNOWN，`WHERE` 只留 TRUE。
- 判斷用 `IS NULL` / `IS NOT NULL`；取代用 `COALESCE(x, 預設值)`。
- `NULL` 參與運算或 `||` 串接 → 結果是 `NULL`。
- `GROUP BY`、`DISTINCT` 把所有 `NULL` 當成同一組。
- `CASE WHEN x < 10 ... ELSE ...`：`x` 是 `NULL` 會掉進 `ELSE`。
- 排序：SQLite / MySQL / SQL Server 的 `ASC` 把 `NULL` 放最前，PostgreSQL 放最後。

## 5. WHERE vs HAVING

| | `WHERE` | `HAVING` |
|---|---|---|
| 篩什麼 | 列（分組**前**） | 組（分組**後**） |
| 聚合函式 | ❌ | ✅ |
| 一句話 | 誰參加計算 | 算完哪些組留下 |

和聚合無關的條件放 `WHERE`。

## 6. 五個最常犯的錯誤

| # | ❌ 錯誤 | 一句話提醒 |
|---|---|---|
| 1 | `WHERE COUNT(*) > 1`、`WHERE annual > 100`（`annual` 是 `SELECT` 別名） | `WHERE` 比 `GROUP BY` 和 `SELECT` 都早執行：聚合條件改 `HAVING`，別名改寫成運算式或包子查詢（SQLite 允許別名，其他資料庫會報錯） |
| 2 | `SELECT dept_id, name, MAX(salary) ... GROUP BY dept_id` | `SELECT` 只能放分組欄位和聚合函式；要「每組最大的是誰」用子查詢 JOIN 回來或 `RANK()`（SQLite 不報錯但值不可靠） |
| 3 | `WHERE salary = NULL` | 永遠 0 列，要寫 `IS NULL` |
| 4 | `WHERE id NOT IN (SELECT col FROM t)`，`col` 有 `NULL` | 子查詢有一個 `NULL` 就回傳 0 列：改用 `NOT EXISTS` |
| 5 | `LEFT JOIN b ... WHERE b.col = 'x'` | `WHERE` 把補 `NULL` 的列篩掉，等於 INNER JOIN：右表條件放進 `ON` |

## 7. 題型 → 工具

| 看到題目在問 | 想到 | 例題 |
|---|---|---|
| 第 N 高 / 第 N 大的「值」 | `DISTINCT` + `ORDER BY` + `LIMIT 1 OFFSET N-1`，包成純量子查詢；或 `DENSE_RANK() = N` | [8.1](chapters/08-classic-problems.md#81-第二高的薪水必考) |
| 每組的最大 / 最小「是誰」 | 子查詢算出每組最大值再 JOIN 回來；或 `RANK() OVER (PARTITION BY ...) = 1` | [8.2](chapters/08-classic-problems.md#82-每個部門薪水最高的人必考) |
| 重複 | `GROUP BY 欄位 HAVING COUNT(*) > 1` | [8.3](chapters/08-classic-problems.md#83-找出重複的資料必考) |
| 沒有 / 從未 | `NOT EXISTS`、`LEFT JOIN ... WHERE 右表主鍵 IS NULL` | [8.4](chapters/08-classic-problems.md#84-從沒擔任主管的員工必考) |
| 和「同一張表的另一列」比較（主管、前一天） | Self join（或 `LAG`） | [8.5](chapters/08-classic-problems.md#85-薪水高於自己主管的員工必考) |
| 每組的統計，沒有資料的組也要列 | 從「組」那張表 `LEFT JOIN`，`COUNT(右表主鍵)` | [8.6](chapters/08-classic-problems.md#86-每個部門人數與平均薪水必考) |
| 每組前 N 名 | CTE 裡算排名，外層 `WHERE rnk <= N` | [7.4](chapters/07-window-functions.md#74-每個部門薪水前-n-名常考) |
