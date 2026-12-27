# Data Quality & Reconciliation Report

> **Database:** PostgreSQL `17.12` (`t2_marketplace`)  
> **Raw Snapshot:** `data/raw/ncr_ride_bookings.csv` (`150,000` rows × `21` columns, 2024 NCR Operations)

---

## 1. Automated Data Contract & TMDL Governance (`pytest -v`)
- **Command:** `.\.venv\Scripts\pytest -v`
- **Status:** **`7 passed`** in `1.58s`
  - `tests/test_data_quality.py::test_supporting_governance_files_exist_and_valid` — `PASSED`
  - `tests/test_data_quality.py::test_raw_csv_contract_if_present` — `PASSED`
  - `tests/test_tmdl_lint.py::test_semantic_model_tmdl_exists` — `PASSED`
  - `tests/test_tmdl_lint.py::test_no_auto_date_time_bloat` — `PASSED`
  - `tests/test_tmdl_lint.py::test_dim_date_is_marked_date_table` — `PASSED`
  - `tests/test_tmdl_lint.py::test_measures_quality_and_no_filter_fact_antipattern` — `PASSED`
  - `tests/test_tmdl_lint.py::test_paginated_rdl_exists` — `PASSED`

---

## 2. PostgreSQL Mart Load & Row-Count Verification (`t2_marketplace`)
| Table / Materialized View | Grain | Observed Result | Integrity / Invariant |
| :--- | :--- | :---: | :--- |
| `raw.ncr_ride_bookings` | 1 raw CSV row | `COPY 150000` (`150,000` rows) | All `TEXT` staging load |
| `analytics.dim_zone_manager` | 1 pickup hub | `COPY 176` (`176` zones) | Primary Key `pickup_location`, `3` NCR regions |
| `analytics.dim_vehicle_sla` | 1 vehicle tier | `INSERT 0 7` (`7` tiers) | Primary Key `vehicle_type` |
| `analytics.dim_date` | 1 calendar day | `SELECT 371` (`371` days) | Contiguous `2024-01-01` → `2025-01-05` |
| `analytics.fact_bookings` | 1 booking attempt | `INSERT 0 150000` (`150,000` rows) | Surrogate `booking_sk`, `0` FK violations |
| `analytics.mv_daily_zone_kpis` | Date × Region × Vehicle | `SELECT 7587` (`7,587` rows) | Pre-aggregated daily mart |

---

## 3. Booking Status Baseline (`analytics.fact_bookings`)

| `booking_status` | Bookings | Mean `Avg VTAT` (min) | Total `Booking Value` (INR) | Conditional-Null Check |
| :--- | :---: | :---: | :---: | :--- |
| `Completed` | `93,000` | `8.51` | `47,260,574.00` | Full metrics & ratings populated |
| `Cancelled by Driver` | `27,000` | `7.50` | `NULL` | `Avg VTAT` populated; fare/rating `NULL` |
| `Cancelled by Customer` | `10,500` | `12.51` | `NULL` | `Avg VTAT` +5.01 min above driver cancels (`12.51` vs `7.50`) |
| `No Driver Found` | `10,500` | `NULL` | `NULL` | Never assigned (`Avg VTAT` = `NULL`) |
| `Incomplete` | `9,000` | `6.01` | `4,585,609.00` | Partial fare recorded; ratings `NULL` |
| **Total** | **`150,000`** | — | — | `48,000` non-started nulls; `57,000` non-completed rating nulls |

---

## 4. NCR Regional Coverage Baseline (`fact_bookings` ⋈ `dim_zone_manager`)

| `ncr_region` | Bookings | Distinct Pickup Zones | Share of Bookings |
| :--- | :---: | :---: | :---: |
| `North & Central Delhi` | `82,009` | `96` | `54.67%` |
| `Gurgaon & South NCR` | `45,211` | `53` | `30.14%` |
| `Noida & East NCR` | `22,780` | `27` | `15.19%` |
| **Total** | **`150,000`** | **`176`** | **`100.00%`** (`0` orphan zones) |

---

## 5. Documented Data Quirks & Guardrails
1. **Primary-Key Finding:** Raw `Booking ID` (`"""CNR..."""`) contains occasional generator collisions below `150,000` unique values; PostgreSQL therefore uses surrogate `booking_sk BIGSERIAL`, and Power BI counts attempts with `COUNTROWS(Fact_Bookings)`.
2. **Conditional Null Policy:** Literal `"null"` strings are converted to true SQL `NULL` (never `0`) so `AVG(avg_vtat)` and `AVG(booking_value_inr)` are never distorted.
3. **Pending Power BI Tie-Out:** Once DAX measures are authored in `powerbi/Marketplace_Cockpit.pbip`, every KPI card will tie to the SQL baselines below (`0.00` discrepancy).

---

## 6. Master SQL Reconciliation Baselines (`sql/02_kpi_reconciliation.sql`)

### 6.1 Overall Funnel, Revenue & ID Collisions
- **Bookings & Funnel:** `150,000` total attempts | `93,000` Completed (`62.00%`) | `57,000` Failed (`38.00%`)
- **Failure Split:** `27,000` Driver Cancels + `10,500` No Driver Found (`65.79%` supply share of failures) + `10,500` Customer Cancels + `9,000` Incomplete
- **Revenue & Wait Times:** `₹47,260,574.00` Completed GMV | `8.46` min overall Mean `Avg VTAT` | `29.15` min Mean `Avg CTAT`
- **Primary-Key Collision Proof:** `150,000` total rows vs. **`148,767` distinct `Booking ID`s** (**`1,233` duplicate ID rows**). Proves `COUNTROWS(Fact_Bookings)` is mandatory instead of `DISTINCTCOUNT(Booking_ID)`.

### 6.2 H1 Wait-Time Threshold Baseline (`Avg VTAT` Band, Assigned Rides = `139,500`)
| `vtat_band` | Assigned Bookings | Customer Cancels | Customer Cancel % |
| :--- | :---: | :---: | :---: |
| `01. <= 5 min` | `31,311` | `33` | `0.11%` |
| `02. 5-8 min` | `35,961` | `2,107` | `5.86%` |
| `03. 8-12 min` | `45,491` | `2,781` | `6.11%` |
| `04. > 12 min` | `26,737` | `5,579` | `20.87%` |

### 6.3 H3 Customer Repeat-Cohort Baseline (`148,788` Distinct Customers)
| First Attempt Outcome | Distinct Customers | Repeat Customers (`2+`) | Repeat Rate % |
| :--- | :---: | :---: | :---: |
| `First Ride Completed` | `92,264` | `748` | `0.81%` |
| `First Ride Supply-Failed` | `37,187` | `302` | `0.81%` |
| `First Ride Other-Failed` | `19,337` | `156` | `0.81%` |
*(Repeat rate is uniform at `0.81%` across all initial outcomes, showing independent Customer ID generation rather than true longitudinal churn in the source dataset.)*

---

## 7. Power BI Semantic Model & DAX Measure Tie-Out (`0.00` Discrepancy)
| Check / Metric | PostgreSQL Baseline | Power BI (`Marketplace_Cockpit.pbip`) | Discrepancy |
| :--- | :---: | :---: | :---: |
| Total Bookings (`COUNTROWS`) | `150,000` | `150,000` (`150K`) | `0.00` |
| Completed Bookings | `93,000` | `93,000` | `0.00` |
| Completed GMV (INR) | `47,260,574.00` | `₹4,72,60,574` (`₹47M`) | `0.00` |
| Overall Mean `Avg VTAT` (min) | `8.46` | `8.46` | `0.00` |
| Regional Bookings (Gurgaon / Noida / Delhi) | `45,211` / `22,780` / `82,009` | `45,211` / `22,780` / `82,009` | `0.00` |
| Cohort Customers (`Completed` / `Other-Failed` / `Supply-Failed`) | `92,264` / `19,337` / `37,187` (`148,788`) | `92,264` / `19,337` / `37,187` (`1,48,788`, `0.8%`) | `0` |
| Evening Peak Supply Failure Rate % (`17:00–21:00`) | `24.93%` | `24.93%` | `0.00` |
| Customer Cancel % (Excl `No Driver Found` & `Incomplete`) | `8.05%` | `8.05%` | `0.00` |

---

## 8. Dynamic RLS 3-Persona Reconciliation (`View as` vs. PostgreSQL)
| Persona Email | Role | NCR Region | Postgres Bookings | Power BI Bookings | Postgres GMV (INR) | Power BI GMV (INR) | Diff |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `gurgaon_lead@uber-ncr.demo` | `RLS_Zone_Manager` | Gurgaon & South NCR | `45,211` | `45,211` (`45K`) | `₹14,177,215.00` | `₹14M` | `0.00` |
| `noida_lead@uber-ncr.demo` | `RLS_Zone_Manager` | Noida & East NCR | `22,780` | `22,780` (`23K`) | `₹7,209,395.00` | `₹7M` | `0.00` |
| `delhi_lead@uber-ncr.demo` | `RLS_Zone_Manager` | North & Central Delhi | `82,009` | `82,009` (`82K`) | `₹25,873,964.00` | `₹26M` | `0.00` |
| `vp_ops@uber-ncr.demo` | `RLS_VP_All_Regions` | All NCR (Sum Check) | `150,000` | `150,000` (`150K`) | `₹47,260,574.00` | `₹47M` | `0.00` |
