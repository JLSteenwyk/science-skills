#!/usr/bin/env python3
"""Distribution with observations. Optionally pass --journal nature, science, science-art or cell.

Cite ggpubfigs: Steenwyk JL, Rokas A. 2021. Microbiol Resour Announc 10(44):e00871-21.
doi:10.1128/MRA.00871-21
"""

import argparse
import csv
from importlib.metadata import version
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from pypubfigs import friendly_pal, theme_simple

# Keep the original standalone defaults. The optional layouts need the profile CSV.
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--journal", choices=["nature", "science", "science-art", "cell"])
journal = parser.parse_args().journal
width, height, dot_area, lane_step = 89, 70, 13, 0.085
if journal:
    with (Path(__file__).resolve().parents[1] / "references/journal-profiles.csv").open(
        encoding="utf-8"
    ) as f:
        profile = next(row for row in csv.DictReader(f) if row["journal"] == journal)
    width = min(float(w) for w in profile["widths_mm"].split("|") if float(w) >= 85)
    if profile["min_marker_pt"]:
        height, dot_area, lane_step = 84, float(profile["min_marker_pt"]) ** 2, 0.10
    if profile["provisional"] == "yes":
        print("Provisional sizing. Check the current Cell instructions.")

# ---- Theme (call before creating figures) -------------------------------------
theme_simple(base_size=7 if journal else 9)
if journal:
    plt.rcParams.update(
        {"axes.labelsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.grid": False}
    )
plt.rcParams["savefig.bbox"] = None
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["pdf.fonttype"] = 42  # editable text in PDF
plt.rcParams["svg.fonttype"] = "none"

# ---- Data ---------------------------------------------------------------------
# Replace with: df = pd.read_csv("data.csv")
rng = np.random.default_rng(1)
groups = ["Control", "Drug A", "Drug B"]
df = pd.DataFrame(
    {
        "group": np.repeat(groups, 20),
        "value": np.concatenate([rng.normal(m, 2, 20) for m in (10, 13, 8)]),
    }
)

# ---- Colors: one fixed mapping reused across all figures ----------------------
group_cols = dict(zip(groups, friendly_pal("ito_seven")[: len(groups)], strict=True))


# ---- Plot: box and observations side by side -----------------------------------
# Allow more room for the 6 pt Science symbols. Recheck gaps after a data or size change.
# Stack close observations horizontally. Keep all measured y coordinates exact.
def point_lanes(values, gap):
    ends = np.full(5, -np.inf)
    lanes = np.empty(len(values), dtype=int)
    for i in np.argsort(values, kind="stable"):
        free = np.flatnonzero(values[i] - ends >= gap)
        if not len(free):
            raise ValueError("Points need more space. Widen the group or split it into panels.")
        lane = free[0]
        ends[lane] = values[i]
        lanes[i] = lane
    return lanes


mm = 1 / 25.4
fig, ax = plt.subplots(figsize=(width * mm, height * mm), layout="constrained", facecolor="white")
sns.boxplot(
    data=df,
    x="group",
    y="value",
    hue="group",
    palette=group_cols,
    order=groups,
    width=0.26,
    saturation=1,
    showfliers=False,
    boxprops={"alpha": 0.6},
    linewidth=0.8,
    legend=False,
    ax=ax,
)
span = df.value.max() - df.value.min()
slots = 24 if dot_area >= 36 else 26
labels = []
for i, name in enumerate(groups):
    values = df.loc[df.group == name, "value"].dropna().to_numpy()
    lanes = point_lanes(values, span / slots if span else 1)
    ax.scatter(i + 0.24 + lane_step * lanes, values, s=dot_area, color=group_cols[name], linewidths=0)
    labels.append(f"{name}\nn = {len(values)}")
ax.set_xlim(-0.38, len(groups) - (0.28 if dot_area >= 36 else 0.38))
ax.set_xticks(np.arange(len(groups)) + 0.12, labels)
ax.set_xlabel("")
ax.set_ylabel("Simulated growth rate (per hour)" if journal else "Simulated growth rate (h$^{-1}$)")

# ---- Export at final print size -----------------------------------------------
fig.savefig("figure.pdf")
fig.savefig("figure.png", dpi=300)
plt.close(fig)
print(
    f"matplotlib {matplotlib.__version__}, seaborn {sns.__version__}, pypubfigs {version('pypubfigs')}"
)
