-- =====================================================================
-- Analysis queries. Each block starts with "-- name: <id>" so the notebook
-- can run them by name. Population for rates: buildings with >= 1 unit.
-- =====================================================================

-- name: borough_rates
-- Complaints and violations per 1,000 units, by borough (2022-2024).
WITH units AS (
    SELECT borough, SUM(units) AS units
    FROM building WHERE is_active AND units > 0 GROUP BY borough
), activity AS (
    SELECT borough, SUM(complaints) AS complaints, SUM(violations) AS violations, SUM(class_c) AS class_c
    FROM building_year WHERE units > 0 GROUP BY borough
)
SELECT a.borough, u.units, a.complaints, a.violations, a.class_c,
       ROUND(1000.0 * a.complaints / u.units / 3, 1) AS complaints_per_1k_units_per_year,
       ROUND(1000.0 * a.class_c    / u.units / 3, 1) AS class_c_per_1k_units_per_year
FROM activity a JOIN units u USING (borough)
ORDER BY complaints_per_1k_units_per_year DESC;

-- name: concentration
-- How concentrated are complaints and hazardous violations? Share held by the
-- top 1% / 5% / 10% of buildings, ranked by each measure.
WITH totals AS (
    SELECT building_id, SUM(complaints) AS complaints, SUM(class_c) AS class_c
    FROM building_year WHERE units > 0 GROUP BY building_id
), ranked AS (
    SELECT complaints, class_c,
           PERCENT_RANK() OVER (ORDER BY complaints DESC) AS pr_c,
           PERCENT_RANK() OVER (ORDER BY class_c DESC)    AS pr_v
    FROM totals
)
SELECT t.top_pct,
       ROUND(100.0 * SUM(CASE WHEN pr_c < t.top_pct / 100.0 THEN complaints END) / SUM(complaints), 1) AS pct_of_complaints,
       ROUND(100.0 * SUM(CASE WHEN pr_v < t.top_pct / 100.0 THEN class_c END)    / SUM(class_c), 1)    AS pct_of_class_c
FROM ranked, (SELECT 1 AS top_pct UNION ALL SELECT 5 UNION ALL SELECT 10) t
GROUP BY t.top_pct ORDER BY t.top_pct;

-- name: complaints_predict_violations
-- Do complaints flag future hazards? Buildings bucketed by 2022-2023
-- complaints per unit; outcome = Class C violations per unit in 2024.
WITH history AS (
    SELECT building_id, MAX(units) AS units, SUM(complaints) AS complaints_22_23
    FROM building_year WHERE year IN (2022, 2023) AND units >= 3
    GROUP BY building_id
), outcome AS (
    SELECT building_id, SUM(class_c) AS class_c_2024
    FROM building_year WHERE year = 2024 GROUP BY building_id
), base AS (
    -- every building with >= 3 units is in scope, including those with no activity
    SELECT b.building_id, b.units,
           COALESCE(h.complaints_22_23, 0) AS complaints_22_23,
           COALESCE(o.class_c_2024, 0)     AS class_c_2024
    FROM building b
    LEFT JOIN history h USING (building_id)
    LEFT JOIN outcome o USING (building_id)
    WHERE b.is_active AND b.units >= 3
), bucketed AS (
    SELECT *, CASE
        WHEN complaints_22_23 = 0                        THEN '0 none'
        WHEN 1.0 * complaints_22_23 / units < 0.25       THEN '1 low (<0.25 per unit)'
        WHEN 1.0 * complaints_22_23 / units < 1          THEN '2 medium (0.25-1)'
        WHEN 1.0 * complaints_22_23 / units < 3          THEN '3 high (1-3)'
        ELSE                                                  '4 very high (3+)' END AS complaint_bucket
    FROM base
)
SELECT complaint_bucket,
       COUNT(*)                                                AS buildings,
       SUM(units)                                              AS units,
       ROUND(100.0 * AVG(class_c_2024 > 0), 1)                 AS pct_with_class_c_2024,
       ROUND(100.0 * SUM(class_c_2024) / SUM(units), 1)        AS class_c_per_100_units_2024
FROM bucketed
GROUP BY complaint_bucket ORDER BY complaint_bucket;

-- name: monthly_categories
-- Complaints by month and major category (problem level).
SELECT c.year, c.month, p.major_category, COUNT(*) AS problems
FROM complaint_problem p JOIN complaint c USING (complaint_id)
GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;

-- name: category_mix
SELECT major_category, COUNT(*) AS problems,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM complaint_problem GROUP BY 1 ORDER BY 2 DESC;

-- name: resolution_time
-- Days from complaint received to closure, by urgency of its most urgent problem.
WITH closed AS (
    SELECT c.complaint_id,
           julianday(c.status_date) - julianday(c.received_date) AS days,
           CASE WHEN c.is_heat THEN 'Heat / hot water' ELSE 'Other' END AS kind
    FROM complaint c WHERE c.status = 'CLOSE' AND c.status_date >= c.received_date
), ranked AS (
    SELECT kind, days,
           ROW_NUMBER() OVER (PARTITION BY kind ORDER BY days) AS rn,
           COUNT(*)     OVER (PARTITION BY kind)               AS n
    FROM closed
)
SELECT kind, n AS complaints,
       MAX(CASE WHEN rn = CAST(n * 0.5 AS INTEGER) THEN days END) AS median_days,
       MAX(CASE WHEN rn = CAST(n * 0.9 AS INTEGER) THEN days END) AS p90_days
FROM ranked GROUP BY kind, n;

-- name: violation_class_by_borough
SELECT borough, class, COUNT(*) AS violations,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY borough), 1) AS pct_of_borough,
       ROUND(100.0 * AVG(status = 'Open'), 1) AS pct_still_open
FROM violation WHERE class IN ('A', 'B', 'C')
GROUP BY 1, 2 ORDER BY 1, 2;

-- name: worst_ntas
-- Neighborhoods with the most hazardous violations per 1,000 units (>= 5,000 units).
WITH nta_units AS (
    -- the building registry has no neighborhood, so each building takes it from
    -- its complaint / violation records; buildings with neither are not counted
    SELECT n.nta, SUM(b.units) AS units
    FROM (SELECT building_id, MIN(nta) AS nta
          FROM (SELECT building_id, nta FROM violation UNION ALL SELECT building_id, nta FROM complaint)
          WHERE nta IS NOT NULL GROUP BY building_id) n
    JOIN building b USING (building_id)
    WHERE b.is_active AND b.units > 0
    GROUP BY n.nta
), nta_c AS (
    SELECT nta, SUM(class = 'C') AS class_c FROM violation GROUP BY nta
)
SELECT u.nta, u.units, c.class_c,
       ROUND(1000.0 * c.class_c / u.units / 3, 1) AS class_c_per_1k_units_per_year
FROM nta_units u JOIN nta_c c USING (nta)
WHERE u.units >= 5000
ORDER BY class_c_per_1k_units_per_year DESC LIMIT 15;
