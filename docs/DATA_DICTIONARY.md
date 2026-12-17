# Data Dictionary — `ncr_ride_bookings.csv`

| # | Column | Meaning | Raw Type | Measurement Scale | Allowed Values / Range | Nulls % & Handling | PII |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| 1 | `Date` | Booking request date | Text → Date | Interval | `2024-01-01` to `2024-12-30` | `0.0%` (`0` nulls) | No |
| 2 | `Time` | Booking request time (`HH:MM:SS`) | Text → Time | Interval | `00:00:00` to `23:59:59` | `0.0%` (`0` nulls) | No |
| 3 | `Booking ID` | Booking attempt identifier (`"""CNR..."""`) | Text | Nominal | Strip literal `"` quotes & trim | `0.0%` (check uniqueness in `02_kpi_reconciliation.sql`) | No |
| 4 | `Booking Status` | Final outcome of booking attempt | Text | Nominal | `Completed`, `Cancelled by Driver`, `Cancelled by Customer`, `No Driver Found`, `Incomplete` | `0.0%` (`0` nulls) | No |
| 5 | `Customer ID` | Pseudonymous rider ID (`"""CID..."""`) | Text | Nominal | Strip literal `"` quotes & trim | `0.0%` (`0` nulls) | Pseudo |
| 6 | `Vehicle Type` | Requested vehicle category | Text | Nominal | `Auto`, `Bike`, `eBike`, `Go Mini`, `Go Sedan`, `Premier Sedan`, `Uber XL` | `0.0%` (`0` nulls) | No |
| 7 | `Pickup Location` | NCR origin hub / neighborhood (`176` unique) | Text | Nominal | Mapped 100% to `dim_zone_manager` | `0.0%` (`0` nulls) | No |
| 8 | `Drop Location` | NCR destination hub / neighborhood | Text | Nominal | NCR zones | `0.0%` (`0` nulls) | No |
| 9 | `Avg VTAT` | Vehicle Time to Arrival (pickup wait in min) | Text → Decimal | Ratio | `> 0` min | `7.0%` (`10,500` `"null"` on `No Driver Found`) — keep `NULL`, never coerce to `0` | No |
| 10 | `Avg CTAT` | Customer Trip Arrival Time (ride duration in min) | Text → Decimal | Ratio | `> 0` min | `32.0%` (`48,000` `"null"` on non-started rides) — keep `NULL` | No |
| 11 | `Cancelled Rides by Customer` | Binary customer cancellation flag | Text → Int | Nominal (Binary) | `1` or `NULL` | `93.0%` (`139,500` `"null"`) — coerce to `0`/`1` | No |
| 12 | `Reason for cancelling by Customer` | Customer cancellation reason text | Text | Nominal | e.g., `Driver is not moving towards pickup location`, `Driver asked to cancel` | `93.0%` (`139,500` `"null"`) — map to `"N/A"` | No |
| 13 | `Cancelled Rides by Driver` | Binary driver cancellation flag | Text → Int | Nominal (Binary) | `1` or `NULL` | `82.0%` (`123,000` `"null"`) — coerce to `0`/`1` | No |
| 14 | `Driver Cancellation Reason` | Driver cancellation reason text | Text | Nominal | e.g., `Personal & Car related issues`, `Customer related issue`, `More than permitted people in there` | `82.0%` (`123,000` `"null"`) — map to `"N/A"` | No |
| 15 | `Incomplete Rides` | Binary incomplete trip flag | Text → Int | Nominal (Binary) | `1` or `NULL` | `94.0%` (`141,000` `"null"`) — coerce to `0`/`1` | No |
| 16 | `Incomplete Rides Reason` | Incomplete trip reason text | Text | Nominal | e.g., `Vehicle Breakdown`, `Other Issue` | `94.0%` (`141,000` `"null"`) — map to `"N/A"` | No |
| 17 | `Booking Value` | Trip fare in INR (`₹`) | Text → Currency | Ratio | `> 0` INR | `32.0%` (`48,000` `"null"` on non-started rides) — keep `NULL` | No |
| 18 | `Ride Distance` | Trip distance in km | Text → Decimal | Ratio | `> 0` km | `32.0%` (`48,000` `"null"` on non-started rides) — keep `NULL` | No |
| 19 | `Driver Ratings` | Rider-submitted driver rating (`1.0–5.0`) | Text → Decimal | Ordinal / Interval | `1.0` to `5.0` | `38.0%` (`57,000` `"null"` on all non-completed rides) — keep `NULL` | No |
| 20 | `Customer Rating` | Driver-submitted customer rating (`1.0–5.0`) | Text → Decimal | Ordinal / Interval | `1.0` to `5.0` | `38.0%` (`57,000` `"null"` on all non-completed rides) — keep `NULL` | No |
| 21 | `Payment Method` | Payment instrument used | Text | Nominal | `UPI`, `Cash`, `Uber Wallet`, `Credit Card`, `Debit Card` | `32.0%` (`48,000` `"null"`) — map to `"No Charge"` | No |
