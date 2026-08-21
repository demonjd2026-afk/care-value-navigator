-- ============================================================================
-- CARE VALUE NAVIGATOR — Databricks Genie Contest Entry
-- Bronze → Silver → Gold build script (Databricks Free Edition / Unity Catalog)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- SOURCE DATASETS (download as CSV, no auth, no rate limit — public domain)
-- ----------------------------------------------------------------------------
-- 1. Hospital General Information
--    https://data.cms.gov/provider-data/dataset/xubh-q36u
--    -> hospital identity, address, ownership type, overall star rating
--
-- 2. Medicare Inpatient Hospitals by Provider and Service
--    https://data.cms.gov/provider-summary-by-type-of-service/medicare-inpatient-hospitals
--    -> per-hospital, per-DRG: discharges, avg covered charges, avg Medicare payment
--
-- 3. Complications and Deaths - Hospital  (readmission/complication measures)
--    https://data.cms.gov/provider-data/topics/hospitals
--    -> per-hospital quality measures (readmission rate, mortality rate, by measure_id)
--
-- Download each as CSV, upload to a Unity Catalog Volume, e.g.:
--   /Volumes/main/care_value_navigator/raw_files/hospital_general_info.csv
--   /Volumes/main/care_value_navigator/raw_files/inpatient_by_provider_drg.csv
--   /Volumes/main/care_value_navigator/raw_files/complications_deaths.csv
-- ----------------------------------------------------------------------------

CREATE CATALOG IF NOT EXISTS main;
CREATE SCHEMA IF NOT EXISTS main.care_value_navigator;
USE CATALOG main;
USE SCHEMA care_value_navigator;

CREATE VOLUME IF NOT EXISTS raw_files;

-- ============================================================================
-- BRONZE — raw load, minimal typing, keep source columns as-is
-- ============================================================================

CREATE OR REPLACE TABLE bronze_hospital_general_info
TBLPROPERTIES ('delta.columnMapping.mode' = 'name', 'delta.minReaderVersion' = '2', 'delta.minWriterVersion' = '5')
AS SELECT * FROM read_files(
  '/Volumes/main/care_value_navigator/raw_files/hospital_general_info.csv',
  format => 'csv',
  header => true,
  inferSchema => false
);

CREATE OR REPLACE TABLE bronze_inpatient_by_provider_drg
TBLPROPERTIES ('delta.columnMapping.mode' = 'name', 'delta.minReaderVersion' = '2', 'delta.minWriterVersion' = '5')
AS SELECT * FROM read_files(
  '/Volumes/main/care_value_navigator/raw_files/inpatient_by_provider_drg.json',
  format => 'json'
);

CREATE OR REPLACE TABLE bronze_complications_deaths
TBLPROPERTIES ('delta.columnMapping.mode' = 'name', 'delta.minReaderVersion' = '2', 'delta.minWriterVersion' = '5')
AS SELECT * FROM read_files(
  '/Volumes/main/care_value_navigator/raw_files/complications_deaths.csv',
  format => 'csv',
  header => true,
  inferSchema => false
);

-- ============================================================================
-- SILVER — cleaned, typed, standardized join key
-- Note: exact source column names vary slightly by CMS refresh — adjust the
-- `AS` aliases below to match the header row you actually downloaded.
-- ============================================================================

CREATE OR REPLACE TABLE silver_hospital AS
SELECT
  `Facility ID`                 AS hospital_id,        -- CMS Certification Number (CCN)
  `Facility Name`                AS hospital_name,
  `Address`                      AS address,
  `City/Town`                    AS city,
  `State`                        AS state,
  `ZIP Code`                      AS zip,
  `Hospital Type`                AS hospital_type,
  `Hospital Ownership`           AS ownership_type,
  TRY_CAST(`Hospital overall rating` AS INT) AS overall_rating  -- CMS uses "Not Available" as a placeholder; TRY_CAST nulls it instead of erroring
FROM bronze_hospital_general_info;

CREATE OR REPLACE TABLE silver_hospital_cost AS
SELECT
  `Rndrng_Prvdr_CCN`             AS hospital_id,
  `DRG_Cd`                       AS drg_code,
  `DRG_Desc`                     AS drg_description,
  TRY_CAST(`Tot_Dschrgs` AS INT)        AS total_discharges,
  TRY_CAST(`Avg_Submtd_Cvrd_Chrg` AS DOUBLE) AS avg_covered_charges,
  TRY_CAST(`Avg_Tot_Pymt_Amt` AS DOUBLE)     AS avg_total_payments,
  TRY_CAST(`Avg_Mdcr_Pymt_Amt` AS DOUBLE)    AS avg_medicare_payments
FROM bronze_inpatient_by_provider_drg;

CREATE OR REPLACE TABLE silver_hospital_quality AS
SELECT
  `Facility ID`                 AS hospital_id,
  `Measure ID`                   AS measure_id,
  `Measure Name`                  AS measure_name,
  TRY_CAST(`Score` AS DOUBLE)    AS score,   -- CMS suppresses small-sample scores as "Not Available"; TRY_CAST nulls them instead of erroring
  `Compared to National`         AS national_comparison
FROM bronze_complications_deaths;

-- ============================================================================
-- GOLD — star schema Genie will query
-- ============================================================================

CREATE OR REPLACE TABLE dim_hospital AS
SELECT DISTINCT
  hospital_id, hospital_name, address, city, state, zip,
  hospital_type, ownership_type, overall_rating
FROM silver_hospital;

CREATE OR REPLACE TABLE dim_drg AS
SELECT DISTINCT drg_code, drg_description
FROM silver_hospital_cost;

CREATE OR REPLACE TABLE fact_hospital_cost AS
SELECT
  hospital_id, drg_code, total_discharges,
  avg_covered_charges, avg_total_payments, avg_medicare_payments
FROM silver_hospital_cost;

CREATE OR REPLACE TABLE fact_hospital_quality AS
SELECT
  hospital_id, measure_id, measure_name, score, national_comparison
FROM silver_hospital_quality;

-- ============================================================================
-- Table comments — Genie reads these directly, always fill them in
-- ============================================================================

COMMENT ON TABLE dim_hospital IS
  'One row per hospital: identity, location, ownership type, and overall CMS star rating (1-5).';
COMMENT ON TABLE dim_drg IS
  'Reference list of Medicare Severity Diagnosis Related Groups (DRGs) — the procedure/condition grouping used for cost comparisons.';
COMMENT ON TABLE fact_hospital_cost IS
  'One row per hospital per DRG: discharge volume and average charges/payments for that procedure at that hospital.';
COMMENT ON TABLE fact_hospital_quality IS
  'One row per hospital per quality measure (e.g. readmission rate, mortality rate): the score and how it compares to the national average.';
