-----------------------------------------------------------------------------
--# LUCK SHOWCASE: SQL READING TECHNIQUES
-----------------------------------------------------------------------------
-- Demo and test script for LUCK. It creates three small tables with
-- fictitious data about a dog clinic, reads them with every major reading
-- technique of SQL, and ends with an advanced report.
--
-- Uses:
--   - Screenshots of the editor: comments, super comments, colors, blocks,
--     keywords, functions, strings, numbers and nested parentheses.
--   - Manual checks: running one query (F9), running all of them (F10),
--     result tabs, exports, parameters and the log recording.
--
-- Compatibility:
--   Written in a common subset of SQLite (3.25 or later) and Impala
--   (3.2 or later). Dates are stored as 'YYYY-MM-DD' text so that the same
--   comparisons work on both engines.
--
-- Safety:
--   The script never deletes or updates anything. It only creates three new
--   tables with the luck_ prefix and inserts rows into them.
--   Run section 1 only once: running the inserts again duplicates the rows.
--
-- All names, cities and values are fictitious.
-- Move between blocks with Ctrl+Q and Ctrl+W.

--# Index
-- 1. Creating the tables ....................... CREATE TABLE, INSERT
-- 2. Basic reading ............................. SELECT *, columns, aliases
-- 3. Filtering ................................. WHERE, AND, OR, IN, BETWEEN,
--                                                LIKE, IS NULL
-- 4. Sorting and limiting ...................... ORDER BY, LIMIT
-- 5. Unique values ............................. DISTINCT
-- 6. Aggregation ............................... GROUP BY, HAVING
-- 7. Conditional logic ......................... CASE
-- 8. Joins ..................................... INNER JOIN, LEFT JOIN
-- 9. Subqueries ................................ scalar, IN, derived table
-- 10. Existence checks ......................... EXISTS, NOT EXISTS
-- 11. Combining results ........................ UNION ALL
-- 12. Common table expressions ................. WITH
-- 13. Window functions ......................... ROW_NUMBER, RANK, LAG,
--                                                running totals
-- 14. Advanced report .......................... everything together
-- 15. Parameters ............................... parameter fields of LUCK


--#- 1. Creating the tables
-----------------------------------------------------------------------------
--#1 1. CREATING THE TABLES
-----------------------------------------------------------------------------
-- Three related tables:
--   luck_owners  (1) ----< (N) luck_dogs  (1) ----< (N) luck_visits
--
-- Intentional edge cases, used by the queries below:
--   - Owner 8 has no dogs (LEFT JOIN, NOT EXISTS).
--   - Dog 12 has no owner and no recorded weight (NULL handling).
--   - Dog 6 has no visits (NOT EXISTS).
--   - Visit 17 has no cost: it was part of a free campaign (NULL in sums).

CREATE TABLE IF NOT EXISTS luck_owners (
    owner_id    INT,
    owner_name  STRING,
    city        STRING,
    joined_on   STRING,     -- 'YYYY-MM-DD'
    is_active   INT         -- 1: active, 0: inactive
)
;

CREATE TABLE IF NOT EXISTS luck_dogs (
    dog_id      INT,
    dog_name    STRING,
    breed       STRING,
    birth_date  STRING,     -- 'YYYY-MM-DD'
    weight_kg   DOUBLE,
    owner_id    INT         -- NULL: rescued dog without an owner yet
)
;

CREATE TABLE IF NOT EXISTS luck_visits (
    visit_id    INT,
    dog_id      INT,
    visit_date  STRING,     -- 'YYYY-MM-DD'
    reason      STRING,
    cost        DOUBLE,     -- NULL: free campaign
    vet_name    STRING
)
;

INSERT INTO luck_owners VALUES
    (1, 'Laura Gomez',    'Medellin', '2021-03-14', 1),
    (2, 'Andres Rojas',   'Bogota',   '2021-07-02', 1),
    (3, 'Camila Torres',  'Cali',     '2022-01-20', 1),
    (4, 'Mateo Herrera',  'Medellin', '2022-05-11', 0),
    (5, 'Valentina Cruz', 'Bogota',   '2023-02-08', 1),
    (6, 'Santiago Mejia', 'Lima',     '2023-09-30', 1),
    (7, 'Isabela Vargas', 'Quito',    '2024-04-17', 1),
    (8, 'Daniel Ospina',  'Cali',     '2024-11-05', 0)
;

INSERT INTO luck_dogs VALUES
    (1,  'Luck',   'Siberian wolf-dog',  '2012-05-20', 38.5, 1),
    (2,  'Nieve',  'Siberian Husky',     '2019-11-02', 22.0, 1),
    (3,  'Bruno',  'Labrador Retriever', '2018-03-15', 31.2, 2),
    (4,  'Kira',   'German Shepherd',    '2020-08-09', 29.8, 3),
    (5,  'Toby',   'Beagle',             '2021-01-27', 11.4, 3),
    (6,  'Maya',   'Border Collie',      '2019-06-30', 18.7, 4),
    (7,  'Thor',   'Alaskan Malamute',   '2017-12-12', 41.0, 5),
    (8,  'Lola',   'Siberian Husky',     '2022-02-14', 20.5, 5),
    (9,  'Rocky',  'Boxer',              '2016-10-03', 30.1, 6),
    (10, 'Luna',   'Golden Retriever',   '2020-04-22', 28.9, 7),
    (11, 'Zeus',   'Siberian wolf-dog',  '2023-07-01', 35.2, 7),
    (12, 'Canela', 'Mixed breed',        '2021-09-18', NULL, NULL)
;

INSERT INTO luck_visits VALUES
    (1,  1,  '2025-01-10', 'Checkup',         45.0,  'Dr. Silva'),
    (2,  2,  '2025-01-18', 'Vaccination',     30.0,  'Dr. Ramirez'),
    (3,  3,  '2025-02-03', 'Checkup',         45.0,  'Dr. Castro'),
    (4,  1,  '2025-02-21', 'Dental cleaning', 120.0, 'Dr. Silva'),
    (5,  4,  '2025-03-05', 'Injury',          95.5,  'Dr. Ramirez'),
    (6,  5,  '2025-03-19', 'Vaccination',     30.0,  'Dr. Castro'),
    (7,  7,  '2025-04-02', 'Checkup',         45.0,  'Dr. Silva'),
    (8,  8,  '2025-04-15', 'Grooming',        25.0,  'Dr. Ramirez'),
    (9,  9,  '2025-05-07', 'Surgery',         480.0, 'Dr. Castro'),
    (10, 10, '2025-05-22', 'Vaccination',     30.0,  'Dr. Silva'),
    (11, 11, '2025-06-04', 'Checkup',         45.0,  'Dr. Ramirez'),
    (12, 1,  '2025-06-28', 'Injury',          150.0, 'Dr. Castro'),
    (13, 12, '2025-07-09', 'Vaccination',     30.0,  'Dr. Silva'),
    (14, 3,  '2025-07-23', 'Dental cleaning', 120.0, 'Dr. Ramirez'),
    (15, 7,  '2025-08-06', 'Injury',          210.0, 'Dr. Castro'),
    (16, 2,  '2025-08-20', 'Grooming',        25.0,  'Dr. Silva'),
    (17, 12, '2025-09-03', 'Checkup',         NULL,  'Dr. Ramirez'),
    (18, 9,  '2025-09-17', 'Checkup',         45.0,  'Dr. Castro'),
    (19, 4,  '2025-10-01', 'Vaccination',     30.0,  'Dr. Silva'),
    (20, 11, '2025-10-15', 'Surgery',         520.0, 'Dr. Ramirez'),
    (21, 1,  '2025-11-05', 'Checkup',         45.0,  'Dr. Silva'),
    (22, 10, '2025-11-19', 'Dental cleaning', 120.0, 'Dr. Castro'),
    (23, 5,  '2025-12-03', 'Injury',          88.0,  'Dr. Ramirez'),
    (24, 7,  '2025-12-17', 'Vaccination',     30.0,  'Dr. Silva')
;


--#- 2. Basic reading
-----------------------------------------------------------------------------
--#2 2. BASIC READING: SELECT
-----------------------------------------------------------------------------
-- The simplest read: every column and every row of a table.
SELECT *
FROM luck_owners
;

-- Projection: choose the columns, rename them with aliases and add a
-- computed column (weight in pounds, rounded to one decimal).
SELECT
    dog_id                          AS id,
    dog_name                        AS name,
    breed,
    weight_kg,
    ROUND(weight_kg * 2.20462, 1)   AS weight_lb
FROM luck_dogs
;


--#- 3. Filtering
-----------------------------------------------------------------------------
--#3 3. FILTERING: WHERE
-----------------------------------------------------------------------------
-- Comparison operators combined with AND / OR. The parentheses decide
-- which condition is evaluated first.
SELECT visit_id, dog_id, visit_date, reason, cost
FROM luck_visits
WHERE (reason = 'Checkup' OR reason = 'Vaccination')
  AND cost >= 30
;

-- IN: the value belongs to a list.
-- BETWEEN: the value is inside a range (both ends included).
SELECT dog_name, breed, birth_date
FROM luck_dogs
WHERE breed IN ('Siberian Husky', 'Siberian wolf-dog', 'Alaskan Malamute')
  AND birth_date BETWEEN '2015-01-01' AND '2023-12-31'
;

-- LIKE: text patterns. % matches any text, _ matches one character.
SELECT owner_name, city
FROM luck_owners
WHERE owner_name LIKE '%a %'      -- first name ending in 'a'
   OR city LIKE 'B_gota'
;

-- IS NULL / IS NOT NULL: missing values never match = or <>.
SELECT dog_id, dog_name, weight_kg, owner_id
FROM luck_dogs
WHERE weight_kg IS NULL
   OR owner_id IS NULL
;


--#- 4. Sorting and limiting
-----------------------------------------------------------------------------
--#4 4. SORTING AND LIMITING: ORDER BY, LIMIT
-----------------------------------------------------------------------------
-- The five most expensive visits. Ties are broken by the most recent date.
SELECT visit_id, dog_id, visit_date, reason, cost
FROM luck_visits
WHERE cost IS NOT NULL
ORDER BY cost DESC, visit_date DESC
LIMIT 5
;


--#- 5. Unique values
-----------------------------------------------------------------------------
--#5 5. UNIQUE VALUES: DISTINCT
-----------------------------------------------------------------------------
-- Cities where the clinic has owners, without repetitions.
SELECT DISTINCT city
FROM luck_owners
ORDER BY city
;


--#- 6. Aggregation
-----------------------------------------------------------------------------
--#6 6. AGGREGATION: GROUP BY, HAVING
-----------------------------------------------------------------------------
-- One row per reason: number of visits, total, average, minimum and maximum.
-- COUNT(cost) ignores NULL values; COUNT(*) counts every row.
SELECT
    reason,
    COUNT(*)                AS visits,
    COUNT(cost)             AS paid_visits,
    SUM(cost)               AS total_cost,
    ROUND(AVG(cost), 2)     AS average_cost,
    MIN(cost)               AS cheapest,
    MAX(cost)               AS most_expensive
FROM luck_visits
GROUP BY reason
ORDER BY total_cost DESC
;

-- HAVING filters groups after the aggregation (WHERE filters rows before it).
-- Vets who earned more than 400 in the year.
SELECT vet_name, COUNT(*) AS visits, SUM(cost) AS total_cost
FROM luck_visits
GROUP BY vet_name
HAVING SUM(cost) > 400
ORDER BY total_cost DESC
;


--#- 7. Conditional logic
-----------------------------------------------------------------------------
--#7 7. CONDITIONAL LOGIC: CASE
-----------------------------------------------------------------------------
-- Classify each dog by size. The ELSE branch also catches the NULL weight.
SELECT
    dog_name,
    weight_kg,
    CASE
        WHEN weight_kg >= 35 THEN 'Giant'
        WHEN weight_kg >= 25 THEN 'Large'
        WHEN weight_kg >= 15 THEN 'Medium'
        WHEN weight_kg <  15 THEN 'Small'
        ELSE 'Not measured'
    END AS size_class
FROM luck_dogs
ORDER BY weight_kg DESC
;


--#- 8. Joins
-----------------------------------------------------------------------------
--#8 8. JOINS: INNER JOIN, LEFT JOIN
-----------------------------------------------------------------------------
-- INNER JOIN: only the rows that match in both tables.
-- Canela (no owner) does not appear.
SELECT
    d.dog_name,
    d.breed,
    o.owner_name,
    o.city
FROM luck_dogs AS d
INNER JOIN luck_owners AS o
    ON o.owner_id = d.owner_id
ORDER BY o.owner_name, d.dog_name
;

-- LEFT JOIN: every row of the left table, with NULL where there is no match.
-- Daniel Ospina appears with no dog. COALESCE replaces the NULL with a text.
SELECT
    o.owner_name,
    COALESCE(d.dog_name, '(no dogs)')   AS dog_name
FROM luck_owners AS o
LEFT JOIN luck_dogs AS d
    ON d.owner_id = o.owner_id
ORDER BY o.owner_name
;

-- Three tables: every visit with its dog and its owner.
SELECT
    v.visit_date,
    d.dog_name,
    COALESCE(o.owner_name, '(rescued)')  AS owner_name,
    v.reason,
    v.cost
FROM luck_visits AS v
INNER JOIN luck_dogs AS d
    ON d.dog_id = v.dog_id
LEFT JOIN luck_owners AS o
    ON o.owner_id = d.owner_id
ORDER BY v.visit_date
;


--#- 9. Subqueries
-----------------------------------------------------------------------------
--#9 9. SUBQUERIES: scalar, IN, derived table
-----------------------------------------------------------------------------
-- Scalar subquery: compare each dog with the average weight of all dogs.
SELECT dog_name, weight_kg
FROM luck_dogs
WHERE weight_kg > (SELECT AVG(weight_kg) FROM luck_dogs)
ORDER BY weight_kg DESC
;

-- IN with a subquery: dogs whose owner lives in Bogota.
SELECT dog_name, breed
FROM luck_dogs
WHERE owner_id IN (
    SELECT owner_id
    FROM luck_owners
    WHERE city = 'Bogota'
)
;

-- Derived table: a query used as a table in FROM.
-- Average spending per dog, then only the dogs above 100.
SELECT spending.dog_id, spending.visits, spending.total_cost
FROM (
    SELECT dog_id, COUNT(*) AS visits, SUM(cost) AS total_cost
    FROM luck_visits
    GROUP BY dog_id
) AS spending
WHERE spending.total_cost > 100
ORDER BY spending.total_cost DESC
;


--#- 10. Existence checks
-----------------------------------------------------------------------------
--#10 10. EXISTENCE CHECKS: EXISTS, NOT EXISTS
-----------------------------------------------------------------------------
-- EXISTS: owners with at least one dog that had surgery.
SELECT o.owner_name, o.city
FROM luck_owners AS o
WHERE EXISTS (
    SELECT 1
    FROM luck_dogs AS d
    INNER JOIN luck_visits AS v
        ON v.dog_id = d.dog_id
    WHERE d.owner_id = o.owner_id
      AND v.reason = 'Surgery'
)
;

-- NOT EXISTS: dogs that never visited the clinic.
SELECT d.dog_name, d.breed
FROM luck_dogs AS d
WHERE NOT EXISTS (
    SELECT 1
    FROM luck_visits AS v
    WHERE v.dog_id = d.dog_id
)
;


--#- 11. Combining results
-----------------------------------------------------------------------------
--#1 11. COMBINING RESULTS: UNION ALL
-----------------------------------------------------------------------------
-- Stack the rows of two queries with the same columns.
-- UNION ALL keeps duplicates; UNION would remove them.
SELECT 'Owner' AS kind, owner_name AS name, city AS detail
FROM luck_owners
WHERE is_active = 1
UNION ALL
SELECT 'Dog' AS kind, dog_name AS name, breed AS detail
FROM luck_dogs
WHERE breed LIKE 'Siberian%'
ORDER BY kind, name
;


--#- 12. Common table expressions
-----------------------------------------------------------------------------
--#2 12. COMMON TABLE EXPRESSIONS: WITH
-----------------------------------------------------------------------------
-- A CTE names an intermediate result, so the main query reads like a story.
-- Monthly spending of the clinic, only for months with more than 100.
WITH monthly AS (
    SELECT
        SUBSTR(visit_date, 1, 7)    AS visit_month,
        COUNT(*)                    AS visits,
        SUM(cost)                   AS total_cost
    FROM luck_visits
    GROUP BY SUBSTR(visit_date, 1, 7)
)
SELECT visit_month, visits, total_cost
FROM monthly
WHERE total_cost > 100
ORDER BY visit_month
;


--#- 13. Window functions
-----------------------------------------------------------------------------
--#3 13. WINDOW FUNCTIONS: ROW_NUMBER, RANK, LAG, running totals
-----------------------------------------------------------------------------
-- Window functions compute over a group of rows without collapsing them.

-- ROW_NUMBER: number the visits of each dog, from the most recent.
-- Keeping only number 1 gives the last visit of each dog.
SELECT dog_id, visit_date, reason
FROM (
    SELECT
        dog_id,
        visit_date,
        reason,
        ROW_NUMBER() OVER (PARTITION BY dog_id ORDER BY visit_date DESC) AS visit_order
    FROM luck_visits
) AS ordered_visits
WHERE visit_order = 1
ORDER BY dog_id
;

-- RANK: position of each dog by weight inside its breed (ties share a rank).
SELECT
    breed,
    dog_name,
    weight_kg,
    RANK() OVER (PARTITION BY breed ORDER BY weight_kg DESC) AS rank_in_breed
FROM luck_dogs
WHERE weight_kg IS NOT NULL
ORDER BY breed, rank_in_breed
;

-- LAG: the date of the previous visit of the same dog (NULL for the first one).
-- Running total: accumulated spending of the clinic along the year.
SELECT
    visit_date,
    dog_id,
    reason,
    cost,
    LAG(visit_date) OVER (PARTITION BY dog_id ORDER BY visit_date)  AS previous_visit,
    SUM(COALESCE(cost, 0)) OVER (
        ORDER BY visit_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )                                                               AS running_total
FROM luck_visits
ORDER BY visit_date
;


--#- 14. Advanced report
-----------------------------------------------------------------------------
--#4 14. ADVANCED REPORT: annual health report per owner
-----------------------------------------------------------------------------
-- Everything together: several CTEs, joins (including a CROSS JOIN with a
-- one-row total), aggregation, CASE, window functions and nested parentheses.
--
-- For each owner with dogs:
--   - number of dogs, visits and total spending in 2025;
--   - share of the clinic income, as a percentage;
--   - most frequent reason of visit (ties broken alphabetically);
--   - spending level and ranking among all owners;
--   - difference with the owner just above in the ranking.
WITH visits_2025 AS (
    SELECT
        v.visit_id,
        v.reason,
        COALESCE(v.cost, 0)     AS cost,
        d.dog_id,
        d.owner_id
    FROM luck_visits AS v
    INNER JOIN luck_dogs AS d
        ON d.dog_id = v.dog_id
    WHERE v.visit_date BETWEEN '2025-01-01' AND '2025-12-31'
      AND d.owner_id IS NOT NULL
),
owner_totals AS (
    SELECT
        owner_id,
        COUNT(DISTINCT dog_id)  AS dogs_seen,
        COUNT(*)                AS visits,
        SUM(cost)               AS total_cost
    FROM visits_2025
    GROUP BY owner_id
),
reason_counts AS (
    SELECT
        owner_id,
        reason,
        COUNT(*)                AS reason_visits,
        ROW_NUMBER() OVER (
            PARTITION BY owner_id
            ORDER BY COUNT(*) DESC, reason
        )                       AS reason_order
    FROM visits_2025
    GROUP BY owner_id, reason
),
clinic AS (
    SELECT SUM(total_cost) AS clinic_income
    FROM owner_totals
)
SELECT
    o.owner_name,
    o.city,
    t.dogs_seen,
    t.visits,
    t.total_cost,
    ROUND((100.0 * t.total_cost) / c.clinic_income, 1)                     AS income_share_pct,
    r.reason                                                                AS top_reason,
    CASE
        WHEN t.total_cost >= 500 THEN 'High'
        WHEN t.total_cost >= 150 THEN 'Medium'
        ELSE 'Low'
    END                                                                     AS spending_level,
    RANK() OVER (ORDER BY t.total_cost DESC)                                AS spending_rank,
    COALESCE(
        LAG(t.total_cost) OVER (ORDER BY t.total_cost DESC) - t.total_cost,
        0
    )                                                                       AS gap_to_previous
FROM owner_totals AS t
CROSS JOIN clinic AS c                  -- one row: adds the clinic income to every owner
INNER JOIN luck_owners AS o
    ON o.owner_id = t.owner_id
INNER JOIN reason_counts AS r
    ON r.owner_id = t.owner_id
   AND r.reason_order = 1
ORDER BY spending_rank, o.owner_name
;


--#- 15. Parameters
-----------------------------------------------------------------------------
--#5 15. PARAMETERS: parameter fields of LUCK
-----------------------------------------------------------------------------
-- LUCK shows a field for every name written between braces in the editor.
-- Fill in the min_weight_kg field in the parameters panel before running
-- this query, for example with 30.
-- Dogs heavier than the chosen weight.
SELECT dog_name, breed, weight_kg
FROM luck_dogs
WHERE weight_kg > {min_weight_kg}
ORDER BY weight_kg DESC
;

-----------------------------------------------------------------------------
--# END OF THE SHOWCASE
-----------------------------------------------------------------------------
