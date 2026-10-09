-- =====================================================================
-- Clean model built from the raw HPD extracts (SQLite)
-- =====================================================================
PRAGMA journal_mode = OFF;
PRAGMA synchronous = OFF;

-- ---------- buildings: one row per HPD building with a unit count ------
DROP TABLE IF EXISTS building;
CREATE TABLE building AS
SELECT CAST(buildingid AS INTEGER)                                   AS building_id,
       boro                                                          AS borough,
       zip,
       CAST(communityboard AS INTEGER)                               AS community_board,
       managementprogram                                             AS management_program,
       CAST(legalstories AS INTEGER)                                 AS stories,
       COALESCE(CAST(legalclassa AS INTEGER), 0)
         + COALESCE(CAST(legalclassb AS INTEGER), 0)                 AS units,
       recordstatus = 'Active'                                       AS is_active
FROM raw_buildings;
CREATE UNIQUE INDEX ix_building ON building (building_id);

-- ---------- complaints: the raw feed is one row per *problem*; a complaint
-- can list several problems, so roll up to one row per complaint -----------
DROP TABLE IF EXISTS complaint;
CREATE TABLE complaint AS
SELECT CAST(complaint_id AS INTEGER)                                 AS complaint_id,
       CAST(MIN(building_id) AS INTEGER)                             AS building_id,
       MIN(borough)                                                  AS borough,
       MIN(nta)                                                      AS nta,
       MIN(post_code)                                                AS zip,
       date(MIN(received_date))                                      AS received_date,
       CAST(strftime('%Y', MIN(received_date)) AS INTEGER)           AS year,
       CAST(strftime('%m', MIN(received_date)) AS INTEGER)           AS month,
       date(MAX(complaint_status_date))                              AS status_date,
       MIN(complaint_status)                                         AS status,
       COUNT(*)                                                      AS n_problems,
       MAX(type IN ('EMERGENCY', 'IMMEDIATE EMERGENCY'))             AS is_emergency,
       MAX(major_category = 'HEAT/HOT WATER')                        AS is_heat
FROM raw_complaints
GROUP BY complaint_id;
CREATE INDEX ix_complaint_building ON complaint (building_id, year);

-- problem-level detail kept for category analysis
DROP TABLE IF EXISTS complaint_problem;
CREATE TABLE complaint_problem AS
SELECT CAST(problem_id AS INTEGER)    AS problem_id,
       CAST(complaint_id AS INTEGER)  AS complaint_id,
       major_category,
       minor_category,
       problem_code,
       type                           AS urgency
FROM raw_complaints;

-- ---------- violations -------------------------------------------------
-- Class A = non-hazardous, B = hazardous, C = immediately hazardous
-- (e.g. no heat, lead paint, rodents), I = information orders.
DROP TABLE IF EXISTS violation;
CREATE TABLE violation AS
SELECT CAST(violationid AS INTEGER)                         AS violation_id,
       CAST(buildingid AS INTEGER)                          AS building_id,
       boro                                                 AS borough,
       nta,
       zip,
       date(inspectiondate)                                 AS inspection_date,
       CAST(strftime('%Y', inspectiondate) AS INTEGER)      AS year,
       CAST(strftime('%m', inspectiondate) AS INTEGER)      AS month,
       class,
       violationstatus                                      AS status
FROM raw_violations;
CREATE INDEX ix_violation_building ON violation (building_id, year);

-- ---------- building x year fact table --------------------------------
DROP TABLE IF EXISTS building_year;
CREATE TABLE building_year AS
WITH c AS (
    SELECT building_id, year, COUNT(*) AS complaints, SUM(is_heat) AS heat_complaints
    FROM complaint GROUP BY 1, 2
), v AS (
    SELECT building_id, year,
           COUNT(*)                      AS violations,
           SUM(class = 'C')              AS class_c,
           SUM(class = 'B')              AS class_b,
           SUM(status = 'Open')          AS still_open
    FROM violation GROUP BY 1, 2
), keys AS (
    SELECT building_id, year FROM c UNION SELECT building_id, year FROM v
)
SELECT k.building_id, k.year, b.borough, b.zip, b.units,
       COALESCE(c.complaints, 0)       AS complaints,
       COALESCE(c.heat_complaints, 0)  AS heat_complaints,
       COALESCE(v.violations, 0)       AS violations,
       COALESCE(v.class_c, 0)          AS class_c,
       COALESCE(v.class_b, 0)          AS class_b,
       COALESCE(v.still_open, 0)       AS still_open
FROM keys k
LEFT JOIN c ON c.building_id = k.building_id AND c.year = k.year
LEFT JOIN v ON v.building_id = k.building_id AND v.year = k.year
LEFT JOIN building b ON b.building_id = k.building_id;
CREATE INDEX ix_by ON building_year (building_id, year);

DROP TABLE raw_complaints;
DROP TABLE raw_violations;
DROP TABLE raw_buildings;
VACUUM;
