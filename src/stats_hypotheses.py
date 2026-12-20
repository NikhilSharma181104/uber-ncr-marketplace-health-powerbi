# src/stats_hypotheses.py
"""
Runs formal statistical hypothesis tests (H1, H2, H3) and Kitagawa
Mix-vs-Rate Decomposition on data/raw/ncr_ride_bookings.csv.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "ncr_ride_bookings.csv"
ZONE_CSV = ROOT / "data" / "processed" / "dim_zone_manager.csv"
OUT_CSV = ROOT / "data" / "processed" / "hypothesis_stats_summary.csv"


def load_clean() -> pd.DataFrame:
    df = pd.read_csv(RAW_CSV, keep_default_na=False)
    for col in df.columns:
        df[col] = df[col].replace("null", np.nan)
    for col in ["Booking ID", "Customer ID", "Booking Status", "Vehicle Type", "Pickup Location"]:
        df[col] = df[col].astype(str).str.replace('"', "", regex=False).str.strip()
    df["Date"] = pd.to_datetime(df["Date"])
    df["Time_Parsed"] = pd.to_datetime(df["Time"], format="%H:%M:%S")
    df["Hour"] = df["Time_Parsed"].dt.hour
    df["Avg VTAT"] = pd.to_numeric(df["Avg VTAT"], errors="coerce")
    df["Booking Value"] = pd.to_numeric(df["Booking Value"], errors="coerce")
    df["is_completed"] = (df["Booking Status"] == "Completed").astype(int)
    df["is_failed"] = (df["Booking Status"] != "Completed").astype(int)
    df["is_cust_cancel"] = (df["Booking Status"] == "Cancelled by Customer").astype(int)
    df["is_supply_fail"] = df["Booking Status"].isin(["No Driver Found", "Cancelled by Driver"]).astype(int)

    zm = pd.read_csv(ZONE_CSV)
    df = df.merge(zm, left_on="Pickup Location", right_on="pickup_location", how="left")
    return df


def kitagawa_decomposition(df_a: pd.DataFrame, df_b: pd.DataFrame, seg_col: str) -> dict:
    """
    Decomposes aggregate failure-rate gap (Rate_B - Rate_A) across segments into:
      Rate Effect = sum( avg_mix * (rate_b - rate_a) )
      Mix Effect  = sum( avg_rate * (mix_b - mix_a) )
    """
    g_a = df_a.groupby(seg_col).agg(n=("is_failed", "count"), fail=("is_failed", "sum"))
    g_b = df_b.groupby(seg_col).agg(n=("is_failed", "count"), fail=("is_failed", "sum"))
    m = g_a.join(g_b, lsuffix="_a", rsuffix="_b", how="outer").fillna(0)
    m["mix_a"] = m["n_a"] / m["n_a"].sum()
    m["mix_b"] = m["n_b"] / m["n_b"].sum()
    m["rate_a"] = np.where(m["n_a"] > 0, m["fail_a"] / m["n_a"], 0)
    m["rate_b"] = np.where(m["n_b"] > 0, m["fail_b"] / m["n_b"], 0)

    rate_effect = np.sum(0.5 * (m["mix_a"] + m["mix_b"]) * (m["rate_b"] - m["rate_a"]))
    mix_effect = np.sum(0.5 * (m["rate_a"] + m["rate_b"]) * (m["mix_b"] - m["mix_a"]))
    total_gap = (df_b["is_failed"].mean()) - (df_a["is_failed"].mean())
    return {
        "total_gap_pp": round(total_gap * 100, 4),
        "rate_effect_pp": round(rate_effect * 100, 4),
        "mix_effect_pp": round(mix_effect * 100, 4),
    }


def main() -> None:
    df = load_clean()
    results = []

    # --- H1: Customer Cancel Rate for Avg VTAT > 10 min vs <= 5 min (Assigned Rides) ---
    assigned = df[df["Avg VTAT"].notna()].copy()
    low_v = assigned[assigned["Avg VTAT"] <= 5.0]
    high_v = assigned[assigned["Avg VTAT"] > 10.0]
    z_stat, p_h1 = proportions_ztest(
        [high_v["is_cust_cancel"].sum(), low_v["is_cust_cancel"].sum()],
        [len(high_v), len(low_v)]
    )
    r_low = low_v["is_cust_cancel"].mean()
    r_high = high_v["is_cust_cancel"].mean()
    lift_h1_pp = (r_high - r_low) * 100
    verdict_h1 = "Supported" if (lift_h1_pp >= 5.0 and p_h1 < 0.05) else ("Partial" if p_h1 < 0.05 else "Rejected")
    print(f"[H1] VTAT<=5m: {r_low*100:.2f}% (n={len(low_v)}) vs VTAT>10m: {r_high*100:.2f}% (n={len(high_v)}) | Lift={lift_h1_pp:+.2f} pp | z={z_stat:.2f}, p={p_h1:.4e} -> {verdict_h1}")
    results.append({"hypothesis": "H1_VTAT_Threshold", "metric_a": round(r_low*100, 3), "metric_b": round(r_high*100, 3), "diff_pp": round(lift_h1_pp, 3), "p_value": float(p_h1), "verdict": verdict_h1})

    # --- H2: Zone x Peak Hour Spread + Kitagawa Decomposition (Evening Peak vs Midday) ---
    df["day_period"] = np.where((df["Hour"] >= 17) & (df["Hour"] <= 21), "Evening Peak",
                       np.where((df["Hour"] >= 11) & (df["Hour"] <= 16), "Midday", "Other"))
    zone_rates = df.groupby("Pickup Location").agg(n=("is_failed", "count"), fail_rate=("is_failed", "mean"))
    top5_worst = zone_rates.sort_values("fail_rate", ascending=False).head(5)["fail_rate"].mean()
    top5_best = zone_rates.sort_values("fail_rate", ascending=True).head(5)["fail_rate"].mean()
    spread_h2_pp = (top5_worst - top5_best) * 100
    ct = pd.crosstab(df["ncr_region"], df["is_failed"])
    chi2, p_h2, _, _ = stats.chi2_contingency(ct)
    kit = kitagawa_decomposition(df[df["day_period"] == "Midday"], df[df["day_period"] == "Evening Peak"], "Vehicle Type")
    verdict_h2 = "Supported" if (spread_h2_pp >= 8.0 and p_h2 < 0.05) else "Rejected"
    print(f"[H2] Worst-5 Zones={top5_worst*100:.2f}% vs Best-5 Zones={top5_best*100:.2f}% | Spread={spread_h2_pp:.2f} pp | Region Chi2 p={p_h2:.4e} -> {verdict_h2}")
    print(f"     Kitagawa (Evening Peak - Midday by Vehicle): {kit}")
    results.append({"hypothesis": "H2_Zone_Mix_Spread", "metric_a": round(top5_best*100, 3), "metric_b": round(top5_worst*100, 3), "diff_pp": round(spread_h2_pp, 3), "p_value": float(p_h2), "verdict": verdict_h2})

    # --- H3: Supply Share of Failures + First-Ride Failure vs Repeat Retention ---
    supply_share = df["is_supply_fail"].sum() / df["is_failed"].sum() * 100
    df_sorted = df.sort_values(["Customer ID", "Date", "Time_Parsed"])
    cust = df_sorted.groupby("Customer ID").agg(
        attempts=("Booking ID", "count"),
        first_status=("Booking Status", "first")
    )
    cust["is_repeat"] = (cust["attempts"] >= 2).astype(int)
    c_comp = cust[cust["first_status"] == "Completed"]
    c_fail = cust[cust["first_status"] != "Completed"]
    z_h3, p_h3 = proportions_ztest([c_fail["is_repeat"].sum(), c_comp["is_repeat"].sum()], [len(c_fail), len(c_comp)])
    rep_comp = c_comp["is_repeat"].mean() * 100
    rep_fail = c_fail["is_repeat"].mean() * 100
    diff_h3_pp = rep_fail - rep_comp
    print(f"[H3] Supply Share of Failures={supply_share:.2f}% | Repeat Rate after Completed={rep_comp:.2f}% vs Failed={rep_fail:.2f}% (Diff={diff_h3_pp:+.2f} pp, p={p_h3:.4e})")
    results.append({"hypothesis": "H3_Supply_and_Retention", "metric_a": round(rep_comp, 3), "metric_b": round(rep_fail, 3), "diff_pp": round(diff_h3_pp, 3), "p_value": float(p_h3), "verdict": f"Supply={supply_share:.1f}%, Ret={diff_h3_pp:+.2f}pp"})

    pd.DataFrame(results).to_csv(OUT_CSV, index=False)
    print("Saved statistical summary to:", OUT_CSV)


if __name__ == "__main__":
    main()
