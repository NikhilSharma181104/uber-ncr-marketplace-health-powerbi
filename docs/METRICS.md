# Business Metric Definitions (KPI Dictionary)

> Every KPI ties out to PostgreSQL (`analytics.fact_bookings`) via `sql/02_kpi_reconciliation.sql` and is implemented as an explicit measure in `_Measures`.

---

### Metric: `Total Bookings`
- **Plain-English Meaning:** Total ride booking attempts across all NCR zones and statuses.
- **Formula:** `COUNTROWS(Fact_Bookings)`
- **Numerator:** All rows in `Fact_Bookings` (`150,000`)
- **Denominator:** N/A (base count)
- **Grain / Filters:** 1 row = 1 booking attempt (uses `COUNTROWS` rather than `DISTINCTCOUNT(Booking_ID)` due to `1,233` raw ID collisions).
- **Where Computed:** `_Measures[Total Bookings]` & `sql/02_kpi_reconciliation.sql` Query #1.
- **Caveats:** Includes unfulfilled (`No Driver Found`) and cancelled attempts.

---

### Metric: `Completed Bookings`
- **Plain-English Meaning:** Bookings that resulted in a completed passenger trip.
- **Formula:** `CALCULATE([Total Bookings], KEEPFILTERS(Fact_Bookings[Booking_Status] = "Completed"))`
- **Numerator:** `COUNTROWS` where `Booking_Status = "Completed"` (`93,000`)
- **Denominator:** N/A
- **Grain / Filters:** Respects active page/visual slicers via `KEEPFILTERS`.
- **Where Computed:** `_Measures[Completed Bookings]` & `sql/02_kpi_reconciliation.sql` Query #1.
- **Caveats:** Excludes `9,000` `Incomplete` trips even when partial fares exist.

---

### Metric: `Failed Bookings`
- **Plain-English Meaning:** All non-completed booking attempts (cancelled pre-trip, no driver found, or aborted mid-trip).
- **Formula:** `CALCULATE([Total Bookings], KEEPFILTERS(Fact_Bookings[Booking_Status] <> "Completed"))`
- **Numerator:** `COUNTROWS` where `Booking_Status <> "Completed"` (`57,000`)
- **Denominator:** N/A
- **Grain / Filters:** Sum of `Driver Cancels (27,000)` + `No Driver Found (10,500)` + `Customer Cancels (10,500)` + `Incomplete (9,000)`.
- **Where Computed:** `_Measures[Failed Bookings]` & `sql/02_kpi_reconciliation.sql` Query #1.
- **Caveats:** Operational drops (`Incomplete`) differ in lever from pre-trip supply/wait drops.

---

### Metric: `Failure Rate %`
- **Plain-English Meaning:** Share of total booking attempts that did not complete normally.
- **Formula:** `DIVIDE([Failed Bookings], [Total Bookings], 0)`
- **Numerator:** `Failed Bookings` (`57,000`)
- **Denominator:** `Total Bookings` (`150,000`) → `38.00%`
- **Grain / Filters:** Guardrail threshold: `<= 37.0%` Healthy, `> 37.0%` Watchlist, `> 39.0%` Breached.
- **Where Computed:** `_Measures[Failure Rate %]` & `sql/02_kpi_reconciliation.sql` Query #1.
- **Caveats:** Macro averages can mask zone/hour variance (checked via regional/zone matrices).

---

### Metric: `Supply Failure Rate %`
- **Plain-English Meaning:** Share of total demand lost specifically to driver unavailability or driver cancellation.
- **Formula:** `DIVIDE([No Driver Found] + [Driver Cancels], [Total Bookings], 0)`
- **Numerator:** `No Driver Found (10,500) + Driver Cancels (27,000)` = `37,500`
- **Denominator:** `Total Bookings` (`150,000`) → `25.00%` (`24.93%` during Evening Peak `17:00–21:00`)
- **Grain / Filters:** Booking attempt grain; responds cleanly to `Dim_Time_Slot` & `Dim_Zone` slicers.
- **Where Computed:** `_Measures[Supply Failure Rate %]` & `_Measures[Evening Peak Supply Failure Rate %]`.
- **Caveats:** Cannot separate driver-app timeout from explicit driver decline beyond `Driver Cancellation Reason`.

---

### Metric: `Supply Share of Failures %`
- **Plain-English Meaning:** Proportion of all marketplace failures caused by supply-side friction.
- **Formula:** `DIVIDE([No Driver Found] + [Driver Cancels], [Failed Bookings], 0)`
- **Numerator:** `37,500`
- **Denominator:** `57,000` → `65.79%`
- **Grain / Filters:** Drives the lever-routing logic in `[Argues Back Verdict]` (`>= 55%` → Pull Supply Lever).
- **Where Computed:** `_Measures[Supply Share of Failures %]` & `sql/02_kpi_reconciliation.sql` Query #1.
- **Caveats:** High supply share indicates rider promos alone will underperform compared to driver incentives.

---

### Metric: `Customer Cancel % (Assigned)`
- **Plain-English Meaning:** Share of driver-assigned rides where the customer cancelled before trip start.
- **Formula:** `DIVIDE([Customer Cancels], [Assigned Bookings], 0)`
- **Numerator:** `COUNTROWS` where `Booking_Status = "Cancelled by Customer"` (`10,500`)
- **Denominator:** `COUNTROWS` where `Avg_VTAT IS NOT NULL` (`139,500`) → `7.53%` *(excludes `10,500 No Driver Found`!)*
- **Grain / Filters:** Booking attempt grain; respects active Region/Month/Vehicle slicers via `KEEPFILTERS`.
- **Where Computed:** `_Measures[Customer Cancel % (Assigned)]` & `sql/02_kpi_reconciliation.sql` Query #4.
- **Caveats:** Using `150,000` in the denominator understates wait-induced abandonment (`7.00%` funnel share vs. `7.53%` assigned rate). Also tracked alongside `Customer Cancel % (Excl NDF & Inc)` (`8.05%` across `130,500` finalized pre-start outcomes).

---

### Metric: `Avg VTAT (min)`
- **Plain-English Meaning:** Mean pickup wait time (Vehicle Time to Arrival) in minutes once a driver is assigned.
- **Formula:** `AVERAGE(Fact_Bookings[Avg_VTAT])`
- **Numerator:** Sum of non-null `Avg_VTAT` values
- **Denominator:** Assigned rides (`139,500`) → `8.46` min overall (`8.51` min on `Completed` vs. `12.51` min on `Cancelled by Customer`)
- **Grain / Filters:** `NULL` preserved on `10,500 No Driver Found` rows (never coerced to `0`).
- **Where Computed:** `_Measures[Avg VTAT (min)]` & `sql/02_kpi_reconciliation.sql` Query #1.
- **Caveats:** Guardrail threshold is `<= 8.2` min (`> 9.0` triggers `BREACHED`).

---

### Metric: `Completed GMV (INR)` & `Settled GMV (Settlement Date)`
- **Plain-English Meaning:** Realized gross booking fare in Indian Rupees on completed rides (`Completed GMV`) vs. cash-settlement timing (`T+1` for Credit/Debit Cards, `T+0` for Cash/UPI/Wallet).
- **Formula:** `CALCULATE(SUM(Fact_Bookings[Booking_Value_INR]), KEEPFILTERS(Fact_Bookings[Booking_Status] = "Completed"))` and `CALCULATE([Completed GMV (INR)], USERELATIONSHIP(Dim_Date[Date], Fact_Bookings[Settlement_Date]))`
- **Numerator:** Sum of `Booking_Value_INR` on `Completed` rows → `₹47,260,574.00`
- **Denominator:** N/A
- **Grain / Filters:** `Completed` rides only (excludes `₹4,585,609.00` partial `Incomplete` fares).
- **Where Computed:** `_Measures[Completed GMV (INR)]`, `_Measures[Settled GMV (Settlement Date)]`, & `sql/02_kpi_reconciliation.sql` Query #1.
- **Caveats:** Role-playing `Settlement_Date` relationship stays inactive by default and activates via `USERELATIONSHIP`.

---

### Metric: `Estimated Lost GMV (INR)` *(Modeled)*
- **Plain-English Meaning:** Revenue at risk from failed bookings, estimated per vehicle tier using completed-ride average fares.
- **Formula:** `SUMX(VALUES(Dim_Vehicle[Vehicle_Type]), VAR _AvgFare = CALCULATE([Avg Completed Fare (INR)], ALL(Fact_Bookings[Booking_Status])) RETURN [Failed Bookings] * _AvgFare)`
- **Numerator:** `Failed Bookings` × tier `Avg Completed Fare (INR)` (`~₹29M`)
- **Denominator:** N/A
- **Grain / Filters:** Iterates across `Dim_Vehicle[Vehicle_Type]` while clearing `Booking_Status` inside `_AvgFare` so failed rows still look up their tier's completed fare benchmark.
- **Where Computed:** `_Measures[Estimated Lost GMV (INR)]`
- **Caveats:** Explicitly modeled proxy (cancelled trips lack fare quotes in raw telemetry).

---

### Metric: `Repeat Customer Rate %`
- **Plain-English Meaning:** Share of distinct riders in 2024 with `2+` booking attempts.
- **Formula:** `DIVIDE(CALCULATE(COUNTROWS(Dim_Customer_Cohort), KEEPFILTERS(Dim_Customer_Cohort[Total_Attempts_2024] >= 2)), [Distinct Customers], 0)`
- **Numerator:** Customers with `Total_Attempts_2024 >= 2` (`1,206`)
- **Denominator:** Distinct customers (`148,788`) → `0.81%` (`0.8%` rounded)
- **Grain / Filters:** Customer grain via `Dim_Customer_Cohort` built with `Table.Buffer(Sorted)` + `Table.Group`.
- **Where Computed:** `_Measures[Repeat Customer Rate %]` & `sql/02_kpi_reconciliation.sql` Query #5.
- **Caveats:** Uniform `0.81%` across completed (`0.811%`) and failed (`0.810%`) initial outcomes reflects synthetic `Customer ID` sampling rather than longitudinal churn.
