"""Make the README charts.

Style follows "Storytelling with Data": one takeaway title per chart, gray for
context, one accent color for the point, no gridlines, direct labels.

The numbers come from the query outputs in notebooks/housing_analysis.ipynb
(complaints_predict_violations and borough_rates) and from
tableau/monthly_complaints_by_category.csv.

Run from the repo root:  python3 scripts/readme_charts.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

OUT = Path("images")
ACCENT, ORANGE, GRAY, INK, INK2 = "#257de0", "#e8590c", "#c9c9c9", "#222222", "#6b6b6b"
plt.rcParams.update({
    "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 11, "text.color": INK,
    "axes.edgecolor": GRAY, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2,
    "figure.facecolor": "white", "axes.facecolor": "white",
})


def header(fig, title, subtitle=None, source=None, sub_y=0.885):
    fig.text(0.02, 0.97, title, fontsize=16, fontweight="bold", va="top")
    if subtitle:
        fig.text(0.02, sub_y, subtitle, fontsize=11.5, color=INK2, va="top")
    if source:
        fig.text(0.02, 0.02, source, fontsize=9, color=INK2)


def clean(ax, keep=()):
    for side in ["top", "right", "left", "bottom"]:
        if side not in keep:
            ax.spines[side].set_visible(False)
    ax.tick_params(length=0)


# 1. Complaints predict serious violations ---------------------------------
tiers = ["None", "Low", "Medium", "High", "Very high"]
per_unit = ["0", "under 0.25", "0.25 to 1", "1 to 3", "3 or more"]
pct = [3.6, 34.8, 42.2, 62.4, 74.6]

fig, ax = plt.subplots(figsize=(10, 5.4))
fig.subplots_adjust(left=0.04, right=0.98, top=0.75, bottom=0.2)
colors = [ACCENT if i in (0, 4) else GRAY for i in range(5)]
ax.bar(range(5), pct, color=colors, width=0.62)
for i, v in enumerate(pct):
    ax.text(i, v + 1.5, f"{v:.0f}%", ha="center", fontsize=14,
            fontweight="bold", color=INK if i in (0, 4) else INK2)
ax.set_xticks(range(5), [f"{t}\n{p} per unit" for t, p in zip(tiers, per_unit)])
ax.set_yticks([])
ax.set_ylim(0, 85)
clean(ax, keep=("bottom",))
ax.set_xlabel("Tenant complaints in 2022–2023", labelpad=10)
header(fig, "Buildings with the most complaints were far more likely\nto have a serious violation the next year",
       "Share of buildings with a serious (Class C) violation in 2024",
       "NYC buildings with 3+ apartments. Source: NYC Open Data (HPD).", sub_y=0.865)
fig.savefig(OUT / "complaints-predict-violations.png", dpi=150)
plt.close(fig)

# 2. Borough rates ----------------------------------------------------------
boroughs = ["Bronx", "Brooklyn", "Staten Island", "Queens", "Manhattan"]
class_c = [176.1, 83.4, 53.2, 47.3, 42.8]

fig, ax = plt.subplots(figsize=(10, 4.4))
fig.subplots_adjust(left=0.16, right=0.95, top=0.74, bottom=0.12)
y = range(len(boroughs))[::-1]
ax.barh(y, class_c, color=[ACCENT] + [GRAY] * 4, height=0.62)
for yi, v, b in zip(y, class_c, boroughs):
    ax.text(v + 2, yi, f"{v:.0f}", va="center", fontsize=13,
            fontweight="bold" if b == "Bronx" else "normal",
            color=INK if b == "Bronx" else INK2)
ax.set_yticks(list(y), boroughs, fontsize=12)
ax.set_xticks([])
clean(ax)
header(fig, "The Bronx has about 4 times Manhattan's rate of serious violations",
       "Serious (Class C) violations per 1,000 apartments per year, 2022–2024",
       "Source: NYC Open Data (HPD).")
fig.savefig(OUT / "borough-rates.png", dpi=150)
plt.close(fig)

# 3. Heat season --------------------------------------------------------------
mc = pd.read_csv("tableau/monthly_complaints_by_category.csv", parse_dates=["date"])
is_heat = mc.major_category.str.upper() == "HEAT/HOT WATER"
heat = mc[is_heat].groupby("date").problems.sum() / 1000
other = mc[~is_heat].groupby("date").problems.sum() / 1000

fig, ax = plt.subplots(figsize=(10, 4.8))
fig.subplots_adjust(left=0.07, right=0.83, top=0.76, bottom=0.12)
ax.plot(other.index, other.values, color=GRAY, linewidth=2.5)
ax.plot(heat.index, heat.values, color=ORANGE, linewidth=3)
ax.text(heat.index[-1], heat.values[-1], "  Heat and\n  hot water", color=ORANGE,
        fontweight="bold", va="center", fontsize=12)
ax.text(other.index[-1], other.values[-1] - 4, "  All other\n  problems", color=INK2,
        va="center", fontsize=12)
ax.set_ylim(0, 70)
ax.set_yticks([0, 20, 40, 60], ["0", "20k", "40k", "60k"])
ax.set_xticks(pd.to_datetime(["2022-01-01", "2023-01-01", "2024-01-01"]), ["2022", "2023", "2024"])
clean(ax, keep=("bottom",))
header(fig, "Heat complaints spike every winter and almost disappear in summer",
       "Problems reported to HPD per month",
       "Source: NYC Open Data (HPD), 2022–2024.")
fig.savefig(OUT / "heat-season.png", dpi=150)
plt.close(fig)

print("saved charts to", OUT)
