-- =============================================================================
-- 01_create_schemas.sql
-- Purpose: Create the three logical layers of ecommerce_analytics
--   1. staging   : 1:1 cleaned CSV landing tables
--   2. warehouse : Star-schema dimensions and fact tables
--   3. analytics : Reusable, join-safe analytical views
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS warehouse;
CREATE SCHEMA IF NOT EXISTS analytics;

COMMENT ON SCHEMA staging   IS 'Cleaned source datasets loaded directly from data/processed/*.csv';
COMMENT ON SCHEMA warehouse IS 'Dimensional warehouse (star-schema dimensions and fact tables)';
COMMENT ON SCHEMA analytics IS 'Reusable, pre-aggregated analytical views for SQL, Excel, and Power BI';
