-- =============================================================================
-- Uber NCR Marketplace Health Cockpit: Master KPI Reconciliation (PostgreSQL)
-- =============================================================================

-- 1. Overall Marketplace Funnel & Revenue
SELECT
    COUNT(*)                                                                AS total_bookings,
    SUM(is_completed)                                                       AS completed_bookings,
    SUM(is_failed_attempt)                                                  AS failed_bookings,
    ROUND(100.0 * SUM(is_failed_attempt) / COUNT(*), 2)                     AS failure_rate_pct,
    SUM(is_driver_cancelled)                                                AS driver_cancels,
    SUM(is_customer_cancelled)                                              AS customer_cancels,
    SUM(is_no_driver_found)                                                 AS no_driver_found,
    SUM(is_incomplete)                                                      AS incomplete_rides,
    ROUND(100.0 * SUM(is_supply_failure) / NULLIF(SUM(is_failed_attempt),0), 2) AS supply_share_of_failures_pct,
    ROUND(COALESCE(SUM(CASE WHEN is_completed = 1 THEN booking_value_inr END), 0), 2) AS completed_gmv_inr,
    ROUND(AVG(avg_vtat), 2)                                                 AS avg_vtat_min,
    ROUND(AVG(avg_ctat), 2)                                                 AS avg_ctat_min
FROM analytics.fact_bookings;

-- 2. Booking ID Uniqueness Check
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT booking_id) AS distinct_booking_ids,
    COUNT(*) - COUNT(DISTINCT booking_id) AS duplicate_id_rows
FROM analytics.fact_bookings;

-- 3. Regional Baseline (Dynamic RLS Persona Tie-Out)
SELECT
    zm.ncr_region,
    zm.manager_email,
    COUNT(*) AS total_bookings,
    SUM(fb.is_completed) AS completed_bookings,
    ROUND(100.0 * SUM(fb.is_failed_attempt) / COUNT(*), 2) AS failure_rate_pct,
    ROUND(AVG(fb.avg_vtat), 2) AS avg_vtat_min,
    ROUND(SUM(CASE WHEN fb.is_completed = 1 THEN fb.booking_value_inr ELSE 0 END), 2) AS completed_gmv_inr
FROM analytics.fact_bookings fb
JOIN analytics.dim_zone_manager zm ON fb.pickup_location = zm.pickup_location
GROUP BY 1, 2
ORDER BY total_bookings DESC;

-- 4. H1 VTAT Band Customer Abandonment (Assigned Rides Only)
SELECT
    CASE
        WHEN avg_vtat <= 5  THEN '01. <= 5 min'
        WHEN avg_vtat <= 8  THEN '02. 5-8 min'
        WHEN avg_vtat <= 12 THEN '03. 8-12 min'
        ELSE '04. > 12 min'
    END AS vtat_band,
    COUNT(*) AS assigned_bookings,
    SUM(is_customer_cancelled) AS customer_cancels,
    ROUND(100.0 * SUM(is_customer_cancelled) / COUNT(*), 2) AS customer_cancel_pct
FROM analytics.fact_bookings
WHERE avg_vtat IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- 5. Repeat-Rider Cohort Reconciliation (Matches Dim_Customer_Cohort!)
WITH cust AS (
    SELECT
        customer_id,
        COUNT(*) AS attempts,
        (ARRAY_AGG(booking_status ORDER BY booking_timestamp ASC))[1] AS first_status
    FROM analytics.fact_bookings
    GROUP BY customer_id
)
SELECT
    CASE WHEN first_status = 'Completed' THEN 'First Ride Completed'
         WHEN first_status IN ('No Driver Found', 'Cancelled by Driver') THEN 'First Ride Supply-Failed'
         ELSE 'First Ride Other-Failed' END AS first_attempt_outcome,
    COUNT(*) AS distinct_customers,
    SUM(CASE WHEN attempts >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN attempts >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
FROM cust
GROUP BY 1;
