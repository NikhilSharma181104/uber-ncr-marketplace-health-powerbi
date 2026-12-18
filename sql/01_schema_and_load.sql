-- =============================================================================
-- Uber NCR Marketplace Health Cockpit: PostgreSQL Dimensional Mart & Materialized View
-- Database: t2_marketplace
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS analytics;

-- 1. Raw Landing Table (all TEXT so literal "null" & quoted IDs ingest cleanly)
DROP TABLE IF EXISTS raw.ncr_ride_bookings CASCADE;
CREATE TABLE raw.ncr_ride_bookings (
    booking_date           TEXT,
    booking_time           TEXT,
    booking_id             TEXT,
    booking_status         TEXT,
    customer_id            TEXT,
    vehicle_type           TEXT,
    pickup_location        TEXT,
    drop_location          TEXT,
    avg_vtat               TEXT,
    avg_ctat               TEXT,
    cancelled_by_customer  TEXT,
    customer_cancel_reason TEXT,
    cancelled_by_driver    TEXT,
    driver_cancel_reason   TEXT,
    incomplete_rides       TEXT,
    incomplete_reason      TEXT,
    booking_value          TEXT,
    ride_distance          TEXT,
    driver_ratings         TEXT,
    customer_rating        TEXT,
    payment_method         TEXT
);

-- 2. Zone Manager Dimension (RLS Governance)
DROP TABLE IF EXISTS analytics.dim_zone_manager CASCADE;
CREATE TABLE analytics.dim_zone_manager (
    pickup_location TEXT PRIMARY KEY,
    ncr_region      TEXT NOT NULL,
    manager_name    TEXT NOT NULL,
    manager_email   TEXT NOT NULL
);

-- 3. Vehicle SLA Policy Dimension (mirrors api_ncr_sla_policy.json)
DROP TABLE IF EXISTS analytics.dim_vehicle_sla CASCADE;
CREATE TABLE analytics.dim_vehicle_sla (
    vehicle_type    TEXT PRIMARY KEY,
    vehicle_tier    TEXT NOT NULL,
    target_vtat_min NUMERIC(4,1) NOT NULL,
    base_fare_inr   NUMERIC(8,2) NOT NULL,
    surge_cap_mult  NUMERIC(4,2) NOT NULL
);

INSERT INTO analytics.dim_vehicle_sla VALUES
    ('eBike',         'Two-Wheeler EV', 6.0,  25.00,  1.80),
    ('Bike',          'Two-Wheeler',    6.0,  25.00,  1.80),
    ('Auto',          'Three-Wheeler',  7.5,  35.00,  1.60),
    ('Go Mini',       'Economy Cab',    8.5,  60.00,  2.00),
    ('Go Sedan',      'Compact Sedan',  8.5,  75.00,  2.00),
    ('Premier Sedan', 'Comfort Sedan',  9.5,  110.00, 2.20),
    ('Uber XL',       'SUV / XL',       11.0, 160.00, 2.50);

-- 4. Contiguous Date Dimension (2024-01-01 to 2025-01-05)
DROP TABLE IF EXISTS analytics.dim_date CASCADE;
CREATE TABLE analytics.dim_date AS
SELECT
    d::DATE                                     AS cal_date,
    EXTRACT(YEAR FROM d)::INT                   AS cal_year,
    'Q' || EXTRACT(QUARTER FROM d)::INT         AS cal_quarter,
    EXTRACT(MONTH FROM d)::INT                  AS month_num,
    TO_CHAR(d, 'Mon')                           AS month_short,
    TO_CHAR(d, 'YYYY-MM')                       AS year_month,
    EXTRACT(ISODOW FROM d)::INT                 AS day_of_week_num,
    TO_CHAR(d, 'Dy')                            AS day_name,
    CASE WHEN EXTRACT(ISODOW FROM d) >= 6 THEN 'Weekend' ELSE 'Weekday' END AS day_category
FROM generate_series('2024-01-01'::DATE, '2025-01-05'::DATE, INTERVAL '1 day') AS d;

ALTER TABLE analytics.dim_date ADD PRIMARY KEY (cal_date);
