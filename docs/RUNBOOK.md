# Operational Runbook - Uber NCR Marketplace Health Cockpit

## 1. Purpose & Ownership
Maintains the `powerbi/Marketplace_Cockpit.pbip` Power BI semantic model, PostgreSQL warehouse (`t2_marketplace`), automated Python `±3σ` SPC alerting (`src/run_daily_ops_check.py`), and weekly Paginated Ops Pack (`powerbi/paginated/NCR_Breach_Ops_Pack.rdl`) for the VP of Marketplace Ops and 3 NCR Regional Leads.

---

## 2. Inputs, Outputs & Refresh Cadence
| Component | Source / Input | Output / Target | Schedule / Trigger |
| :--- | :--- | :--- | :--- |
| PostgreSQL Mart | `data/raw/ncr_ride_bookings.csv` + `data/processed/*` | `analytics.fact_bookings`, `analytics.mv_daily_zone_kpis` | Nightly `05:30 IST` batch (`REFRESH MATERIALIZED VIEW`) |
| Automated Ops Digest | `analytics.mv_daily_zone_kpis` | `logs/DAILY_OPS_DIGEST.md` (`±3σ` breaches) | Daily `05:45 IST` via Task Scheduler / cron |
| Power BI Semantic Model | `.pbip` (`RangeStart` / `RangeEnd`) | `12M` archive + `7d` incremental partitions | Daily `06:00 IST` (Gateway in Power BI Service) |
| Weekly Ops Exception PDF | `t2_marketplace.analytics` via ODBC DSN `T2_Postgres_ODBC` | `powerbi/paginated/exports/*.pdf` | Mondays `08:30 IST` |
| CI/CD Quality Gate | `tests/test_data_quality.py` + `tests/test_tmdl_lint.py` | GitHub Actions `T2 Governance & TMDL Lint CI` | Every `push` / `pull_request` to `main` |

---

## 3. Secrets & Credentials Required (Names Only - Never Values!)
- `.env` (git-ignored local config): `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`.
- Power BI Service Gateway: PostgreSQL service account credentials + Entra ID UPNs for Dynamic RLS (`USERPRINCIPALNAME()`).
- Windows System ODBC DSN (`64-bit`): `T2_Postgres_ODBC` (PostgreSQL Unicode x64 driver pointing to `t2_marketplace`).

---

## 4. Known Failure Modes & Recovery Steps
| Failure Mode | Symptom | Root Cause | Recovery Procedure |
| :--- | :--- | :--- | :--- |
| Literal `"null"` Type Error | Power Query refresh fails with `DataFormat.Error` | Upstream step skipped `ReplacedLiteralNulls` | Verify `stg_NCR_Raw` replaces literal `"null"` strings with `null` **before** `Table.TransformColumnTypes`. |
| Type Mismatch on `.pbip` Open | Desktop errors restoring `cache.abf` after `.tmdl` schema edit | Stale git-ignored `.pbi/cache.abf` holds prior column types | Delete `powerbi/Marketplace_Cockpit.SemanticModel/.pbi/cache.abf`, reopen `.pbip`, trigger **Refresh now**, then save, close, and reopen to compact dictionaries. |
| UTF-8 BOM in `.tmdl` | Power BI fails loading Calculation Groups / Model | PowerShell `Set-Content -Encoding UTF8` injected `0xEFBBBF` BOM | Rewrite `.tmdl` with BOM-free UTF-8 (`encoding="utf-8"`); verified automatically by `tests/test_tmdl_lint.py`. |
| `View as` Auto-Unchecks `Other user` | Desktop RLS test opens blank or clears `Other user` | Checking `Other user` before selecting a role resets Desktop UI state | Select **`RLS_Zone_Manager` FIRST** → select **`Other user` SECOND** → enter email → press **`Tab`** → confirm **OK**. |
| Python Visual Fails | `ModuleNotFoundError: matplotlib` | Power BI Desktop Python path lacks global `matplotlib` | Set **Options → Python scripting** to auto-detected **system Python** directory (`pip install pandas matplotlib` globally). |
| Report Builder ODBC Param Error | Parameter `?` fails against `psqlODBC` | Positional `?` ODBC binding quirk with Power BI Report Builder | Query full region summary in `ds_TopBreachZones` and apply Dataset `<Filters>` (`Trim(CStr(Fields!ncr_region.Value)) = Trim(CStr(Parameters!RegionName.Value))`). |
| CI TMDL Linter Fails | Red X on GitHub Actions | `Auto date/time` enabled, missing `formatString`, BOM, or `FILTER(Fact, ...)` | Fix in Power BI Desktop, save `.pbip`, run `.\.venv\Scripts\python.exe -m pytest -v` locally, and push fix. |

---

## 5. Backfill & Verification Procedure
1. To backfill historical partitions: adjust `RangeStart` / `RangeEnd` (or execute `sql/01b_build_fact_and_mv.sql` + `REFRESH MATERIALIZED VIEW analytics.mv_daily_zone_kpis`).
2. Run `sql/02_kpi_reconciliation.sql` against PostgreSQL and verify `150,000` rows, `₹47,260,574.00` GMV, and `0` orphan zones.
3. Run `.\.venv\Scripts\python.exe -m pytest -v` (`7 passed`) and re-run `.\.venv\Scripts\python.exe src\run_daily_ops_check.py`.
