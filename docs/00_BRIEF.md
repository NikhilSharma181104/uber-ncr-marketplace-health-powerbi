# Project Brief — Uber NCR Marketplace Health Cockpit

## 1. The Vague Stakeholder Ask
> *"Ride cancellations and unfulfilled requests across Delhi-NCR are bleeding revenue and hurting reliability. City teams keep arguing over whether the culprit is rider pickup wait times, vehicle mix, or a driver shortage. Give each regional lead a Power BI cockpit that flags breaches and tells them which operational lever to pull."*

## 2. Clarifying Questions Asked Before Touching Data
1. **What counts as a "Marketplace Failure"?** → Track **Total Failure Rate** (`All 4 non-completed statuses / Total Attempts = 38.0%`) alongside granular drivers: **Supply Failures** (`No Driver Found + Cancelled by Driver`), **Demand Abandonment** (`Cancelled by Customer`), and **Operational Drops** (`Incomplete`).
2. **Who owns the decisions?** → 3 NCR Regional Ops Leads (`Gurgaon & South`, `Noida & East`, `North & Central Delhi`) governed by Dynamic RLS, plus the VP of Marketplace Operations.
3. **Which operational levers exist?** → (a) **Supply Incentives / Fleet Positioning**, (b) **ETA Promise & Dispatch Thresholds (`Avg VTAT`)**, (c) **Vehicle-Mix Rebalancing**, and (d) **Zone/Peak-Hour Surge Controls**.

## 3. Question Tree
**Primary Decision:** *Of the 57,000 failed bookings across 2024 NCR operations, which bottleneck drives the largest share of recoverable GMV—and which lever should each zone pull first?*
├── **Branch 1 (Wait-Time Threshold — H1):** Does customer cancellation spike sharply once `Avg VTAT` crosses a specific wait threshold?
│   └── *Metric:* Customer Cancel % (Assigned) by `VTAT_Band` + Chi-Square / Two-Proportion Z-test `p-value` + What-If `P_Target_VTAT_Min` Breach %.
├── **Branch 2 (Spatial & Temporal Mix Shift — H2):** Are failures uniform, or concentrated in specific NCR Zones × Peak Hours (Simpson's Paradox check)?
│   └── *Metric:* Zone × Day_Period Failure Rate % + Kitagawa Mix-vs-Rate decomposition.
└── **Branch 3 (Supply Shortage & Repeat-Rider Impact — H3):** Are driver-side failures (`No Driver Found + Driver Cancels`) the dominant bottleneck, and do failed first rides hurt repeat-rider retention?
    └── *Metric:* Supply Failure Share %, Hourly Demand vs. Supply Failure curve, Repeat-Rider (`2+ bookings`) return rate after failure vs. completion.

## 4. Success Metrics & Guardrails
- **Primary KPIs:** `Completion Rate %`, `Total Failure Rate %`, `Supply Failure Rate %`, `Estimated Lost GMV (INR)`.
- **Guardrails:** `Avg VTAT (min) <= 8.2m`, `Avg CTAT (min)` stable, `Avg Driver Rating >= 4.2★`.

## 5. Scope & Honest Data Boundaries
- **In Scope:** `150,000` 2024 NCR booking records, PostgreSQL Dimensional Mart + Materialized View, `pytest` contract, `.pbip` TMDL Star Schema, 2 Calculation Groups, Dynamic RLS, Python SPC ±3σ visual, Paginated `.rdl` Ops Pack, DAX Studio v1→v2 audit, GitHub Actions CI.
- **Out of Scope / Modeled Assumptions:** Raw logs omit driver GPS trajectories and fare quotes on cancelled trips; therefore `Estimated Lost GMV` is explicitly modeled using each vehicle tier's average completed fare, and `dim_zone_manager.csv` / `api_ncr_sla_policy.json` are derived governance lookups.
