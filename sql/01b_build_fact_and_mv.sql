-- =============================================================================
-- Build Typed Fact Table + Pre-Aggregated Daily KPI Materialized View
-- =============================================================================

DROP MATERIALIZED VIEW IF EXISTS analytics.mv_daily_zone_kpis;
DROP TABLE IF EXISTS analytics.fact_bookings;

CREATE TABLE analytics.fact_bookings (
    booking_sk             BIGSERIAL PRIMARY KEY,
    booking_id             TEXT NOT NULL,
    customer_id            TEXT NOT NULL,
    booking_date           DATE NOT NULL REFERENCES analytics.dim_date(cal_date),
    settlement_date        DATE REFERENCES analytics.dim_date(cal_date),
    booking_time           TIME NOT NULL,
    booking_timestamp      TIMESTAMP NOT NULL,
    hour_of_day            INT NOT NULL,
    booking_status         TEXT NOT NULL,
    failure_reason         TEXT NOT NULL,
    vehicle_type           TEXT NOT NULL REFERENCES analytics.dim_vehicle_sla(vehicle_type),
    pickup_location        TEXT NOT NULL REFERENCES analytics.dim_zone_manager(pickup_location),
    drop_location          TEXT NOT NULL,
    payment_method         TEXT NOT NULL,
    avg_vtat               NUMERIC(8,2),
    avg_ctat               NUMERIC(8,2),
    booking_value_inr      NUMERIC(12,2),
    ride_distance_km       NUMERIC(8,2),
    driver_rating          NUMERIC(3,2),
    customer_rating        NUMERIC(3,2),
    is_completed           INT NOT NULL,
    is_failed_attempt      INT NOT NULL,
    is_supply_failure      INT NOT NULL,
    is_customer_cancelled  INT NOT NULL,
    is_driver_cancelled    INT NOT NULL,
    is_no_driver_found     INT NOT NULL,
    is_incomplete          INT NOT NULL
);

INSERT INTO analytics.fact_bookings (
    booking_id, customer_id, booking_date, settlement_date, booking_time, booking_timestamp,
    hour_of_day, booking_status, failure_reason, vehicle_type, pickup_location, drop_location,
    payment_method, avg_vtat, avg_ctat, booking_value_inr, ride_distance_km,
    driver_rating, customer_rating, is_completed, is_failed_attempt, is_supply_failure,
    is_customer_cancelled, is_driver_cancelled, is_no_driver_found, is_incomplete
)
SELECT
    REPLACE(TRIM(r.booking_id), '"', ''),
    REPLACE(TRIM(r.customer_id), '"', ''),
    r.booking_date::DATE,
    CASE
        WHEN NULLIF(TRIM(r.booking_value), 'null') IS NULL THEN NULL
        WHEN COALESCE(NULLIF(TRIM(r.payment_method), 'null'), 'No Charge') IN ('Credit Card', 'Debit Card')
            THEN (r.booking_date::DATE + INTERVAL '1 day')::DATE
        ELSE r.booking_date::DATE
    END,
    r.booking_time::TIME,
    (r.booking_date || ' ' || r.booking_time)::TIMESTAMP,
    EXTRACT(HOUR FROM r.booking_time::TIME)::INT,
    TRIM(r.booking_status),
    CASE TRIM(r.booking_status)
        WHEN 'Completed' THEN 'Completed'
        WHEN 'No Driver Found' THEN 'No Driver Available'
        WHEN 'Cancelled by Driver' THEN COALESCE(NULLIF(TRIM(r.driver_cancel_reason), 'null'), 'Driver Cancelled (Unspecified)')
        WHEN 'Cancelled by Customer' THEN COALESCE(NULLIF(TRIM(r.customer_cancel_reason), 'null'), 'Customer Cancelled (Unspecified)')
        ELSE COALESCE(NULLIF(TRIM(r.incomplete_reason), 'null'), 'Incomplete (Unspecified)')
    END,
    TRIM(r.vehicle_type),
    TRIM(r.pickup_location),
    TRIM(r.drop_location),
    COALESCE(NULLIF(TRIM(r.payment_method), 'null'), 'No Charge'),
    NULLIF(TRIM(r.avg_vtat), 'null')::NUMERIC(8,2),
    NULLIF(TRIM(r.avg_ctat), 'null')::NUMERIC(8,2),
    NULLIF(TRIM(r.booking_value), 'null')::NUMERIC(12,2),
    NULLIF(TRIM(r.ride_distance), 'null')::NUMERIC(8,2),
    NULLIF(TRIM(r.driver_ratings), 'null')::NUMERIC(3,2),
    NULLIF(TRIM(r.customer_rating), 'null')::NUMERIC(3,2),
    CASE WHEN TRIM(r.booking_status) = 'Completed' THEN 1 ELSE 0 END,
    CASE WHEN TRIM(r.booking_status) <> 'Completed' THEN 1 ELSE 0 END,
    CASE WHEN TRIM(r.booking_status) IN ('No Driver Found', 'Cancelled by Driver') THEN 1 ELSE 0 END,
    CASE WHEN TRIM(r.booking_status) = 'Cancelled by Customer' THEN 1 ELSE 0 END,
    CASE WHEN TRIM(r.booking_status) = 'Cancelled by Driver' THEN 1 ELSE 0 END,
    CASE WHEN TRIM(r.booking_status) = 'No Driver Found' THEN 1 ELSE 0 END,
    CASE WHEN TRIM(r.booking_status) = 'Incomplete' THEN 1 ELSE 0 END
FROM raw.ncr_ride_bookings r;

CREATE INDEX idx_fact_date ON analytics.fact_bookings (booking_date);
CREATE INDEX idx_fact_pickup ON analytics.fact_bookings (pickup_location);
CREATE INDEX idx_fact_vehicle ON analytics.fact_bookings (vehicle_type);
CREATE INDEX idx_fact_status ON analytics.fact_bookings (booking_status);

-- Materialized View for high-speed monitoring & DirectQuery/SPC benchmarking
CREATE MATERIALIZED VIEW analytics.mv_daily_zone_kpis AS
SELECT
    fb.booking_date,
    zm.ncr_region,
    fb.vehicle_type,
    COUNT(*)                                                AS total_bookings,
    SUM(fb.is_completed)                                    AS completed_bookings,
    SUM(fb.is_failed_attempt)                               AS failed_bookings,
    SUM(fb.is_supply_failure)                               AS supply_failures,
    SUM(fb.is_customer_cancelled)                           AS customer_cancels,
    ROUND(AVG(fb.avg_vtat), 2)                              AS avg_vtat_min,
    ROUND(COALESCE(SUM(CASE WHEN fb.is_completed = 1 THEN fb.booking_value_inr END), 0), 2) AS completed_gmv_inr
FROM analytics.fact_bookings fb
JOIN analytics.dim_zone_manager zm ON fb.pickup_location = zm.pickup_location
GROUP BY 1, 2, 3;

CREATE INDEX idx_mv_daily_zone ON analytics.mv_daily_zone_kpis (booking_date, ncr_region);
