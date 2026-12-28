# SQL 基礎快速上手

> **重整中**：新版一章一章從舊版搬過來，只留面試會考、容易答錯的內容，太細的不收。

每章是濃縮的教學：一條規則、一個最小範例（結果直接顯示在下面）、最常見的錯和改法。

| 章 | 內容 |
|---:|---|
| 1 | [查詢基礎](01-query-basics.md) |

舊版的完整內容在 [legacy/](legacy/README.md)，新版完成後會移除。

## 練習資料庫

所有範例都用同一個小資料庫，由 [`data/seed.sql`](data/seed.sql) 建立（SQLite）：

```bash
sqlite3 data/practice.db < data/seed.sql        # 建立；資料改壞了，再執行一次就會重建
sqlite3 -box -nullvalue NULL data/practice.db   # 進入互動模式，NULL 顯示成 NULL
```

三張表：`employees.dept_id` 指到 `departments`，`employees.manager_id` 指到同一張表裡的主管，`projects.lead_id` 指到負責的員工。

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

## 驗證

每段 SQL 都實際執行過，結果表格和錯誤訊息是 **SQLite 3.50.4**（Python 3.13.7 的 `sqlite3` 模組）的真實結果：

```bash
python3 scripts/verify.py            # 檢查新版的章節
python3 scripts/verify.py --update   # 用實際執行結果改寫輸出
```
