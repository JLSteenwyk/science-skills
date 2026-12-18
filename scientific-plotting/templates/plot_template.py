#!/usr/bin/env python3
"""Publication figure template: matplotlib/seaborn + pypubfigs (colorblind-friendly).

Cite ggpubfigs: Steenwyk JL, Rokas A. 2021. Microbiol Resour Announc 10(44):e00871-21.
doi:10.1128/MRA.00871-21
"""

from importlib.metadata import version

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from pypubfigs import friendly_pal, theme_simple

# ---- Theme (call before creating figures) -------------------------------------
theme_simple(base_size=9)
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
# A dot takes up roughly 1/26 of the usable height at this print size.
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
fig, ax = plt.subplots(figsize=(89 * mm, 70 * mm), layout="constrained", facecolor="white")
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
labels = []
for i, name in enumerate(groups):
    values = df.loc[df.group == name, "value"].dropna().to_numpy()
    lanes = point_lanes(values, span / 26 if span else 1)
    ax.scatter(i + 0.24 + 0.085 * lanes, values, s=13, color=group_cols[name], linewidths=0)
    labels.append(f"{name}\nn = {len(values)}")
ax.set_xlim(-0.38, len(groups) - 0.38)
ax.set_xticks(np.arange(len(groups)) + 0.12, labels)
ax.set_xlabel("")
ax.set_ylabel("Simulated growth rate (h$^{-1}$)")

# ---- Export at final print size -----------------------------------------------
fig.savefig("figure.pdf")
fig.savefig("figure.png", dpi=300)
plt.close(fig)
print(f"matplotlib {matplotlib.__version__}, seaborn {sns.__version__}, pypubfigs {version('pypubfigs')}")
