# Uber Delhi-NCR Marketplace Health Cockpit (Power BI PBIP + PostgreSQL)

Decision-grade **5-page + Drillthrough + Custom Tooltip** analytics cockpit analyzing **150,000 ride-booking attempts** across **176 Delhi-NCR pickup zones (2024)** using **PostgreSQL**, **Power Query (M)**, **DAX Calculation Groups & inline SVG visuals**, **Python (`matplotlib`) SPC**, and an **Uber Monochrome Editorial (`MC2`)** design system.

---

## Executive Snapshot (`150,000` Bookings · `0.00` SQL-vs-DAX Tie-Out)

| Metric | 2024 Baseline | Status / Insight |
| :--- | :---: | :--- |
| **Total Bookings** | `150,000` (`150K`) | `93,000` Completed (`62.0%`) · `57,000` Failed (`38.0%`) |
| **Completed GMV (INR)** | `₹47,260,574` (`₹47M`) | Settled T+0 (Cash/UPI/Wallet) vs. T+1 (Cards) via `USERELATIONSHIP` |
| **Estimated Lost GMV (INR)** | `~₹29M` | Modeled per vehicle tier from failed booking attempts |
| **Supply Share of Failures** | `65.79%` | `27,000` Driver Cancels + `10,500` No Driver Found |
| **Pickup Wait (`Avg VTAT`)** | `8.46 min` | Guardrail `<= 8.2m`; `> 10m` VTAT drives `+14.30 pp` customer cancel lift (`p < 0.001`) |

---

## Cockpit Architecture (`1280×720` Locked Navigation Rail)

1. **`Exec` (Executive Health):** `WATCH` / `BREACHED` Verdict strip, 5 KPI cards with live MoM % pill & monthly area sparklines, Monthly Volume & Failure Trend, Regional & Hub Health Matrix, and T+1 Settlement Comparison.
2. **`Forensics` (Root-Cause & Drivers):** AI Decomposition Tree (`Failed Bookings`), Key Influencers (`[Failure Rate %]`), and Dynamic Parameter Breakdown (`Vehicle_Type`, `NCR_Region`, `Pickup_Location`, `Day_Period`, `Payment_Category`).
3. **`Lab` (Supply vs. Promise Lab):** 7-Vehicle Fleet Strip, Wait-Time Threshold Curve (`0.1% → 20.9%` cancel cliff), Interactive What-If SLA Simulator (`P_Target_VTAT_Min`), Vehicle SLA Policy Table with SVG icons, Region × Day Period Heatmap, and 24-Hour Demand curve.
4. **`Geo` (Hotspots & Funnel):** Light grayscale Delhi-NCR Bing Map colored by SLA status (`Healthy · Watch · Breached`), 4-Stage Conversion Funnel (`150K → 139.5K → 102K → 93K`), and 176-Hub Quadrant Scatter Plot (`8.2m` & `37.0%` guardrails).
5. **`SPC` (Daily Anomaly Monitor):** Embedded Python `matplotlib` Binomial p-Chart (`±3σ`) + Daily Avg VTAT monitor ([spc_control_chart.py](powerbi/scripts/spc_control_chart.py)).
6. **`Zone Drillthrough` & `TT_Zone_QuickView`:** Ride-level audit table and compact hover card across `Exec` & `Geo`.

---

## Repository Structure

```text
├── docs/                  # Brief, Data Dictionary, Decisions, Hypotheses, Metrics, Quality, Memo, Runbook
├── logs/                  # AI Verification Ledger & Mistakes Log
├── powerbi/
│   ├── Marketplace_Cockpit.pbip
│   ├── Marketplace_Cockpit.SemanticModel/   # 7-table Star Schema + 42 measures + 2 Calc Groups (TMDL)
│   ├── Marketplace_Cockpit.Report/          # 5 pages + Drillthrough + Tooltip + Bookmarks (PBIR)
│   ├── assets/icons/                        # Custom monochrome SVGs & heatmap/map legends
│   ├── scripts/spc_control_chart.py         # ±3σ SPC Binomial p-Chart & VTAT Monitor
│   └── theme_uber_mc2.json
├── sql/                   # PostgreSQL DDL, MV, and KPI reconciliation scripts
├── src/                   # Data contract prep & hypothesis testing (H1–H3)
└── tests/                 # pytest data quality validation
```

---

## Current Build Status
- **Days 1 – 3.1:** Complete (PostgreSQL mart, 7-table TMDL semantic model, 42 DAX measures, 2 Calculation Groups, `H1–H3` statistical proof, full `MC2` UI redesign, `Geo` & `SPC`).
- **Remaining (Days 4 – 5):** Dynamic RLS (`USERPRINCIPALNAME()`), Report Builder `.rdl` paginated brief, TMDL governance CI linter, DAX Studio SE/FE profiling, mobile portrait layout, final screenshots, and executive presentation polish.
