# 第 3 章 JOIN

> JOIN 用 `ON` 的條件把兩張表的列配對起來。各種 JOIN 只差在**配對不到的列留不留**，留下來的那一邊補 `NULL`；one-to-many 的 JOIN 會**複製列**。

本章的範例查這三張表，用到的欄位如下：

```sql
SELECT emp_id, name, dept_id, manager_id, salary, hire_date FROM employees;
```

<!-- output -->
| emp_id | name | dept_id | manager_id | salary | hire_date |
|---|---|---|---|---|---|
| 1 | Alice Chen | 1 | NULL | 150000 | 2018-03-01 |
| 2 | Bob Lin | 1 | 1 | 120000 | 2019-07-15 |
| 3 | Carol Wu | 1 | 2 | 120000 | 2020-01-10 |
| 4 | David Lee | 1 | 2 | 95000 | 2021-05-20 |
| 5 | Frank Huang | 2 | 1 | 110000 | 2019-11-11 |
| 6 | Grace Liu | 2 | 5 | 125000 | 2020-06-01 |
| 7 | Henry Tsai | 2 | 5 | NULL | 2024-02-01 |
| 8 | Ivy Chang | 3 | 1 | 90000 | 2018-08-08 |
| 9 | Jack Wang | 3 | 8 | 90000 | 2021-03-15 |
| 10 | Kevin Yang | 3 | 8 | 70000 | 2023-07-01 |
| 11 | Lily Hsu | 4 | 1 | 75000 | 2020-10-01 |
| 12 | Mike Kuo | NULL | 2 | 60000 | 2024-06-01 |
| 13 | Kevin Yang | 3 | 8 | 70000 | 2023-07-01 |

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

```sql
SELECT project_name, dept_id, budget FROM projects;
```

<!-- output -->
| project_name | dept_id | budget |
|---|---|---|
| Search Revamp | 1 | 500000 |
| Mobile App | 1 | 300000 |
| Churn Model | 2 | 200000 |
| RAG Chatbot | 2 | 350000 |
| Q4 Campaign | 3 | 150000 |

（5 列）
<!-- /output -->

## 3.1 INNER JOIN 和 LEFT JOIN

**`INNER JOIN` 只留兩邊都配對成功的列；`LEFT JOIN` 留下左表全部，右表配對不到的欄位補 `NULL`。**

2024 年到職的員工和他們的部門：

```sql
SELECT e.name, d.dept_name
FROM employees e
INNER JOIN departments d ON e.dept_id = d.dept_id
WHERE e.hire_date >= '2024-01-01';
```

<!-- output -->
| name | dept_name |
|---|---|
| Henry Tsai | Data |

（1 列）
<!-- /output -->

```sql
SELECT e.name, d.dept_name
FROM employees e
LEFT JOIN departments d ON e.dept_id = d.dept_id
WHERE e.hire_date >= '2024-01-01';
```

<!-- output -->
| name | dept_name |
|---|---|
| Henry Tsai | Data |
| Mike Kuo | NULL |

（2 列）
<!-- /output -->

Mike 沒有部門，配對不到，`INNER JOIN` 就把他丟掉了；`LEFT JOIN` 留下他，部門名稱補 `NULL`。四種 JOIN 的差別：

| JOIN | 留下 | 配對不到的那一邊 |
|---|---|---|
| `INNER JOIN` | 兩邊都配對成功的列 | 丟掉 |
| `LEFT JOIN` | 左表全部 | 右表的欄位補 `NULL` |
| `RIGHT JOIN` | 右表全部 | 左表的欄位補 `NULL` |
| `FULL OUTER JOIN` | 兩邊全部 | 哪一邊配對不到，就補哪一邊 |

`RIGHT JOIN` 就是兩張表換位置的 `LEFT JOIN`，實務上大多統一寫 `LEFT JOIN`。

## 3.2 找出沒有對應的資料

**找「沒有」的資料：`LEFT JOIN` 之後，篩出右表 primary key 是 `NULL` 的列。右表配對不到時，它的欄位全是 `NULL`。**

沒有任何員工的部門：

```sql
SELECT d.dept_name
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.emp_id IS NULL;
```

<!-- output -->
| dept_name |
|---|
| Legal |

（1 列）
<!-- /output -->

最常見的錯：檢查了本來就可能是 `NULL` 的欄位：

```sql
SELECT d.dept_name
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.salary IS NULL;
```

<!-- output -->
| dept_name |
|---|
| Data |
| Legal |

（2 列）
<!-- /output -->

Data 也被選出來了：它有員工，只是 Henry 的薪水本來就是 `NULL`，分不出是「沒配對到」還是「配對到了但值是 `NULL`」。要檢查右表一定有值的欄位，例如 primary key。

## 3.3 `LEFT JOIN` 時，右表的條件放 `ON`

**`LEFT JOIN` 時，右表的條件放 `ON`，左表的條件放 `WHERE`。`WHERE` 在 JOIN 之後才篩，會把補 `NULL` 的列篩掉，`LEFT JOIN` 就變成了 `INNER JOIN`。**

列出所有部門，以及各部門薪水 10 萬以上的員工：

```sql
SELECT d.dept_name, e.name, e.salary
FROM departments d
LEFT JOIN employees e
  ON e.dept_id = d.dept_id
 AND e.salary >= 100000
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Engineering | Alice Chen | 150000 |
| Engineering | Bob Lin | 120000 |
| Engineering | Carol Wu | 120000 |
| Data | Frank Huang | 110000 |
| Data | Grace Liu | 125000 |
| Sales | NULL | NULL |
| HR | NULL | NULL |
| Legal | NULL | NULL |

（8 列）
<!-- /output -->

Sales、HR、Legal 沒有這樣的員工，還是留著。最常見的錯是把右表的條件寫在 `WHERE`：

```sql
SELECT d.dept_name, e.name, e.salary
FROM departments d
LEFT JOIN employees e ON e.dept_id = d.dept_id
WHERE e.salary >= 100000
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | name | salary |
|---|---|---|
| Engineering | Alice Chen | 150000 |
| Engineering | Bob Lin | 120000 |
| Engineering | Carol Wu | 120000 |
| Data | Frank Huang | 110000 |
| Data | Grace Liu | 125000 |

（5 列）
<!-- /output -->

Sales、HR、Legal 不見了。補 `NULL` 的列碰到 `e.salary >= 100000` 不會成立，全被 `WHERE` 篩掉。

## 3.4 Self join

**同一張表取兩個 alias，當成兩張表來 JOIN，用在同一張表裡的階層關係，例如員工和主管。**

薪水比自己主管高的員工：

```sql
SELECT e.name, e.salary, m.name AS manager, m.salary AS manager_salary
FROM employees e
JOIN employees m ON e.manager_id = m.emp_id
WHERE e.salary > m.salary;
```

<!-- output -->
| name | salary | manager | manager_salary |
|---|---|---|---|
| Grace Liu | 125000 | Frank Huang | 110000 |

（1 列）
<!-- /output -->

`e` 是員工、`m` 是主管，配對條件是「員工的 `manager_id` = 主管的 `emp_id`」。最常見的錯是方向寫反：`ON e.emp_id = m.manager_id` 會讓 `e` 變成主管，查出來的是「薪水比部屬高的主管」。

## 3.5 One-to-many JOIN 會複製列

**One-to-many JOIN 時，one 那邊的每一列會複製成 many 那邊的筆數；同時接兩個 one-to-many，筆數會相乘，之後的 `COUNT`、`SUM` 就算多了。改法是先各自 aggregate，再 JOIN。**

每個部門的人數和專案總預算，直接把員工和專案都接上部門：

```sql
SELECT d.dept_name, COUNT(*) AS headcount, SUM(p.budget) AS total_budget
FROM departments d
JOIN employees e ON e.dept_id = d.dept_id
JOIN projects p ON p.dept_id = d.dept_id
GROUP BY d.dept_id, d.dept_name
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount | total_budget |
|---|---|---|
| Engineering | 8 | 3200000 |
| Data | 6 | 1650000 |
| Sales | 4 | 600000 |

（3 列）
<!-- /output -->

Engineering 實際上是 4 個人、2 個專案、總預算 800000，但每個人都配上 2 個專案，變成 4 × 2 = 8 列：人數變成 8，預算被加了 4 次。

改法：在 subquery 裡先把員工、專案各自 aggregate 成「一個部門一列」，再 JOIN：

```sql
SELECT d.dept_name, e.headcount, p.total_budget
FROM departments d
JOIN (SELECT dept_id, COUNT(*) AS headcount
      FROM employees GROUP BY dept_id) e ON e.dept_id = d.dept_id
JOIN (SELECT dept_id, SUM(budget) AS total_budget
      FROM projects GROUP BY dept_id) p ON p.dept_id = d.dept_id
ORDER BY d.dept_id;
```

<!-- output -->
| dept_name | headcount | total_budget |
|---|---|---|
| Engineering | 4 | 800000 |
| Data | 3 | 550000 |
| Sales | 4 | 150000 |

（3 列）
<!-- /output -->
