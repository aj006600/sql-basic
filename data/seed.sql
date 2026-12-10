-- SQL interview practice database (SQLite)
-- Build / reset:  sqlite3 data/practice.db < data/seed.sql
--
-- Planted cases (every chapter uses the same data):
--   * employee without a department        -> Mike Kuo (dept_id NULL)
--   * department without employees         -> Legal (dept_id 5)
--   * tied salaries                        -> Bob = Carol = 120000 (Engineering),
--                                             Ivy = Jack = 90000 (Sales, tie for the top)
--   * NULL salary                          -> Henry Tsai
--   * self join (manager_id)               -> Grace earns more than her manager Frank;
--                                             Carol / Jack earn exactly the same as their managers
--   * duplicate name + email               -> emp_id 10 and 13 (Kevin Yang imported twice)
--   * only one employee in a department    -> HR (no "second highest salary")
--   * project without a lead               -> RAG Chatbot (lead_id NULL)

DROP TABLE IF EXISTS projects;
DROP TABLE IF EXISTS employees;
DROP TABLE IF EXISTS departments;

CREATE TABLE departments (
    dept_id   INTEGER PRIMARY KEY,
    dept_name TEXT    NOT NULL,
    location  TEXT    NOT NULL
);

CREATE TABLE employees (
    emp_id     INTEGER PRIMARY KEY,
    name       TEXT    NOT NULL,
    email      TEXT    NOT NULL,          -- intentionally NOT UNIQUE: used to practise finding duplicates
    dept_id    INTEGER REFERENCES departments (dept_id),
    manager_id INTEGER REFERENCES employees (emp_id),
    salary     INTEGER,                   -- NULL = salary not set yet
    hire_date  TEXT    NOT NULL           -- ISO 8601 'YYYY-MM-DD'
);

CREATE TABLE projects (
    project_id   INTEGER PRIMARY KEY,
    project_name TEXT    NOT NULL,
    dept_id      INTEGER REFERENCES departments (dept_id),
    lead_id      INTEGER REFERENCES employees (emp_id),
    budget       INTEGER NOT NULL
);

INSERT INTO departments (dept_id, dept_name, location) VALUES
    (1, 'Engineering', 'Taipei'),
    (2, 'Data',        'Taipei'),
    (3, 'Sales',       'Taichung'),
    (4, 'HR',          'Kaohsiung'),
    (5, 'Legal',       'Taipei');

INSERT INTO employees (emp_id, name, email, dept_id, manager_id, salary, hire_date) VALUES
    ( 1, 'Alice Chen',  'alice.chen@corp.com',  1,    NULL, 150000, '2018-03-01'),
    ( 2, 'Bob Lin',     'bob.lin@corp.com',     1,    1,    120000, '2019-07-15'),
    ( 3, 'Carol Wu',    'carol.wu@corp.com',    1,    2,    120000, '2020-01-10'),
    ( 4, 'David Lee',   'david.lee@corp.com',   1,    2,     95000, '2021-05-20'),
    ( 5, 'Frank Huang', 'frank.huang@corp.com', 2,    1,    110000, '2019-11-11'),
    ( 6, 'Grace Liu',   'grace.liu@corp.com',   2,    5,    125000, '2020-06-01'),
    ( 7, 'Henry Tsai',  'henry.tsai@corp.com',  2,    5,      NULL, '2024-02-01'),
    ( 8, 'Ivy Chang',   'ivy.chang@corp.com',   3,    1,     90000, '2018-08-08'),
    ( 9, 'Jack Wang',   'jack.wang@corp.com',   3,    8,     90000, '2021-03-15'),
    (10, 'Kevin Yang',  'kevin.yang@corp.com',  3,    8,     70000, '2023-07-01'),
    (11, 'Lily Hsu',    'lily.hsu@corp.com',    4,    1,     75000, '2020-10-01'),
    (12, 'Mike Kuo',    'mike.kuo@corp.com',    NULL, 2,     60000, '2024-06-01'),
    (13, 'Kevin Yang',  'kevin.yang@corp.com',  3,    8,     70000, '2023-07-01');

INSERT INTO projects (project_id, project_name, dept_id, lead_id, budget) VALUES
    (101, 'Search Revamp', 1, 2,    500000),
    (102, 'Mobile App',    1, 3,    300000),
    (103, 'Churn Model',   2, 6,    200000),
    (104, 'RAG Chatbot',   2, NULL, 350000),
    (105, 'Q4 Campaign',   3, 8,    150000);
