# Uber NCR Marketplace Health Cockpit (Enterprise Power BI `.pbip` + PostgreSQL)

[![T2 Governance & TMDL Lint CI](https://github.com/NikhilSharma181104/uber-ncr-marketplace-health-powerbi/actions/workflows/ci_tmdl_lint.yml/badge.svg)](https://github.com/NikhilSharma181104/uber-ncr-marketplace-health-powerbi/actions/workflows/ci_tmdl_lint.yml)

> **End-to-end Marketplace Operations Analytics platform** built on **150,000 raw ride-booking records** (`ncr_ride_bookings.csv`), backed by a **PostgreSQL Dimensional Mart**, **Git-diffable `.pbip`/TMDL Star Schema (`42` measures, `2` Calculation Groups)**, **Dynamic RLS**, **Native DAX SVG Visuals**, **Python `±3σ` SPC Control Charts**, **Paginated `.rdl` Ops Pack**, **7 Mobile Portrait Layouts**, **GitHub Actions TMDL CI**, and a **DAX Studio v1→v2 Performance Audit**.

---

## 1. Executive Outcome
- **Diagnosed `57,000` failed booking attempts (`38.0%` failure rate; `~₹29M` modeled lost GMV)** across `150,000` 2024 NCR bookings, proving **`65.79%` (`37,500`)** stem from **supply-side friction** (`27,000` Driver Cancels + `10,500` No Driver Found) — recommending peak-hour driver positioning on high-breach tiers (`Go Sedan` `38.6%`, `Bike` `52.3%` SLA breach) over blanket rider promos.
- **Zero-Discrepancy SQL & RLS Reconciliation:** Every KPI (`₹47,260,574.00` Completed GMV) and all 3 Dynamic RLS regional personas (`45,211` / `22,780` / `82,009`) tie to **`0.00` discrepancy** against [sql/02_kpi_reconciliation.sql](sql/02_kpi_reconciliation.sql) and pass `7/7` `pytest` checks.
- **DAX Studio v1 → v2 Optimization:** Reduced VertiPaq RAM by **`31.8%`** (`28.93 MiB` → `19.74 MiB`; `Fact_Bookings` `-40.0%`) and accelerated cold-cache Regional Matrix latency by **`23.3%`** (`43 ms` → `33 ms`, `0 CallbackDataID`).

---

## 2. Dashboard Showcase ("Dashboard That Argues Back")
Every page enforces operational accountability: **Decision Owner**, **SLA Guardrails**, live **DAX Breach Verdict (`[Argues Back Verdict]`)**, and recommended lever (`Supply` / `Promise` / `Mix`), paired with **Mobile Portrait layouts** across all 7 report views.

| Executive Health & North Star (`Exec`) | Cancellation Forensics & Cohort (`Forensics`) |
| :---: | :---: |
| ![Exec Health](docs/images/01_exec_health.png) | ![Cancellation Forensics](docs/images/02_cancellation_forensics.png) |

| Supply vs. Promise Lab (`Lab`) | Delhi-NCR Hotspots & Conversion Funnel (`Geo`) |
| :---: | :---: |
| ![Supply vs Promise](docs/images/03_supply_vs_promise_lab.png) | ![Geo & Funnel](docs/images/04_ncr_geo_and_funnel.png) |

| Python `±3σ` SPC (`SPC`) & Paginated `.rdl` | Zone Drillthrough Audit Log & Hover QuickView |
| :---: | :---: |
| ![SPC Anomaly Monitor](docs/images/05_spc_rls_and_paginated.png) | ![Zone Drillthrough](docs/images/06_zone_drillthrough_audit.png) |

<details>
<summary><strong>View Custom Hover Tooltip, All 7 Mobile Portrait Views & Exported Paginated PDF Ops Packs</strong></summary>

- **Custom Hover Tooltip (`TT_Zone_QuickView`):** ![QuickView Tooltip](docs/images/07_tt_zone_quickview.png)
- **Paginated `.rdl` Regional Ops Packs (`120` Breach Zones > 37.0%):**
  - [Gurgaon & South NCR (35 Zones)](powerbi/paginated/exports/NCR_Breach_Ops_Pack_Gurgaon_South_NCR.pdf)
  - [Noida & East NCR (20 Zones)](powerbi/paginated/exports/NCR_Breach_Ops_Pack_Noida_East_NCR.pdf)
  - [North & Central Delhi (65 Zones)](powerbi/paginated/exports/NCR_Breach_Ops_Pack_North_Central_Delhi.pdf)

| `Exec` Mobile | `Forensics` Mobile | `Lab` Mobile | `Geo` Mobile |
| :---: | :---: | :---: | :---: |
| ![Exec Mobile](docs/images/mobile/01_exec_health_mobile.png) | ![Forensics Mobile](docs/images/mobile/02_cancellation_forensics_mobile.png) | ![Lab Mobile](docs/images/mobile/03_supply_vs_promise_lab_mobile.png) | ![Geo Mobile](docs/images/mobile/04_ncr_geo_and_funnel_mobile.png) |

| `SPC` Mobile | `Drillthrough` Mobile | `QuickView` Mobile |
| :---: | :---: | :---: |
| ![SPC Mobile](docs/images/mobile/05_spc_anomaly_monitor_mobile.png) | ![Drillthrough Mobile](docs/images/mobile/06_zone_drillthrough_audit_mobile.png) | ![Tooltip Mobile](docs/images/mobile/07_tt_zone_quickview_mobile.png) |

</details>

---

## 3. System Architecture & 7-Table Star Schema

```mermaid
flowchart LR
    A["Raw CSV (150k rows)<br/>ncr_ride_bookings.csv"] --> B["PostgreSQL Mart<br/>dim_* + fact_bookings + mv_daily_zone_kpis"]
    A --> C["Power Query M ETL<br/>fnCleanQuotedText + Cohort + JSON SLA"]
    D["JSON SLA Feed<br/>api_ncr_sla_policy.json"] --> C
    E["Zone RLS Mapping<br/>dim_zone_manager.csv"] --> B & C
    C --> F["Power BI .pbip (TMDL)<br/>7-Table Star Schema + 2 Calc Groups + SVG + Dynamic RLS"]
    B -. "SQL Tie-Out &<br/>DirectQuery/Composite Benchmark" .-> F
    B --> G["Paginated Ops Pack (.rdl)<br/>+ Nightly Python SPC Digest"]
    F --> H["DAX Studio v1->v2 Audit +<br/>GitHub Actions TMDL CI"]
```

---

## 4. Hypotheses, Statistical Proof & Kitagawa Decomposition ([docs/HYPOTHESES.md](docs/HYPOTHESES.md))

| ID | Hypothesis | Statistical / Analytical Evidence | Verdict |
| :--- | :--- | :--- | :---: |
| **H1** | Customer cancellation rises past an `Avg VTAT` threshold (`>= +5.0 pp`) | `VTAT <= 5m`: **`0.11%`** (`n=31,311`) vs. `VTAT > 10m`: **`14.41%`** (`n=48,293`); Lift = **`+14.30 pp`**, `z = 69.65`, **`p < 0.001`** (`20.87%` past `12m`) | **Supported** |
| **H2** | Failures concentrate in specific Zones × Peak Hours (`>= +8.0 pp`) | Best-5 zones **`34.77%`** vs. Worst-5 **`42.85%`** (`+8.08 pp`), but macro-region Chi2 **`p = 0.5486`**; Kitagawa (Evening Peak − Midday by Vehicle): **`-0.13 pp`** (`Rate = -0.14 pp`, `Mix = +0.01 pp`) | **Rejected** |
| **H3** | Supply failures drive `>= 55%` of failures & depress repeat bookings | Supply Share = **`65.79%`** (`37,500 / 57,000`); repeat rate is flat **`0.81%`** vs. **`0.81%`** (`-0.00 pp`, `p = 0.9926` — independent synthetic IDs) | **Partial** *(Supply Confirmed)* |

---

## 5. DAX Studio Performance Audit ([docs/PERFORMANCE_AUDIT.md](docs/PERFORMANCE_AUDIT.md)) & Storage Mode Trade-Offs

| Metric / Visual | v1 Baseline | v2 Optimized | Change | Key Tuning Action |
| :--- | :---: | :---: | :---: | :--- |
| VertiPaq Model Size (`View Metrics`) | `28.93 MiB` | `19.74 MiB` | **`-31.8%`** | Hourly `Booking_Timestamp` (`-90.1%`) + 15-min `Booking_Time` (`> -95%`); `Auto date/time` OFF |
| `Fact_Bookings` Table Footprint | `23.02 MiB` | `13.81 MiB` | **`-40.0%`** | `1,49,532 → 8,717` timestamp & `62,910 → 96` time cardinality |
| Regional Matrix (`Server Timings` Cold) | `43 ms` | `33 ms` | **`-23.3%`** | `VAR` reuse, pure SE scans (`6 ms SE`), `0 CallbackDataID` |
| Decomposition Tree (`Server Timings` Cold) | `27 ms` | `24 ms` | **`-11.1%`** | Single `3 ms` Storage Engine scan (`39,984` rows), `0 CallbackDataID` |

- **Storage Mode Decision ([docs/DECISIONS.md](docs/DECISIONS.md)):** Benchmarked live against PostgreSQL `t2_marketplace`: Pure DirectQuery took **`1,578 ms`** for the Regional Matrix (`1,704 ms` with `MEDIAN`, `55 ms` slicer); Composite (`Dual` dimensions + DirectQuery fact) cut the cold `Region` slicer to **`31 ms`** while keeping Matrix scans on SQL (`1,850 ms`); selected **Import + Incremental Refresh (`RangeStart`/`RangeEnd`)** for sub-second UX, full Calculation Groups, and `MEDIAN` support.

---

## 6. Repository Structure & How to Reproduce

```text
├── .github/workflows/ci_tmdl_lint.yml     # Automated pytest + TMDL & RDL CI gate
├── docs/                                  # Brief, Memo, Runbook, Decisions, Metrics, Performance & Quality Reports + 14 PNGs
├── logs/                                  # Nightly ±3σ SPC operational digest (DAILY_OPS_DIGEST.md)
├── powerbi/
│   ├── Marketplace_Cockpit.pbip           # Version-controlled PBIR + TMDL Power BI Project
│   ├── paginated/                         # NCR_Breach_Ops_Pack.rdl + 3 regional PDF exports
│   ├── reports/                           # Performance Analyzer V1 & V2 JSON traces
│   ├── assets/icons/                      # Custom monochrome SVGs & legends
│   └── scripts/spc_control_chart.py       # Embedded ±3σ SPC Binomial p-Chart & VTAT Monitor
├── sql/                                   # PostgreSQL DDL, Materialized View, and KPI/RLS reconciliation queries
├── src/                                   # Governance prep, H1–H3 hypothesis tests, nightly SPC digest script
└── tests/                                 # test_data_quality.py + test_tmdl_lint.py (7 automated checks)
```

1. Clone this repository and place `ncr_ride_bookings.csv` inside `data/raw/`.
2. Create `.env` from `.env.example`, create PostgreSQL DB `t2_marketplace`, and run `sql/01_schema_and_load.sql`, `\copy` loads, and `sql/01b_build_fact_and_mv.sql`.
3. Run data-contract tests, H1–H3 stats, nightly SPC check, and TMDL linter:
   `pip install pandas numpy scipy statsmodels psycopg2-binary python-dotenv pytest` → `python src/stats_hypotheses.py` → `python src/run_daily_ops_check.py` → `pytest -v`.
4. Open `powerbi/Marketplace_Cockpit.pbip` in Power BI Desktop, verify parameter `pProjectRoot`, and run a full model refresh.
5. Test Dynamic RLS via **Modeling → View as** (`[x] RLS_Zone_Manager` + `[x] Other user`: `gurgaon_lead@uber-ncr.demo`, `noida_lead@uber-ncr.demo`, `delhi_lead@uber-ncr.demo`) and tie out to `sql/02_kpi_reconciliation.sql`.

---

## 7. Honest Limitations & Engineering Verification
- **Limitations:** `Estimated Lost GMV` (`~₹29M`) is modeled from vehicle-tier completed average fares (cancelled trips lack fares in raw telemetry); `dim_zone_manager.csv` and `api_ncr_sla_policy.json` are derived governance lookups explicitly separated from raw data; `Dim_Customer_Cohort` (`0.81%` repeat rate) reflects synthetic Customer IDs in the source dataset.
- **Engineering Verification:** Reconciled end-to-end against PostgreSQL `t2_marketplace`, statistical test outputs (`src/stats_hypotheses.py`), DAX Studio `VertiPaq Analyzer` / `Server Timings` traces, Report Builder PDF exports, and automated CI checks ([docs/QUALITY_REPORT.md](docs/QUALITY_REPORT.md), [docs/PERFORMANCE_AUDIT.md](docs/PERFORMANCE_AUDIT.md)).
