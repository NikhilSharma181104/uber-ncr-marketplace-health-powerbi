# src/run_daily_ops_check.py
"""
Automated Daily Ops Monitoring Script:
1. Refreshes analytics.mv_daily_zone_kpis in PostgreSQL (idempotent).
2. Scans daily regional KPIs against 3-sigma SPC bounds.
3. Writes an automated Ops Alert Digest to logs/DAILY_OPS_DIGEST.md.
"""
import os
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
OUT_MD = ROOT / "logs" / "DAILY_OPS_DIGEST.md"


def main() -> None:
    conn = psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "t2_marketplace"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD"),
    )
    with conn:
        with conn.cursor() as cur:
            cur.execute("REFRESH MATERIALIZED VIEW analytics.mv_daily_zone_kpis;")

    df = pd.read_sql(
        """
        SELECT booking_date, ncr_region,
               SUM(total_bookings) AS total_bookings,
               SUM(failed_bookings) AS failed_bookings,
               SUM(supply_failures) AS supply_failures,
               ROUND(AVG(avg_vtat_min), 2) AS avg_vtat_min
        FROM analytics.mv_daily_zone_kpis
        GROUP BY 1, 2
        ORDER BY 1, 2;
        """,
        conn,
    )
    conn.close()

    df["fail_rate"] = df["failed_bookings"] / df["total_bookings"]
    p_bar = df["failed_bookings"].sum() / df["total_bookings"].sum()
    df["ucl"] = p_bar + 3.0 * np.sqrt(p_bar * (1 - p_bar) / df["total_bookings"].clip(lower=1))
    breaches = df[df["fail_rate"] > df["ucl"]].sort_values("fail_rate", ascending=False)

    reg_summary = (
        df.groupby("ncr_region", as_index=False)
          .agg(total=("total_bookings", "sum"), failed=("failed_bookings", "sum"), supply=("supply_failures", "sum"), vtat=("avg_vtat_min", "mean"))
    )
    reg_summary["fail_pct"] = (reg_summary["failed"] / reg_summary["total"] * 100).round(2)
    reg_summary["supply_share_pct"] = (reg_summary["supply"] / reg_summary["failed"] * 100).round(2)

    lines = [
        f"# Automated Daily Ops Alert Digest (Generated {datetime.now():%Y-%m-%d %H:%M})",
        "",
        f"- **Marketplace Mean Failure Rate:** `{p_bar*100:.2f}%`",
        f"- **SPC +3σ Breach Events Detected:** `{len(breaches)}` region-days",
        "",
        "## Regional Guardrail Summary",
        reg_summary.to_markdown(index=False),
        "",
        "## Top 10 Out-of-Control (+3σ) Breach Days",
        breaches.head(10)[["booking_date", "ncr_region", "total_bookings", "fail_rate", "ucl", "avg_vtat_min"]].to_markdown(index=False)
        if not breaches.empty else "_No +3σ breaches detected._",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_MD} ({len(breaches)} 3-sigma breaches flagged).")


if __name__ == "__main__":
    main()
