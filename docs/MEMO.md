# Executive Decision Memo - Uber NCR Marketplace Health

**To:** VP Marketplace Operations & NCR Regional Leads  
**From:** Nikhil Sharma (Data Analyst)  
**Date:** 2026-12-28  
**Subject:** Cutting 38.0% Marketplace Failure Rate by Prioritizing Supply & Peak-Hub Dispatch

---

### Situation
Across 2024, Uber Delhi-NCR processed **`150,000` booking attempts** across 7 vehicle tiers and 3 operational regions (`North & Central Delhi`, `Gurgaon & South NCR`, `Noida & East NCR`), generating **`₹47,260,574` (`₹47M`)** across **`93,000` completed trips** (`62.0%` completion rate).

### Complication
**`57,000` booking attempts (`38.0%`)** failed to complete normally - comprising **`27,000` driver cancellations (`18.0%`)**, **`10,500` customer cancellations (`7.0%`)**, **`10,500` no-driver-found attempts (`7.0%`)**, and **`9,000` incomplete trips (`6.0%`)** - representing **`~₹29M`** in modeled lost GMV against our `<= 37.0%` failure guardrail (`8.46m` avg pickup wait vs. `<= 8.2m` guardrail).

### Question
Are marketplace failures driven primarily by pickup wait-time breaches (`Avg VTAT`), localized zone/hour mix shifts, or driver-supply shortages - and which operational lever recovers the most revenue?

### Answer (Recommendation First)
1. **Pull the Driver Supply & Acceptance Lever First (`65.79%` of all failures):** `Driver Cancels (27,000) + No Driver Found (10,500) = 37,500` of `57,000` failed rides. Focus peak-hour driver positioning and acceptance incentives on high-failure tiers (`Go Sedan` `38.6%`, `Auto` `38.1%`, and `Bike` `52.3%` SLA breach rate against its `6.0m` target) and top supply-deficit hubs (`Vinobapuri`, `Pragati Maidan`, `Nehru Place`, `Indirapuram`) rather than blanket rider discounts.
2. **Enforce Dynamic Pickup-Wait Guardrails (`H1` Supported):** Customer cancellation jumps **`+14.30 pp`** once `Avg VTAT` exceeds `10 min` (`0.11%` at `<= 5m` vs. `14.41%` at `> 10m`, and `20.87%` past `12m`; `p < 0.001`). Use the **What-If VTAT Simulator** (`P_Target_VTAT_Min`) to cap surge-zone promised ETAs at `<= 8.2 min`.
3. **Operationalize Weekly RLS & Paginated Ops Reviews:** Roll out the Dynamic RLS cockpit (`gurgaon_lead@uber-ncr.demo`, `noida_lead@uber-ncr.demo`, `delhi_lead@uber-ncr.demo`) alongside the weekly **Paginated Breach Ops Pack** (`120` zones breaching `> 37.0%` failure: `65` Delhi, `35` Gurgaon, `20` Noida) and daily `±3σ` SPC alerts (`2024-05-16` Noida `+3σ` breach).

### Three Supporting Proof Points
- **Zero-Discrepancy SQL Audit:** All `150,000` bookings (`₹47,260,574.00` GMV), `148,788` customer cohorts, and all 3 Dynamic RLS regional totals (`45,211` / `22,780` / `82,009`) tie to **`0.00` discrepancy** against `sql/02_kpi_reconciliation.sql` and pass all `7` `pytest` contract & TMDL governance checks.
- **Statistical & Mix Proof (`H1-H3`):** `H1` confirms wait-time elasticity (`z = 69.65`, `p < 0.001`). `H2` shows localized zone spread (`34.77%` Best-5 vs. `42.85%` Worst-5, `+8.08 pp`), while macro-region variance is flat (`p = 0.5486`) and Kitagawa Evening Peak vs. Midday decomposition (`-0.13 pp`) proves vehicle mix (`+0.01 pp`) does not drive peak risk. `H3` confirms `65.79%` supply share, while synthetic customer IDs show uniform `0.81%` repeat booking (`p = 0.9926`).
- **VertiPaq & Query Speedups:** DAX Studio v1 -> v2 tuning cut VertiPaq RAM by **`31.8%`** (`28.93 MiB -> 19.74 MiB`, `Fact_Bookings` `-40.0%`) and accelerated cold-cache Regional Matrix latency by **`23.3%`** (`43 ms -> 33 ms`, `0 CallbackDataID`).

### Risks & Next Step
- **Limitations:** `Estimated Lost GMV` (`~₹29M`) is modeled from vehicle-tier completed average fares because cancelled attempts lack fares in raw telemetry; `dim_zone_manager.csv` and `api_ncr_sla_policy.json` are derived governance lookups explicitly separated from raw data.
- **Next Experiment:** Launch a **4-week geo-cluster switchback pilot** offering peak-hour (`17:00-21:00`) driver acceptance incentives across the top 10 supply-breach pickup zones (`NCR_Breach_Ops_Pack.rdl`), monitored daily via the `±3σ` SPC p-chart (`src/run_daily_ops_check.py`).
