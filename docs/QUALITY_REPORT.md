# Data Quality & Reconciliation Report

> **Database:** PostgreSQL `17.12` (`t2_marketplace`)  
> **Raw Snapshot:** `data/raw/ncr_ride_bookings.csv` (`150,000` rows × `21` columns, 2024 NCR Operations)

---

## 1. Automated Data Contract (`pytest -v`)
- **Command:** `.\.venv\Scripts\pytest -v`
- **Status:** **`2 passed`** in `1.60s`
  - `tests/test_data_quality.py::test_supporting_governance_files_exist_and_valid` — `PASSED`
  - `tests/test_data_quality.py::test_raw_csv_contract_if_present` — `PASSED`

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
3. **Pending Power BI Tie-Out:** Once the `.pbip` semantic model imports `analytics.*`, `sql/02_kpi_reconciliation.sql` will reconcile every DAX card (`150,000`, `93,000`, `₹47,260,574.00`, `8.51`) to `0.00` difference.
