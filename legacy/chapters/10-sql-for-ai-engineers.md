# 第 10 章 AI 應用工程師會被延伸問的 SQL【加分】

> **一句話重點**：AI 應用把 SQL 交給**使用者輸入**或**模型產生**時，安全靠三層：值用**參數化**、名稱用**白名單**、整段由 LLM 產生的 SQL 用**唯讀連線 + 檢查 + 結果驗證**。本章的 Python 範例只用標準函式庫的 `sqlite3`，都由 `scripts/verify.py` 實際執行（工作目錄裡有 `data/practice.db`），輸出是真實結果。

| # | 考點 | 優先級 | 一句話 |
|---|---|---|---|
| 10.1 | [Python 連資料庫的基本寫法](#101-python-連資料庫的基本寫法加分) | 【加分】 | `connect` → `execute(SQL, 參數)` → `fetchall` → `commit` → `close` |
| 10.2 | [SQL injection 與參數化查詢](#102-sql-injection-與參數化查詢加分) | 【加分】 | 值用參數，名稱用白名單，不要自己拼字串 |
| 10.3 | [Text-to-SQL 的流程與風險](#103-text-to-sql-的流程與風險加分) | 【加分】 | 給 schema、只允許單一 `SELECT`、唯讀帳號執行、驗證結果 |
| 10.4 | [向量資料庫 vs 關聯式資料庫](#104-向量資料庫-vs-關聯式資料庫加分) | 【加分】 | 精確條件和交易用關聯式，語意相似度用向量；RAG 常兩個一起用 |

---

## 10.1 Python 連資料庫的基本寫法【加分】

### 題目

用 Python 查出 Engineering（`dept_id = 1`）薪水 10 萬以上的人；再把 Henry（`emp_id = 7`）的薪水改成 80000，確認有寫進去。

### 解法

<!-- verify: run -->
```python
import sqlite3

conn = sqlite3.connect("data/practice.db")
conn.row_factory = sqlite3.Row        # 每一列可以用欄位名稱取值

cur = conn.execute(
    "SELECT name, salary FROM employees "
    "WHERE dept_id = :dept AND salary >= :min_salary ORDER BY salary DESC",
    {"dept": 1, "min_salary": 100000},
)
for row in cur.fetchall():
    print(row["name"], row["salary"])

with conn:                            # 區塊成功就 COMMIT，丟出例外就 ROLLBACK
    conn.execute("UPDATE employees SET salary = ? WHERE emp_id = ?", (80000, 7))

print("Henry:", conn.execute("SELECT salary FROM employees WHERE emp_id = 7").fetchone()[0])
conn.close()                          # with conn 不會幫你關連線
```

<!-- output -->
```text
Alice Chen 150000
Bob Lin 120000
Carol Wu 120000
Henry: 80000
```
<!-- /output -->

<details>
<summary>說明</summary>

```text
connect() → execute(SQL, 參數) → fetchall() / fetchone() → commit() → close()
```

| 重點 | 說明 |
|---|---|
| 參數 | `?`（位置）或 `:name`（名稱），值放在第二個參數，**不要自己拼字串**（10.2） |
| 交易 | 修改資料後要 `commit()`；`with conn:` 會自動 commit / rollback，但**不會關閉連線**（Python 官方文件的說明） |
| 其他驅動 | 介面一樣（DB-API），但佔位符號不同：psycopg（PostgreSQL）和 mysql-connector 用 `%s` / `%(name)s`，pyodbc（SQL Server 常用）用 `?` |
| 常見工具 | 分析時常用 pandas 的 `read_sql_query`，應用程式常用 SQLAlchemy；底層一樣是參數化查詢 |

</details>

<details>
<summary>常見錯誤</summary>

**修改資料後忘了 `commit`**

<!-- verify: run -->
```python
import sqlite3

conn = sqlite3.connect("data/practice.db")
conn.execute("UPDATE employees SET salary = 0 WHERE emp_id = 1")
conn.close()                                   # 沒有 commit 就關掉

conn = sqlite3.connect("data/practice.db")
print(conn.execute("SELECT salary FROM employees WHERE emp_id = 1").fetchone()[0])
```

<!-- output -->
```text
150000
```
<!-- /output -->

Alice 的薪水還是 150000：Python 的 `sqlite3` 在 `UPDATE` 前自動開了交易，沒有 `commit()` 就關閉連線，修改就被丟掉了。

</details>

<details>
<summary>口答與追問</summary>

**面試官：Python 怎麼連資料庫？要注意什麼？**

Python 連資料庫是用 DB API 的驅動，連線、執行帶參數的 SQL、取回結果，改資料後要 commit，最後關閉連線。要注意沒 commit 就關閉會丟掉修改，而且參數只能代入值，不能代入欄位名稱。例如動態排序欄位，我會先用白名單檢查。

- 追問：Web 服務每個請求都開新連線好嗎？→ 建立連線有成本，通常用連線池（connection pool）重複使用連線。

</details>

---

## 10.2 SQL injection 與參數化查詢【加分】

### 題目

使用者在姓名搜尋框輸入 `nobody' OR '1'='1`。把輸入直接拼進 SQL 和用參數化查詢，各會查到幾筆？

### 解法

<!-- verify: run -->
```python
import sqlite3

conn = sqlite3.connect("data/practice.db")
user_input = "nobody' OR '1'='1"

# ❌ 字串拼接：輸入裡的引號把條件改掉了
sql = f"SELECT name FROM employees WHERE name = '{user_input}'"
print(sql)
print("string formatting:", len(conn.execute(sql).fetchall()), "rows")

# ✅ 參數化：輸入只會被當成一個值
rows = conn.execute("SELECT name FROM employees WHERE name = ?", (user_input,)).fetchall()
print("parameterized:", len(rows), "rows")
```

<!-- output -->
```text
SELECT name FROM employees WHERE name = 'nobody' OR '1'='1'
string formatting: 13 rows
parameterized: 0 rows
```
<!-- /output -->

<details>
<summary>說明</summary>

SQL injection：把使用者輸入**直接拼進 SQL 字串**，輸入就有機會變成 SQL 的一部分。拼接後的條件變成 `name = 'nobody' OR '1'='1'`，永遠成立，13 個人全部被查出來。參數化時，SQL 和值是**分開**交給資料庫的：資料庫先解析好 SQL 的結構，值只會被填進 `?` 的位置，不可能再改變結構。不管輸入看起來多無害（例如只是一個 id），一律用參數。

</details>

<details>
<summary>常見錯誤</summary>

**想用參數代入欄位名稱**

`?` 只能代表「值」，不能代表欄位名稱或表名：

<!-- verify: run -->
```python
import sqlite3

conn = sqlite3.connect("data/practice.db")
rows = conn.execute("SELECT name FROM employees ORDER BY ? DESC LIMIT 3", ("salary",)).fetchall()
print(rows)
```

<!-- output -->
```text
[('Alice Chen',), ('Bob Lin',), ('Carol Wu',)]
```
<!-- /output -->

不會報錯，但結果不是薪水最高的三個人：這等於「依常數字串 `'salary'` 排序」，每一列都一樣，順序沒有意義。欄位名稱要用**白名單**：

<!-- verify: run -->
```python
import sqlite3

SORTABLE = {"salary", "hire_date", "name"}

def top3(conn, order_by):
    if order_by not in SORTABLE:
        raise ValueError(f"cannot sort by {order_by!r}")
    sql = f"SELECT name FROM employees WHERE {order_by} IS NOT NULL ORDER BY {order_by} DESC LIMIT 3"
    return conn.execute(sql).fetchall()

conn = sqlite3.connect("data/practice.db")
print(top3(conn, "salary"))
try:
    top3(conn, "salary; DROP TABLE employees")
except ValueError as exc:
    print("rejected:", exc)
```

<!-- output -->
```text
[('Alice Chen',), ('Grace Liu',), ('Bob Lin',)]
rejected: cannot sort by 'salary; DROP TABLE employees'
```
<!-- /output -->

</details>

<details>
<summary>口答與追問</summary>

**面試官：什麼是 SQL injection？怎麼防？**

SQL injection 是把使用者輸入直接拼進 SQL 字串，輸入就可能改變查詢的結構。參數化把 SQL 和值分開交給資料庫，值只會被當成資料。例如輸入單引號加 OR 一等於一，拼接會查出所有人，參數化則一筆都查不到。

- 追問：用 ORM 就一定安全嗎？→ ORM 一般的查詢會參數化，但只要用了 raw SQL 又自己拼字串，一樣有風險。
- 追問：除了參數化還有什麼？→ 最小權限的資料庫帳號、輸入驗證、錯誤訊息不要直接回傳給使用者。

</details>

---

## 10.3 Text-to-SQL 的流程與風險【加分】

### 題目

面試官：你在做一個內部的 Text-to-SQL 工具，讓同事用自然語言查資料。讓模型產生 SQL 再執行，你會怎麼確保它不傷害資料庫、也不給出錯的答案？

### 口答

Text-to-SQL 是給模型 schema 產生 SQL，檢查只允許單一查詢並限制筆數，再用唯讀帳號執行、驗證結果。最大的風險是 SQL 能跑但答案錯，以及模型被誘導去改資料。所以唯讀權限是最後防線，再用已知答案的測試題評估。

### 示範

**步驟 1：從資料庫直接產生 schema 描述，放進 prompt（SQLite 會保留建表時的原文，連欄位後面的註解都在）**

<!-- verify: run -->
```python
import sqlite3

conn = sqlite3.connect("data/practice.db")
rows = conn.execute(
    "SELECT sql FROM sqlite_master WHERE type = 'table' AND name IN ('departments', 'employees')"
).fetchall()
print("\n\n".join(r[0] for r in rows))
```

<!-- output -->
```text
CREATE TABLE departments (
    dept_id   INTEGER PRIMARY KEY,
    dept_name TEXT    NOT NULL,
    location  TEXT    NOT NULL
)

CREATE TABLE employees (
    emp_id     INTEGER PRIMARY KEY,
    name       TEXT    NOT NULL,
    email      TEXT    NOT NULL,          -- intentionally NOT UNIQUE: used to practise finding duplicates
    dept_id    INTEGER REFERENCES departments (dept_id),
    manager_id INTEGER REFERENCES employees (emp_id),
    salary     INTEGER,                   -- NULL = salary not set yet
    hire_date  TEXT    NOT NULL           -- ISO 8601 'YYYY-MM-DD'
)
```
<!-- /output -->

**步驟 3、4：執行模型產生的 SQL 時的最小防護**

<!-- verify: run -->
```python
import sqlite3

def run_readonly(generated_sql, limit=5):
    conn = sqlite3.connect("file:data/practice.db?mode=ro", uri=True)   # 唯讀連線
    try:
        stmt = generated_sql.strip().rstrip(";")
        if not stmt.lower().startswith(("select", "with")):
            raise ValueError("only SELECT queries are allowed")
        # 包成子查詢：只可能是一個查詢，同時限制回傳列數
        cur = conn.execute(f"SELECT * FROM ({stmt}) LIMIT ?", (limit,))
        return cur.fetchall()
    finally:
        conn.close()

tests = [
    "SELECT name, salary FROM employees ORDER BY salary DESC",
    "DROP TABLE employees",
    "SELECT 1; DROP TABLE employees",
    "WITH x AS (SELECT 1) DELETE FROM employees",
]
for sql in tests:
    try:
        print("OK     ", run_readonly(sql))
    except (ValueError, sqlite3.Error) as exc:
        print("BLOCKED", type(exc).__name__, "-", exc)

# 就算檢查被繞過，唯讀連線本身也拒絕寫入
ro = sqlite3.connect("file:data/practice.db?mode=ro", uri=True)
try:
    ro.execute("DELETE FROM employees")
except sqlite3.Error as exc:
    print("BLOCKED", type(exc).__name__, "-", exc)
```

<!-- output -->
```text
OK      [('Alice Chen', 150000), ('Grace Liu', 125000), ('Bob Lin', 120000), ('Carol Wu', 120000), ('Frank Huang', 110000)]
BLOCKED ValueError - only SELECT queries are allowed
BLOCKED OperationalError - near ";": syntax error
BLOCKED OperationalError - near "DELETE": syntax error
BLOCKED OperationalError - attempt to write a readonly database
```
<!-- /output -->

**步驟 5：把查詢結果交給 LLM 前先做基本檢查**

<!-- verify: run -->
```python
import sqlite3

conn = sqlite3.connect("data/practice.db")
cur = conn.execute(
    "SELECT d.dept_name, COUNT(e.emp_id) AS headcount, AVG(e.salary) AS avg_salary "
    "FROM departments d LEFT JOIN employees e ON e.dept_id = d.dept_id "
    "GROUP BY d.dept_id, d.dept_name"
)
columns = [d[0] for d in cur.description]
rows = cur.fetchall()

print("columns:", columns)
print("row count:", len(rows))
for col_idx, col in enumerate(columns):
    nulls = sum(1 for r in rows if r[col_idx] is None)
    if nulls:
        print(f"warning: {col} has {nulls} NULL value(s)")
```

<!-- output -->
```text
columns: ['dept_name', 'headcount', 'avg_salary']
row count: 5
warning: avg_salary has 1 NULL value(s)
```
<!-- /output -->

<details>
<summary>說明</summary>

| 步驟 | 做什麼 | 為什麼 |
|---|---|---|
| 1. 給 schema | 表、欄位、型別、外鍵、欄位說明、幾筆範例值、使用的資料庫方言 | 模型不知道你的表長怎樣，不給就會**編造欄位** |
| 2. 產生 SQL | 加上 few-shot 範例和商業定義（例如「在職」怎麼判斷） | 同一句話可以有多種解讀 |
| 3. 執行前檢查 | 只允許單一 `SELECT`、限制回傳列數、白名單資料表 | 擋掉 `DROP`、`DELETE` 和超大查詢 |
| 4. 唯讀執行 | **唯讀帳號 / 唯讀連線**、設定 timeout | 最後一道防線：就算檢查被繞過也寫不進去 |
| 5. 驗證結果 | 有沒有報錯、空結果、列數或數值是否合理；把 SQL 一起給使用者看 | 最危險的是「**能跑但答案錯**」 |

- 字串檢查只是第一層，很容易有漏洞；真正可靠的是**資料庫層的權限**：正式環境給 Text-to-SQL 一個只有 `SELECT` 權限、只看得到特定 View 的帳號（隱藏薪資、個資等敏感欄位）。
- 步驟 5 的 `avg_salary` 有 `NULL`（Legal 沒有員工）：交給模型解讀前就要知道，否則模型可能把它說成「平均薪水 0 元」。

</details>

<details>
<summary>常見錯誤</summary>

- **讓 LLM 用有寫入權限的帳號執行 SQL**：模型產生的 SQL 可能因為誤解、或被 prompt injection（使用者在問題裡藏指令）而包含 `DELETE`、`DROP`。字串檢查擋不住所有寫法，一定要用唯讀帳號 / 唯讀連線（上面的 `run_readonly`）。
- **只檢查「有沒有報錯」**：最常見的錯不是語法錯，而是**能跑但語意錯**：[3.7](03-join.md#37-join-造成列數膨脹常考) 的列數膨脹、[4.6](04-null.md#46-not-in-遇到-null必考) 的 `NOT IN` 遇到 `NULL`、LEFT JOIN 後用 `COUNT(*)`。這些在 Text-to-SQL 裡一樣會發生，所以要用已知答案的測試題評估、檢查結果是否合理，並把 SQL 顯示給使用者確認。

</details>

<details>
<summary>追問</summary>

- 追問：怎麼提升正確率？→ 欄位加上說明和範例值、提供 few-shot 範例、把資料庫的錯誤訊息回傳給模型讓它修正、schema 太大放不進 prompt 時先檢索相關的表再放進去。
- 追問：怎麼評估？→ 準備「問題 → 標準答案」的測試集，比對**執行結果**是否一致（而不是比 SQL 字串，因為同一題有很多種寫法）。
- 追問：使用者在問題裡藏指令（prompt injection）怎麼辦？→ 權限已經限制了能做的事；另外不要讓模型同時有寫入或對外發送的能力。

</details>

---

## 10.4 向量資料庫 vs 關聯式資料庫【加分】

### 題目

面試官：關聯式資料庫和向量資料庫差在哪？在 RAG 裡怎麼搭配？

### 口答

關聯式資料庫擅長精確條件、JOIN、聚合和交易，向量資料庫擅長用 embedding 找語意最接近的資料。兩者常在 RAG 裡一起用。例如段落向量放向量資料庫，權限和 metadata 放關聯式資料庫，查詢時先過濾權限再做相似度搜尋。

<details>
<summary>說明</summary>

| | 關聯式資料庫 | 向量資料庫 |
|---|---|---|
| 存什麼 | 結構化的列與欄 | 向量（embedding）+ metadata |
| 怎麼查 | 精確條件：`=`、範圍、JOIN、聚合 | **相似度**：找和查詢向量最接近的 k 筆（cosine、內積） |
| 索引 | B-tree 等 | 近似最近鄰（ANN）索引，例如 HNSW，用一點準確度換速度 |
| 一致性 | ACID 交易 | 依產品而定，通常以檢索速度為主 |
| 適合 | 訂單、使用者、權限、報表：「營收是多少」 | 語意搜尋、RAG 檢索、推薦：「哪些段落和這個問題意思接近」 |

實務上常一起用：RAG 的文件片段和向量放向量資料庫，使用者、權限、文件的 metadata 放關聯式資料庫，檢索時用 metadata 先過濾（例如只搜這個使用者看得到的文件）。不一定要另外架向量資料庫：PostgreSQL 裝 pgvector 擴充，就能在同一個資料庫裡做兩件事；資料量或延遲要求很高時，再考慮專門的向量資料庫。

</details>

---

## 練習題

**1.** 寫一個函式 `employees_in(conn, dept_id)`，用參數化查詢回傳該部門所有員工的姓名（依 `emp_id` 排序），並查詢 Sales（3）。

<details>
<summary>答案</summary>

<!-- verify: run -->
```python
import sqlite3

def employees_in(conn, dept_id):
    rows = conn.execute(
        "SELECT name FROM employees WHERE dept_id = ? ORDER BY emp_id", (dept_id,)
    ).fetchall()
    return [r[0] for r in rows]

conn = sqlite3.connect("data/practice.db")
print(employees_in(conn, 3))
```

<!-- output -->
```text
['Ivy Chang', 'Jack Wang', 'Kevin Yang', 'Kevin Yang']
```
<!-- /output -->

注意 `(dept_id,)` 的逗號：參數要是 tuple，只有一個值時也一樣。

</details>

**2.** 下面的 Python 函式有兩個問題，找出來並修正。

<!-- verify: skip (intentionally vulnerable example) -->
```python
def search(conn, keyword, sort_by):
    sql = f"SELECT name, salary FROM employees WHERE name LIKE '%{keyword}%' ORDER BY {sort_by}"
    return conn.execute(sql).fetchall()
```

<details>
<summary>答案</summary>

1. `keyword` 直接拼進 SQL → SQL injection，例如輸入 `' OR '1'='1' --` 就會改變查詢。值要用參數。
2. `sort_by` 是欄位名稱，**不能**用參數代入，也不能直接拼使用者輸入 → 用白名單。

<!-- verify: run -->
```python
import sqlite3

SORTABLE = {"name", "salary", "hire_date"}

def search(conn, keyword, sort_by):
    if sort_by not in SORTABLE:
        raise ValueError(f"cannot sort by {sort_by!r}")
    sql = f"SELECT name, salary FROM employees WHERE name LIKE ? ORDER BY {sort_by}"
    return conn.execute(sql, (f"%{keyword}%",)).fetchall()

conn = sqlite3.connect("data/practice.db")
print(search(conn, "an", "salary"))
print(search(conn, "' OR '1'='1' --", "name"))
try:
    search(conn, "a", "salary; DROP TABLE employees")
except ValueError as exc:
    print("rejected:", exc)
```

<!-- output -->
```text
[('Kevin Yang', 70000), ('Kevin Yang', 70000), ('Ivy Chang', 90000), ('Jack Wang', 90000), ('Frank Huang', 110000)]
[]
rejected: cannot sort by 'salary; DROP TABLE employees'
```
<!-- /output -->

惡意輸入在參數化後只是一個奇怪的關鍵字，查不到任何人；排序欄位不在白名單就直接拒絕。`%` 萬用字元放在參數值裡（`f"%{keyword}%"`），而不是寫在 SQL 字串裡。換成 PostgreSQL（psycopg）只要把佔位符號從 `?` 改成 `%s`；使用者輸入的 `%`、`_` 會被當成萬用字元，要先跳脫這兩個字元，再搭配 `ESCAPE`。

</details>

**3.** 把 10.2 常見錯誤裡的 `top3` 擴充成可以指定排序方向（`ASC` / `DESC`），方向也要用白名單。

<details>
<summary>答案</summary>

<!-- verify: run -->
```python
import sqlite3

SORTABLE = {"salary", "hire_date", "name"}
DIRECTIONS = {"asc": "ASC", "desc": "DESC"}

def top3(conn, order_by, direction="desc"):
    if order_by not in SORTABLE or direction.lower() not in DIRECTIONS:
        raise ValueError("invalid sort option")
    sql = (f"SELECT name, {order_by} FROM employees WHERE {order_by} IS NOT NULL "
           f"ORDER BY {order_by} {DIRECTIONS[direction.lower()]} LIMIT 3")
    return conn.execute(sql).fetchall()

conn = sqlite3.connect("data/practice.db")
print(top3(conn, "hire_date", "asc"))
print(top3(conn, "salary", "DESC"))
```

<!-- output -->
```text
[('Alice Chen', '2018-03-01'), ('Ivy Chang', '2018-08-08'), ('Bob Lin', '2019-07-15')]
[('Alice Chen', 150000), ('Grace Liu', 125000), ('Bob Lin', 120000)]
```
<!-- /output -->

</details>

**4.** 用唯讀連線嘗試新增一個部門，捕捉錯誤並印出錯誤訊息。

<details>
<summary>答案</summary>

<!-- verify: run -->
```python
import sqlite3

conn = sqlite3.connect("file:data/practice.db?mode=ro", uri=True)
try:
    conn.execute("INSERT INTO departments VALUES (6, 'Marketing', 'Taipei')")
except sqlite3.OperationalError as exc:
    print("write rejected:", exc)
```

<!-- output -->
```text
write rejected: attempt to write a readonly database
```
<!-- /output -->

</details>

**5.** 設計題：如果要讓 LLM 回答「每個部門的平均薪水是多少」，prompt 裡要放哪些資訊？執行完要檢查什麼？

<details>
<summary>答案</summary>

Prompt 裡放：

- 資料庫方言（SQLite），避免模型寫出其他資料庫的語法。
- 相關的表和欄位：`employees(dept_id, salary)`、`departments(dept_id, dept_name)`，以及外鍵關係。
- 欄位說明：`salary` 可能是 `NULL`，代表還沒設定。
- 商業定義：「平均薪水」要不要排除 `NULL`？沒有員工的部門要不要列？
- 一兩個問題 → SQL 的範例。

執行完檢查：

- 列數是否等於部門數（5），有沒有部門被 INNER JOIN 丟掉。
- 有沒有 `NULL`（Legal 的平均是 `NULL`），回答時要說明原因，而不是說成 0。
- 數字是否合理（落在最低薪和最高薪之間）。
- 把 SQL 附在答案裡，讓使用者可以確認口徑。

</details>

---

[← 上一章：觀念口答題](09-concepts.md) · [回目錄](../README.md)
