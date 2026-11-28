"""Make the README charts (style: Storytelling with Data, Knaflic 2015).

Takeaway title, axis titles at the top left, gray for context, one accent
color for the point, no gridlines, labels in the same color as their data.
Numbers come from notebooks/housing_analysis.ipynb and the tableau/ CSVs.

Run from the repo root:  python3 scripts/readme_charts.py
"""
import matplotlib.pyplot as plt
import pandas as pd

BLUE, ORANGE, GRAY, DARK = "#257de0", "#e8590c", "#c9c9c9", "#6b6b6b"
plt.rcParams.update({"font.family": ["Helvetica", "Arial"], "font.size": 11,
                     "text.color": DARK, "axes.labelcolor": DARK,
                     "xtick.color": DARK, "ytick.color": DARK})


def finish(fig, ax, title, source, path, xlabel=None, ylabel=None, so_what=None):
    """Title top left, axis titles top left, optional action line, no clutter, save."""
    fig.suptitle(title, x=0.02, ha="left", fontsize=16, fontweight="bold", color="#222")
    fig.text(0.02, 0.02, source, fontsize=10)
    if so_what:  # the action we want the reader to take
        fig.text(0.02, 0.075, "So what: " + so_what, fontsize=12, fontweight="bold", color="#222")
    if xlabel:
        ax.set_xlabel(xlabel, loc="left")
    if ylabel:
        ax.set_ylabel(ylabel, loc="top")
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRAY)
    ax.tick_params(length=0)
    fig.savefig(path, dpi=150)
    plt.close(fig)


# 1. Complaints predict serious violations
tiers = ["None\n0", "Low\nunder 0.25", "Medium\n0.25 to 1", "High\n1 to 3", "Very high\n3 or more"]
buildings = [108909, 18892, 22702, 9576, 2771]
pct = [3.6, 34.8, 42.2, 62.4, 74.6]
colors = [BLUE, GRAY, GRAY, GRAY, BLUE]

fig, ax = plt.subplots(figsize=(8.5, 5.2))
fig.subplots_adjust(left=0.08, right=0.98, top=0.82, bottom=0.3)
ax.bar(range(5), pct, color=colors, width=0.62)
for i, v in enumerate(pct):
    ax.text(i, v + 1.5, f"{v:.0f}%", ha="center", fontsize=14, fontweight="bold",
            color=colors[i] if colors[i] == BLUE else DARK)
ax.set_xticks(range(5), [f"{t}\n{n:,} buildings" for t, n in zip(tiers, buildings)], fontsize=10)
ax.set_yticks([])
finish(fig, ax, "Buildings with the most complaints were far more likely\nto have a serious violation the next year",
       "NYC buildings with 3+ apartments. Source: NYC Open Data (HPD).",
       "images/complaints-predict-violations.png",
       xlabel="Tenant complaints per apartment, 2022–2023",
       ylabel="% with a serious violation in 2024",
       so_what="inspect the ~2,800 highest-complaint buildings before winter starts.")

# 2. Borough rates
boroughs = ["Manhattan", "Queens", "Staten Island", "Brooklyn", "Bronx"]
rates = [42.8, 47.3, 53.2, 83.4, 176.1]
colors = [GRAY] * 4 + [BLUE]

fig, ax = plt.subplots(figsize=(8.5, 4.2))
fig.subplots_adjust(left=0.17, right=0.95, top=0.8, bottom=0.2)
ax.barh(boroughs, rates, color=colors, height=0.62)
for y, (v, c) in enumerate(zip(rates, colors)):
    ax.text(v + 2, y, f"{v:.0f}", va="center", fontsize=13,
            fontweight="bold" if c == BLUE else "normal", color=c if c == BLUE else DARK)
ax.set_xticks([])
finish(fig, ax, "The Bronx has about 4 times Manhattan's rate of serious violations",
       "Average of 2022–2024. Source: NYC Open Data (HPD).", "images/borough-rates.png",
       xlabel="Serious violations per 1,000 apartments per year", ylabel="Borough")

# 3. Heat season
mc = pd.read_csv("tableau/monthly_complaints_by_category.csv", parse_dates=["date"])
is_heat = mc.major_category == "HEAT/HOT WATER"
heat = mc[is_heat].groupby("date").problems.sum() / 1000
other = mc[~is_heat].groupby("date").problems.sum() / 1000

fig, ax = plt.subplots(figsize=(8.5, 4.6))
fig.subplots_adjust(left=0.1, right=0.82, top=0.86, bottom=0.18)
ax.plot(other, color=GRAY, linewidth=2.5)
ax.plot(heat, color=ORANGE, linewidth=3)
ax.text(heat.index[-1], heat.iloc[-1], "  Heat and\n  hot water", color=ORANGE, fontweight="bold", va="center")
ax.text(other.index[-1], other.iloc[-1] - 4, "  All other\n  problems", va="center")
ax.set_yticks([0, 20, 40, 60], ["0", "20k", "40k", "60k"])
ax.set_xticks(pd.to_datetime(["2022-01-01", "2023-01-01", "2024-01-01"]), ["Jan 2022", "Jan 2023", "Jan 2024"])
finish(fig, ax, "Heat complaints spike every winter and almost disappear in summer",
       "Source: NYC Open Data (HPD).", "images/heat-season.png",
       xlabel="Month reported", ylabel="Problems reported per month")
