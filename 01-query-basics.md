# 第 1 章 查詢基礎

> `WHERE` 決定留下哪些**列**，`ORDER BY` 和 `LIMIT` 最後才決定怎麼排、取幾筆。最常寫錯的是 `AND` 和 `OR` 混用沒加括號，以及取前幾名時沒想到**同分**。

本章的範例都查 `employees` 這張表，用到的欄位如下，對照著看每個範例多了誰、少了誰：

```sql
SELECT emp_id, name, dept_id, salary, hire_date FROM employees;
```

<!-- output -->
| emp_id | name | dept_id | salary | hire_date |
|---|---|---|---|---|
| 1 | Alice Chen | 1 | 150000 | 2018-03-01 |
| 2 | Bob Lin | 1 | 120000 | 2019-07-15 |
| 3 | Carol Wu | 1 | 120000 | 2020-01-10 |
| 4 | David Lee | 1 | 95000 | 2021-05-20 |
| 5 | Frank Huang | 2 | 110000 | 2019-11-11 |
| 6 | Grace Liu | 2 | 125000 | 2020-06-01 |
| 7 | Henry Tsai | 2 | NULL | 2024-02-01 |
| 8 | Ivy Chang | 3 | 90000 | 2018-08-08 |
| 9 | Jack Wang | 3 | 90000 | 2021-03-15 |
| 10 | Kevin Yang | 3 | 70000 | 2023-07-01 |
| 11 | Lily Hsu | 4 | 75000 | 2020-10-01 |
| 12 | Mike Kuo | NULL | 60000 | 2024-06-01 |
| 13 | Kevin Yang | 3 | 70000 | 2023-07-01 |

（13 列）
<!-- /output -->

## 1.1 `AND` 比 `OR` 先算

**`AND` 的優先順序比 `OR` 高，兩個混用時要加括號，或改用 `IN`。**

找 Engineering（1）或 Data（2）部門裡薪水超過 10 萬的人，沒加括號：

```sql
SELECT name, dept_id, salary
FROM employees
WHERE dept_id = 1 OR dept_id = 2 AND salary > 100000;
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Alice Chen | 1 | 150000 |
| Bob Lin | 1 | 120000 |
| Carol Wu | 1 | 120000 |
| David Lee | 1 | 95000 |
| Frank Huang | 2 | 110000 |
| Grace Liu | 2 | 125000 |

（6 列）
<!-- /output -->

David（95000）也被選進來了。`AND` 先算，實際上是 `dept_id = 1 OR (dept_id = 2 AND salary > 100000)`，Engineering 的人不管薪水多少都會進來。

改法：加括號 `(dept_id = 1 OR dept_id = 2) AND ...`，或改用 `IN`。`dept_id IN (1, 2)` 就是 `dept_id = 1 OR dept_id = 2`，不用擔心括號：

```sql
SELECT name, dept_id, salary
FROM employees
WHERE dept_id IN (1, 2) AND salary > 100000;
```

<!-- output -->
| name | dept_id | salary |
|---|---|---|
| Alice Chen | 1 | 150000 |
| Bob Lin | 1 | 120000 |
| Carol Wu | 1 | 120000 |
| Frank Huang | 2 | 110000 |
| Grace Liu | 2 | 125000 |

（5 列）
<!-- /output -->

## 1.2 `BETWEEN` 兩端都包含

**`BETWEEN a AND b` 等於 `>= a AND <= b`，兩端都包含。**

```sql
SELECT name, salary
FROM employees
WHERE salary BETWEEN 90000 AND 120000
ORDER BY salary;
```

<!-- output -->
| name | salary |
|---|---|
| Ivy Chang | 90000 |
| Jack Wang | 90000 |
| David Lee | 95000 |
| Frank Huang | 110000 |
| Bob Lin | 120000 |
| Carol Wu | 120000 |

（6 列）
<!-- /output -->

90000 的 Ivy、Jack 和 120000 的 Bob、Carol 都在裡面。

最常見的錯：欄位是「日期加時間」時，`BETWEEN '2020-01-01' AND '2020-12-31'` 會漏掉 12 月 31 日當天的資料，因為 `'2020-12-31'` 只到那天的 0 點，`'2020-12-31 15:00'` 比它大。改用「大於等於起點、小於隔天」：`created_at >= '2020-01-01' AND created_at < '2021-01-01'`。

## 1.3 `LIKE`：`%` 和 `_`

**`LIKE` 做模糊比對：`%` 代表任意長度的字元（也可以是 0 個），`_` 代表剛好一個字元。**

名字 K 開頭的員工：

```sql
SELECT name
FROM employees
WHERE name LIKE 'K%';
```

<!-- output -->
| name |
|---|
| Kevin Yang |
| Kevin Yang |

（2 列）
<!-- /output -->

`_` 是剛好一個字元：`LIKE '_o%'` 是第二個字母是 o 的名字，只有 Bob。

最常見的錯是忘了加 `%`：`LIKE 'Kevin'` 等於 `= 'Kevin'`，名字是 `Kevin Yang`，一列都選不到。

## 1.4 `DISTINCT` 看的是整列

**`DISTINCT` 去掉整列都重複的結果，看的是 `SELECT` 裡所有欄位的組合，不是只看第一個欄位。**

員工分布在哪些部門：

```sql
SELECT DISTINCT dept_id
FROM employees
ORDER BY dept_id;
```

<!-- output -->
| dept_id |
|---|
| NULL |
| 1 |
| 2 |
| 3 |
| 4 |

（5 列）
<!-- /output -->

Mike 沒有部門，`NULL` 也會留一列。

最常見的錯：多選了一欄。每個人名字都不同，整列就不會重複，部門又一個一個列出來：

```sql
SELECT DISTINCT dept_id, name
FROM employees
WHERE dept_id = 1;
```

<!-- output -->
| dept_id | name |
|---|---|
| 1 | Alice Chen |
| 1 | Bob Lin |
| 1 | Carol Wu |
| 1 | David Lee |

（4 列）
<!-- /output -->

要去重的欄位才放進 `SELECT`。

## 1.5 `ORDER BY`：`DESC` 只管前一個欄位

**多欄排序是第一欄相同才比第二欄。`DESC` 只作用在它前面那一個欄位，其他欄位還是預設的 `ASC`（由小到大）。**

每個部門的員工，由新到舊列出：

```sql
SELECT name, dept_id, hire_date
FROM employees
WHERE dept_id IN (1, 2)
ORDER BY dept_id, hire_date DESC;
```

<!-- output -->
| name | dept_id | hire_date |
|---|---|---|
| David Lee | 1 | 2021-05-20 |
| Carol Wu | 1 | 2020-01-10 |
| Bob Lin | 1 | 2019-07-15 |
| Alice Chen | 1 | 2018-03-01 |
| Henry Tsai | 2 | 2024-02-01 |
| Grace Liu | 2 | 2020-06-01 |
| Frank Huang | 2 | 2019-11-11 |

（7 列）
<!-- /output -->

部門由小到大，同部門裡到職日由新到舊。最常見的錯是以為 `DESC` 對兩欄都有效。要兩欄都由大到小，每一欄都要寫：`ORDER BY dept_id DESC, hire_date DESC`。

只排一欄時，同值的列誰先誰後沒有保證；要固定順序，就再加一欄，例如 `ORDER BY salary DESC, name`。

## 1.6 `LIMIT` 要配 `ORDER BY`，同分會被切掉

**`LIMIT n` 只是取前 n 列。沒有 `ORDER BY`，回傳順序沒有保證，就不是「前 n 名」；有 `ORDER BY`，遇到同分也照樣硬切。**

薪水前 3 名：

```sql
SELECT name, salary
FROM employees
ORDER BY salary DESC, name
LIMIT 3;
```

<!-- output -->
| name | salary |
|---|---|
| Alice Chen | 150000 |
| Grace Liu | 125000 |
| Bob Lin | 120000 |

（3 列）
<!-- /output -->

Carol 和 Bob 同樣是 120000，只因為名字排在後面就被切掉了。面試問「前 3 名」時，先問同分怎麼算；同分都要列出來，要用 [7.2 的 `RANK()`](07-window-functions.md#72-row_numberrankdense_rank)。

`LIMIT 3 OFFSET 3` 是跳過前 3 列再取 3 列，用來分頁。
