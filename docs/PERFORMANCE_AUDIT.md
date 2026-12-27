# Performance Audit: v1 Baseline vs. v2 Optimized

> Audit captured via **Power BI Desktop Performance Analyzer** (`powerbi/reports/PowerBIPerformanceData_V1.json`, `PowerBIPerformanceData_V2.json`) and **DAX Studio 3.6.2** (`VertiPaq Analyzer` + `Server Timings` with `Clear on Run` enabled / `0.0% SE Cache`).

---

## 1. VertiPaq Memory Audit (DAX Studio -> View Metrics)

| Metric | v1 Baseline | v2 Optimized | Improvement |
| :--- | :---: | :---: | :---: |
| Total Model Size in Memory (MiB) | `28.93 MiB` | `19.74 MiB` | **`-9.19 MiB (-31.8%)`** |
| `Fact_Bookings` Table Size | `23.02 MiB` (`2,41,34,426 B`, `79.57%` DB) | `13.81 MiB` (`1,44,82,758 B`, `69.98%` DB) | **`-9.21 MiB (-40.0%)`** |
| `Fact_Bookings[Booking_Timestamp]` | `6.75 MiB` (`1,49,532` cardinality) | `0.67 MiB` (`8,717` cardinality) | **`-90.1%`** (hourly bucket) |
| `Fact_Bookings[Booking_Time]` | `3.25 MiB` (`62,910` cardinality) | `< 0.17 MiB` (`96` 15-min slots) | **`> -95%`** (dropped out of Top 9) |
| Top 3 Columns by Size | `Booking_Timestamp` (`6.75 MiB`), `Fact_Bookings[Customer_ID]` (`5.40 MiB`), `Fact_Bookings[Booking_ID]` (`5.40 MiB`) | `Fact_Bookings[Customer_ID]` (`5.40 MiB`), `Fact_Bookings[Booking_ID]` (`5.40 MiB`), `Dim_Customer_Cohort[Customer_ID]` (`5.39 MiB`) | `Booking_Timestamp` dropped from #1 (`23.35%` DB) to #4 (`3.39%` DB) |
| Hidden `LocalDateTable_*` Count | `0` | `0` | Enforced by `tests/test_tmdl_lint.py` |
| `Dim_Customer_Cohort` RI Violations | `0` | `0` | Verified clean `1:*` join after `String` key alignment |

> **Engineering Note on Surrogate Key Benchmark:** We also tested stripping `"CID"`/`"CNR"` prefixes into `Int64` keys on `Customer_ID` (`Dim_Customer_Cohort[Customer_ID]`). Because 7-digit IDs (`1,000,000–9,999,999`) are sparse (`~60x` range-to-cardinality), VertiPaq still applied `HASH` encoding (`6.38 MB` `Int64` HASH vs. `5.66 MB` `String` HASH), so `String` actually compressed better while keeping `CNR...` / `CID...` native in `Zone Drillthrough`.

---

## 2. Visual & Query Latency (Performance Analyzer + DAX Studio Cold Cache)

### A. DAX Studio `Server Timings` (`Clear on Run` ON, `SE Cache = 0 / 0.0%`)

| Visual DAX Query | v1 Cold (`Total / FE / SE`) | v2 Cold (`Total / FE / SE`) | SE Queries | `CallbackDataID` | Notes |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `Exec` - Regional & Hub Health Matrix | `43 ms` (`38 ms FE / 88.4%`, `5 ms SE / 11.6%`) | `33 ms` (`27 ms FE / 81.8%`, `6 ms SE / 18.2%`) | `6` | `0` | FE is inline SVG pill + sparkline concatenation; all SE scans `0–3 ms` |
| `Forensics` - Decomposition Tree | `27 ms` (`24 ms FE / 88.9%`, `3 ms SE / 11.1%`) | `24 ms` (`21 ms FE / 87.5%`, `3 ms SE / 12.5%`) | `1` | `0` | Single Storage Engine scan (`39,984` rows) |

### B. Power BI Performance Analyzer Page-Switch Trace (`PowerBIPerformanceData_V2.json`)

| Page & Visual | v1 Clean (`Total / DAX`) | v2 Clean (`Total / DAX`) | Optimization Applied |
| :--- | :---: | :---: | :--- |
| `Exec` - Regional & Hub Health Matrix (`f0fb2dfe`) | `473 ms / 49 ms` | `416 ms / 38 ms` | `VAR` reuse, pure SE scans, no `MEDIAN` |
| `Exec` - Monthly Volume & Failure Trend (`64896bae`) | `491 ms / 28 ms` | `378 ms / 13 ms` | Compacted `cache.abf`, lean Star Schema |
| `Exec` - Completed vs Settled GMV (`31e5ba67`) | `400 ms / 11 ms` | `376 ms / 15 ms` | Pre-computed flags + `USERELATIONSHIP` |
| `Exec` - KPI `Card (new)` Tiles (6 cards) | `343–462 ms / 18–33 ms` | `327–376 ms / 13–20 ms` | Kept individual cards to preserve per-KPI SVG sparklines |
| `Forensics` - Decomposition Tree (`ba73111c`) | `449 ms / 27 ms` (session) | `1,009 ms / 183 ms` (cold page open) | Column cardinality trim (`-31.8%` RAM) |
| `Forensics` - Customer Cohort Matrix (`9ab5636c`) | `402 ms / 9 ms` | `279 ms / 7 ms` | Clean `1:*` `Customer_ID` alignment (`0` RI violations) |
| `Lab` - Region x Day Period Heatmap (`56f55eed`) | `493 ms` (cached) | `587 ms / 11 ms` (live) | Zero `MEDIAN(...)` inside matrix cells |
| `Lab` - Wait-Time Threshold Curve H1 (`313e03dd`) | `408 ms` (cached) | `534 ms / 9 ms` (live) | Pure SE aggregations |
| `Lab` - 24-Hour Demand vs Failure (`eb223d3c`) | `402 ms` (cached) | `469 ms / 24 ms` (live) | Bucketed `Hour_Of_Day` / 15-min `Booking_Time` |
| `Lab` - Vehicle SLA Policy Table (`42f13991`) | `494 ms` (cached) | `550 ms / 16 ms` (live) | `0` unused raw cancellation columns in `Fact_Bookings` |
| `Lab` - `Vehicle_Type` Slicer (`40aff9ca`) | `461 ms` (cached) | `338 ms / 4 ms` (live) | SVG icon assets hosted locally |

---

## 3. Audit Decisions Summary

1. **Completed & Measured:** Reduced `Fact_Bookings[Booking_Timestamp]` (`1,49,532 -> 8,717`) and `Fact_Bookings[Booking_Time]` (`62,910 -> 96` 15-min buckets) while preserving exact Incremental Refresh day boundaries (`RangeStart` / `RangeEnd`) and `Zone Drillthrough` display.
2. **Kept Intentionally (`Exec` `Card (new)` Tiles):** Did **not** merge the 4 secondary `Card (new)` visuals into one container because the Day 3.1 Monochrome Editorial layout uses distinct per-card SVG sparklines and borders, and every card already executes in `13–20 ms` DAX (`327–376 ms` total).
3. **Verified Clean (`0` Actions Needed):** `0` `LocalDateTable_*` tables (`Auto date/time = OFF`), `0` `FILTER(Fact_Bookings, ...)` anti-patterns, `0` `[Median VTAT]` calls inside matrices, and `0` `CallbackDataID` scans.
