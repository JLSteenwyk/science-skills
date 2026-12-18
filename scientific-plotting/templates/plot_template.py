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
plt.rcParams["pdf.fonttype"] = 42   # editable text in PDF
plt.rcParams["svg.fonttype"] = "none"

# ---- Data ---------------------------------------------------------------------
# Replace with: df = pd.read_csv("data.csv")
rng = np.random.default_rng(1)
groups = ["Control", "Drug A", "Drug B"]
df = pd.DataFrame({
    "group": np.repeat(groups, 20),
    "value": np.concatenate([rng.normal(m, 2, 20) for m in (10, 13, 8)]),
})

# ---- Colors: one fixed mapping reused across all figures ----------------------
group_cols = dict(zip(groups, friendly_pal("ito_seven")[: len(groups)]))

# ---- Plot: show the data (box + jittered points) ------------------------------
mm = 1 / 25.4
fig, ax = plt.subplots(figsize=(89 * mm, 70 * mm), layout="constrained", facecolor="white")
sns.boxplot(data=df, x="group", y="value", hue="group", palette=group_cols,
            order=groups, width=0.5, saturation=1, showfliers=False, boxprops={"alpha": 0.6},
            legend=False, ax=ax)
np.random.seed(1)  # seaborn jitter uses the legacy NumPy generator
sns.stripplot(data=df, x="group", y="value", hue="group", palette=group_cols,
              order=groups, jitter=0.12, size=3.5, alpha=0.8, legend=False, ax=ax)
ax.set_xticks(range(len(groups)), [f"{g}\nn = {df.value[df.group == g].count()}" for g in groups])
ax.set_xlabel("")
ax.set_ylabel("Growth rate (h$^{-1}$)")

# ---- Export at final print size -----------------------------------------------
fig.savefig("figure.pdf")
fig.savefig("figure.png", dpi=300)
print(f"matplotlib {matplotlib.__version__}, seaborn {sns.__version__}, pypubfigs {version('pypubfigs')}")
