# powerbi/scripts/spc_control_chart.py
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

if "dataset" not in globals():
    raise RuntimeError("Run inside Power BI Python visual or supply `dataset` DataFrame.")

df = dataset.copy()
col_map = {}
for c in df.columns:
    cl = c.lower()
    if "date" in cl:
        col_map[c] = "booking_date"
    elif "fail" in cl:
        col_map[c] = "failed_bookings"
    elif "total" in cl or "count" in cl:
        col_map[c] = "total_bookings"
    elif "vtat" in cl:
        col_map[c] = "avg_vtat"
df = df.rename(columns=col_map)

df["booking_date"] = pd.to_datetime(df["booking_date"])
df = df.sort_values("booking_date").dropna(subset=["booking_date", "total_bookings", "failed_bookings"])

daily = (
    df.groupby("booking_date", as_index=False)
      .agg(
          total_bookings=("total_bookings", "sum"),
          failed_bookings=("failed_bookings", "sum"),
          avg_vtat=("avg_vtat", "mean"),
      )
)
daily["p"] = daily["failed_bookings"] / daily["total_bookings"].replace(0, np.nan)

p_bar = daily["failed_bookings"].sum() / daily["total_bookings"].sum()
se_p = np.sqrt(p_bar * (1.0 - p_bar) / daily["total_bookings"].clip(lower=1))
daily["p_ucl"] = np.minimum(1.0, p_bar + 3.0 * se_p)
daily["p_lcl"] = np.maximum(0.0, p_bar - 3.0 * se_p)
daily["p_breach"] = (daily["p"] > daily["p_ucl"]) | (daily["p"] < daily["p_lcl"])

vtat_mean = daily["avg_vtat"].mean()
vtat_std = daily["avg_vtat"].std(ddof=1)
daily["vtat_ucl"] = vtat_mean + 3.0 * vtat_std
daily["vtat_breach"] = daily["avg_vtat"] > daily["vtat_ucl"]

plt.rcParams.update({"font.family": "Segoe UI", "axes.edgecolor": "#D2D2CD", "axes.linewidth": 0.8})
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.4, 5.6), sharex=True, gridspec_kw={"hspace": 0.44})
fig.patch.set_facecolor("#FFFFFF")

ax1.plot(daily["booking_date"], daily["p"] * 100, color="#121212", linewidth=1.15, label="Daily Failure Rate %")
ax1.plot(daily["booking_date"], daily["p_ucl"] * 100, color="#E11D48", linestyle="--", linewidth=1.0, label="±3σ Limits")
ax1.plot(daily["booking_date"], daily["p_lcl"] * 100, color="#E11D48", linestyle="--", linewidth=1.0)
ax1.axhline(p_bar * 100, color="#64748B", linestyle=":", linewidth=1.1, label=f"Mean ({p_bar*100:.1f}%)")
bp = daily[daily["p_breach"]]
if not bp.empty:
    ax1.scatter(bp["booking_date"], bp["p"] * 100, color="#E11D48", s=40, zorder=5, label=f"3σ Breach ({len(bp)}d)")
ax1.set_ylim(28, 49)
ax1.set_title("Daily Marketplace Failure Rate - SPC p-Chart (±3σ)", loc="left", pad=20, fontsize=11, fontweight="bold", color="#14202A")
ax1.set_ylabel("Failure %", fontsize=9, color="#485159")
ax1.grid(axis="y", color="#EFEFED", linewidth=0.8)
ax1.spines[["top", "right"]].set_visible(False)
ax1.legend(loc="lower right", bbox_to_anchor=(1.0, 1.02), frameon=False, fontsize=9.5, ncol=4)

ax2.plot(daily["booking_date"], daily["avg_vtat"], color="#059669", linewidth=1.15, label="Daily Avg VTAT (min)")
ax2.axhline(vtat_mean, color="#64748B", linestyle=":", linewidth=1.1, label=f"Mean ({vtat_mean:.2f}m)")
ax2.axhline(daily["vtat_ucl"].iloc[0], color="#D97706", linestyle="--", linewidth=1.0, label=f"+3σ ({daily['vtat_ucl'].iloc[0]:.2f}m)")
bv = daily[daily["vtat_breach"]]
if not bv.empty:
    ax2.scatter(bv["booking_date"], bv["avg_vtat"], color="#D97706", s=40, zorder=5, label=f"VTAT Spike ({len(bv)}d)")
ax2.set_ylim(7.85, 9.25)
ax2.set_title("Daily Pickup Wait Time - Avg VTAT (±3σ Monitor)", loc="left", pad=20, fontsize=11, fontweight="bold", color="#14202A")
ax2.set_ylabel("Avg VTAT (min)", fontsize=9, color="#485159")
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
ax2.grid(axis="y", color="#EFEFED", linewidth=0.8)
ax2.spines[["top", "right"]].set_visible(False)
ax2.legend(loc="lower right", bbox_to_anchor=(1.0, 1.02), frameon=False, fontsize=9.5, ncol=4)

fig.subplots_adjust(left=0.06, right=0.98, top=0.90, bottom=0.09)
plt.show()
