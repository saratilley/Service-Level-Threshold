"""
At what call volume and handle time does service level start to fail?

Demo for "Harborview Pet Health", a fictional company. No real data is used:
the model is Erlang C, and the staffing levels and targets are made up.

Erlang C gives the share of calls answered within a target time for a given
number of agents, calls per interval and average handle time (AHT). Running it
over a grid shows the edge where service level falls below target, and turns
that edge into simple triggers a supervisor can watch:
"with 12 people on phones, act once calls pass X per half hour."

Run:  python src/sl_thresholds.py
"""
from pathlib import Path
import math

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

SL_TARGET, ANSWER_SEC, INTERVAL = 0.80, 30, 1800      # 80% answered in 30 seconds, half-hour intervals
STAFF_LEVELS = [8, 10, 12, 14, 16]
AHT_RANGE = np.arange(240, 661, 30)                   # 4 to 11 minutes
CALL_RANGE = np.arange(10, 121, 1)                    # calls per half hour


def service_level(agents, calls, aht, t=ANSWER_SEC, interval=INTERVAL):
    """Erlang C: share of calls answered within t seconds."""
    a = calls * aht / interval
    if a >= agents:
        return 0.0
    s = sum(a ** k / math.factorial(k) for k in range(agents))
    top = a ** agents / math.factorial(agents) * agents / (agents - a)
    p_wait = top / (s + top)
    return max(0.0, 1 - p_wait * math.exp(-(agents - a) * t / aht))


# grid for every staff level
rows = []
for n in STAFF_LEVELS:
    for aht in AHT_RANGE:
        for c in CALL_RANGE:
            rows.append({"agents": n, "aht_sec": int(aht), "calls_per_half_hour": int(c),
                         "service_level": round(service_level(n, c, aht), 4),
                         "occupancy": round(min(1.0, c * aht / INTERVAL / n), 3)})
grid = pd.DataFrame(rows)

# triggers: most calls per half hour that still meet target
ok = grid[grid["service_level"] >= SL_TARGET]
triggers = (ok.groupby(["agents", "aht_sec"])["calls_per_half_hour"].max()
              .unstack("aht_sec").reindex(index=STAFF_LEVELS))
triggers.columns = [f"AHT {c // 60}:{c % 60:02d}" for c in triggers.columns]
print("Most calls per half hour that still meet 80/30:")
print(triggers.iloc[:, ::2].to_string())

# how fast it falls apart: service level 10% past the trigger
cliff = []
for n in STAFF_LEVELS:
    for aht in (300, 420, 540):
        limit = ok.query("agents == @n and aht_sec == @aht")["calls_per_half_hour"].max()
        over = int(round(limit * 1.10))
        cliff.append({"agents": n, "aht_sec": aht, "trigger_calls": int(limit),
                      "sl_at_trigger": round(service_level(n, limit, aht), 3),
                      "calls_10pct_over": over, "sl_10pct_over": round(service_level(n, over, aht), 3)})
cliff = pd.DataFrame(cliff)
print(cliff.to_string(index=False))

# handle-time sensitivity at 12 agents: calls that fit when AHT rises 60 seconds
sens = triggers.loc[12]
print(f"At 12 agents, each extra minute of AHT costs about "
      f"{-np.diff(sens.values[::2]).mean():.0f} calls per half hour of capacity")

with pd.ExcelWriter(OUT / "sl_thresholds.xlsx", engine="openpyxl") as xw:
    triggers.reset_index().to_excel(xw, sheet_name="Triggers", index=False)
    cliff.to_excel(xw, sheet_name="Past the trigger", index=False)
    grid.to_excel(xw, sheet_name="Full grid", index=False)
    for ws in xw.book.worksheets:
        ws.freeze_panes = "B2"
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 14

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

g12 = grid[(grid["agents"] == 12) & (grid["calls_per_half_hour"] <= 90)].pivot(index="aht_sec", columns="calls_per_half_hour", values="service_level")
cmap = LinearSegmentedColormap.from_list("sl", ["#C62828", "#F6C9A8", "#F7F6F3", "#A9C4E2", "#1F3A5F"])
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1.25, 1]})
ax = axes[0]
im = ax.imshow(g12.values * 100, aspect="auto", origin="lower", cmap=cmap, vmin=0, vmax=100,
               extent=[g12.columns.min(), g12.columns.max(), AHT_RANGE[0] / 60, AHT_RANGE[-1] / 60])
ax.contour(g12.columns, g12.index / 60, g12.values, levels=[SL_TARGET], colors="#141413", linewidths=1.5)
ax.set_xlabel("Calls per half hour")
ax.set_ylabel("Average handle time (minutes)")
ax.set_title("Service level with 12 agents (black line = 80/30)", fontsize=10)
fig.colorbar(im, ax=ax, label="% answered in 30 s")

ax = axes[1]
palette = ["#B9CCE3", "#7FA7D3", "#4F81BD", "#2C5A8A", "#1F3A5F"]
for n, color in zip(STAFF_LEVELS, palette):
    ax.plot(AHT_RANGE / 60, triggers.loc[n].values, color=color, lw=2, label=f"{n} agents")
ax.set_xlabel("Average handle time (minutes)")
ax.set_ylabel("Most calls per half hour at 80/30")
ax.set_title("Trigger points by staffing level", fontsize=10)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, fontsize=8)
fig.suptitle("Where service level starts to fail (Erlang C, fictional staffing)", fontsize=11)
fig.tight_layout()
fig.savefig(OUT / "sl_thresholds.png", dpi=160)
print("Wrote sl_thresholds.xlsx and sl_thresholds.png")
