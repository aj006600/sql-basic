# 第 8 章 資料庫觀念

> Primary key 和 foreign key 讓資料**不重複、不指到不存在的東西**；index 用**多佔空間、寫入變慢**換來**讀取變快**；transaction 讓多個操作**全部成功或全部不算**。使用者的輸入一律用 **parameterized query**，不要拼進 SQL。

本章的範例查這兩張表，用到的欄位如下：

```sql
SELECT emp_id, name, dept_id, salary FROM employees;
```

<!-- output -->
| emp_id | name | dept_id | salary |
|---|---|---|---|
| 1 | Alice Chen | 1 | 150000 |
| 2 | Bob Lin | 1 | 120000 |
| 3 | Carol Wu | 1 | 120000 |
| 4 | David Lee | 1 | 95000 |
| 5 | Frank Huang | 2 | 110000 |
| 6 | Grace Liu | 2 | 125000 |
| 7 | Henry Tsai | 2 | NULL |
| 8 | Ivy Chang | 3 | 90000 |
| 9 | Jack Wang | 3 | 90000 |
| 10 | Kevin Yang | 3 | 70000 |
| 11 | Lily Hsu | 4 | 75000 |
| 12 | Mike Kuo | NULL | 60000 |
| 13 | Kevin Yang | 3 | 70000 |

（13 列）
<!-- /output -->

```sql
SELECT dept_id, dept_name FROM departments;
```

<!-- output -->
| dept_id | dept_name |
|---|---|
| 1 | Engineering |
| 2 | Data |
| 3 | Sales |
| 4 | HR |
| 5 | Legal |

（5 列）
<!-- /output -->

## 8.1 Primary key 與 foreign key

**Primary key 唯一識別每一列，不能重複、不能是 `NULL`。Foreign key 指向另一張表的 primary key，保證參照的資料真的存在。**

| | Primary key | Foreign key |
|---|---|---|
| 作用 | 唯一識別每一列 | 保證參照的資料存在 |
| 規則 | 不能重複、不能是 `NULL` | 值必須存在於被參照的表，或是 `NULL` |
| 這份資料 | `employees.emp_id`、`departments.dept_id` | `employees.dept_id` 指向 `departments.dept_id` |

新增一個 `emp_id` 重複的員工，會被拒絕：

<!-- verify: error -->

```sql
INSERT INTO employees (emp_id, name, email, hire_date)
VALUES (1, 'Nora Lai', 'nora.lai@corp.com', '2025-01-01');
```

<!-- output -->
```text
Error: UNIQUE constraint failed: employees.emp_id
```
<!-- /output -->

Foreign key 也一樣：把員工的 `dept_id` 設成不存在的 42，會報錯：`insert or update on table "employees" violates foreign key constraint "employees_dept_id_fkey"`。

## 8.2 Index

**Index 是另外存一份排好序的欄位值，加上指回原資料的位置（通常是 B-tree），查詢時不用從頭掃到尾。代價是多佔空間，而且每次新增、修改、刪除都要同步更新 index，寫入會變慢。**

```sql
CREATE INDEX idx_employees_dept ON employees (dept_id);
```

| | 沒有 index | 有 index |
|---|---|---|
| `WHERE dept_id = 2` | 每一列都看一次（full table scan） | 直接找到 `dept_id = 2` 的位置 |
| 寫入 | 只寫資料 | 資料和 index 都要寫，比較慢 |

所以 index 建在常出現在 `WHERE`、`JOIN`、`ORDER BY` 的欄位，不是越多越好。要確認查詢有沒有用到 index，在查詢前面加 `EXPLAIN` 看 execution plan：如果是 full table scan，就是沒用到。

最常見的錯：對有 index 的欄位套 function。例如把 `hire_date` 取出年份再和 2020 比，`hire_date` 的 index 就用不上，因為 index 排序的是 `hire_date` 本身，不是 function 算出來的值。改成直接比欄位的範圍：`hire_date >= '2020-01-01' AND hire_date < '2021-01-01'`。

Composite index `(dept_id, salary)` 是先依 `dept_id` 排、同部門裡再依 `salary` 排，所以只有 `salary` 的條件用不到它，要從最左邊的欄位開始用。

## 8.3 Transaction 與 ACID

**Transaction 把多個操作綁成一個單位：全部成功就 `COMMIT`，中途出錯就 `ROLLBACK`，所有操作都不算。**

**為什麼要用**：Bob 的薪水調降 5000、Carol 調升 5000，兩個更新必須一起成功或一起失敗。中途出錯 `ROLLBACK`，兩個人的薪水都回到原狀：

```sql
BEGIN;
UPDATE employees SET salary = salary - 5000 WHERE emp_id = 2;
UPDATE employees SET salary = salary + 5000 WHERE emp_id = 3;
ROLLBACK;
SELECT name, salary FROM employees WHERE emp_id IN (2, 3);
```

<!-- output -->
| name | salary |
|---|---|
| Bob Lin | 120000 |
| Carol Wu | 120000 |

（2 列）
<!-- /output -->

Transaction 要保證的四件事，合稱 ACID：

| | 意思 | 用這個例子來說 |
|---|---|---|
| **A**tomicity | 全部成功或全部失敗，不會只做一半 | 扣 Bob、加 Carol 一定一起發生 |
| **C**onsistency | Transaction 前後都符合所有規則（primary key、foreign key 等 constraint） | 不會出現違反 constraint 的資料 |
| **I**solation | 同時進行的 transaction 互不干擾 | 別人不會讀到只改了一半的薪水 |
| **D**urability | `COMMIT` 之後，就算當機也不會遺失 | 調整成功後，重開機也還在 |

<details>
<summary>補充：isolation 的四個等級</summary>

偏後端的面試問完 ACID 常會接著問。Isolation 分四個等級，越嚴格，擋得掉的問題越多，但能同時執行的 transaction 越少：

| 等級 | 擋掉 dirty read | 擋掉 non-repeatable read | 擋掉 phantom read |
|---|:---:|:---:|:---:|
| Read Uncommitted | ✗ | ✗ | ✗ |
| Read Committed | ✓ | ✗ | ✗ |
| Repeatable Read | ✓ | ✓ | ✗ |
| Serializable | ✓ | ✓ | ✓ |

- **Dirty read**：讀到別人還沒 `COMMIT` 的資料。
- **Non-repeatable read**：同一個 transaction 裡讀同一列兩次，值不一樣，因為中間被別人改了。
- **Phantom read**：同樣的條件查兩次，多出或少了列，因為中間被別人新增或刪除了。

</details>

## 8.4 `DELETE`、`TRUNCATE`、`DROP`

**`DELETE` 刪掉符合條件的列；`TRUNCATE` 一次清空整張表；`DROP` 連表本身一起刪掉。**

| | `DELETE` | `TRUNCATE` | `DROP` |
|---|---|---|---|
| 刪什麼 | 符合 `WHERE` 的列 | 全部的列 | 整張表：資料和結構 |
| 能加 `WHERE` | ✓ | ✗ | ✗ |
| 刪完表還在 | ✓ | ✓ | ✗ |
| 速度 | 一列一列刪，慢 | 快 | 快 |

`DELETE` 是 DML（改資料，和 `INSERT`、`UPDATE` 同一類）；`DROP` 是 DDL（改結構，和 `CREATE`、`ALTER` 同一類）。

## 8.5 SQL 和 NoSQL

**資料關聯多、需要 transaction 和 consistency，用 relational database（SQL）；結構常變、資料量大、存取方式單純，可以考慮 NoSQL。**

| | Relational database（SQL） | NoSQL |
|---|---|---|
| Data model | 表格，表之間用 foreign key 關聯 | Document（MongoDB）、key-value（Redis）等 |
| Schema | 先定義好，寫入時檢查 | 比較彈性 |
| JOIN | 強項 | 通常弱或沒有，相關的資料會放在一起 |
| Transaction | 完整的 ACID 是強項 | 依產品而定 |
| Scaling | 以單台機器變強（vertical scaling）為主 | 容易分散到多台機器（horizontal scaling） |
| 適合 | 訂單、金流、會員 | Cache、log、即時事件 |

實務上常常一起用：主要資料放 relational database，cache 放 Redis。

## 8.6 SQL injection 與 parameterized query

**使用者的輸入不能直接拼進 SQL 字串，要用 parameterized query：SQL 裡用 placeholder 佔位，值另外交給資料庫。值只會被當成資料，改不了 SQL 的結構。**

使用者在姓名搜尋框輸入 `nobody' OR '1'='1`，字串拼接和 parameterized query 並排比較：

<!-- verify: run -->

```python
import sqlite3

conn = sqlite3.connect("data/practice.db")
cur = conn.cursor()
user_input = "nobody' OR '1'='1"

sql = f"SELECT name FROM employees WHERE name = '{user_input}'"
print(sql)
cur.execute(sql)
print("string formatting:", len(cur.fetchall()), "rows")

cur.execute("SELECT name FROM employees WHERE name = ?", (user_input,))
print("parameterized:", len(cur.fetchall()), "rows")
```

<!-- output -->
```text
SELECT name FROM employees WHERE name = 'nobody' OR '1'='1'
string formatting: 13 rows
parameterized: 0 rows
```
<!-- /output -->

拼接之後，輸入裡的引號把條件改成了 `name = 'nobody' OR '1'='1'`，`'1'='1'` 永遠成立，13 個人全部被查出來。用 parameterized query 時，整段輸入只是一個名字，沒有人叫這個名字，所以是 0 列。

Placeholder 只能代表值，不能代表表名或欄位名，例如讓使用者選要依哪個欄位排序。這時要用 allowlist：只接受事先列好的欄位名稱。
