# Mistakes & Spaced Revision Log

| Date | What Went Wrong / Concept Gap | Root Cause | Fix / Rule Learned | Retest Date | Concept Tag |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-18 | Typed `.\.venv\Scripts\Activate.ps1` before creating `.venv`, and pointed Power BI Desktop to `.venv\Scripts` | Power BI Desktop validates a full Python root (`python.exe` + `Lib/` + `DLLs/`) | Create `.venv` first for `pytest`/scripts, and point Power BI Desktop to auto-detected system Python with `pandas`/`matplotlib` installed | 2026-12-21 | Environment / Python |
| 2026-12-18 | Initial `psqlODBC` DSN picked `PostgreSQL ANSI` and tested `t2_marketplace` before creating the DB | ANSI driver selected instead of `PostgreSQL Unicode(x64)`; DB wasn't created yet | Use `PostgreSQL Unicode(x64)` for UTF-8 safety and run `CREATE DATABASE` before testing DSN | 2026-12-21 | ODBC / Postgres |
| 2026-12-18 | Ran `python tests\test_data_quality.py` via IDE Run button instead of `pytest -v` | `test_data_quality.py` defines `test_*()` functions with no `if __name__ == "__main__"` runner | Execute test suites with `pytest -v` (or `.\.venv\Scripts\pytest -v`) | 2026-12-21 | Testing / pytest |
