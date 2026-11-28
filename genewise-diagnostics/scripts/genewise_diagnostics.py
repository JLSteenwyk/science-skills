#!/usr/bin/env python3
"""Gene-wise diagnostics for a phylogenomic data matrix using PhyKIT.

For every gene (an alignment plus its gene tree), compute information-content,
compositional, tree-shape, and support metrics with PhyKIT; flag outlier genes;
write top-fraction gene subsets for sensitivity analyses; and draw a two-panel
summary figure with colorblind-friendly pypubfigs colors.

Usage:
  genewise_diagnostics.py -a ALIGNMENT_DIR -t TREE_DIR [-s SPECIES_TREE]
                          [-o OUTDIR] [-p THREADS] [-f FRACTION]

Gene IDs are the file name with known alignment/tree extensions removed from
the end (gene01.mafft.clipkit and gene01.treefile both map to "gene01";
OG0001.1.fa maps to "OG0001.1"). With --aln-suffix/--tree-suffix, exactly that
suffix is removed instead.

Cite PhyKIT: Steenwyk JL et al. 2021. Bioinformatics 37(16):2325-2331.
doi:10.1093/bioinformatics/btab096
Cite ggpubfigs (pypubfigs palettes): Steenwyk JL, Rokas A. 2021.
Microbiol Resour Announc 10(44):e00871-21. doi:10.1128/MRA.00871-21
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

ALN_EXTS = {".fa", ".fas", ".fasta", ".faa", ".fna", ".aln", ".mafft", ".clipkit", ".phy", ".phylip"}
TREE_EXTS = {".tre", ".tree", ".treefile", ".nwk", ".newick", ".contree"}

# column -> (axis label, direction). direction: "high" = higher is better,
# "low" = lower is better, "none" = no preferred direction (flag both tails).
METRICS = {
    "alignment_length":            ("Alignment length (sites)", "high"),
    "parsimony_informative_sites": ("Parsimony-informative sites", "high"),
    "variable_sites_pct":          ("Variable sites (%)", "none"),
    "rcv":                         ("RCV", "low"),
    "treeness":                    ("Treeness", "high"),
    "treeness_over_rcv":           ("Treeness/RCV", "high"),
    "saturation":                  ("Saturation (slope)", "high"),
    "dvmc":                        ("DVMC", "low"),
    "evolutionary_rate":           ("Evolutionary rate", "none"),
    "mean_pairwise_identity":      ("Mean pairwise identity", "none"),
    "mean_bipartition_support":    ("Mean bipartition support", "high"),
    "lb_score_sd":                 ("LB score SD", "low"),
    "normalized_rf":               ("nRF to species tree", "low"),
}


# ---- citations (all verified against DOI records) -----------------------------
REFS = {
    "phykit": ("Steenwyk JL, Buida TJ, Labella AL, Li Y, Shen X-X, Rokas A. 2021. PhyKIT: a broadly applicable "
               "UNIX shell toolkit for processing and analyzing phylogenomic data. Bioinformatics 37(16):2325-2331. "
               "https://doi.org/10.1093/bioinformatics/btab096"),
    "ggpubfigs": ("Steenwyk JL, Rokas A. 2021. ggpubfigs: colorblind-friendly color palettes and ggplot2 graphic "
                  "system extensions for publication-quality scientific figures. Microbiology Resource Announcements "
                  "10(44):e00871-21. https://doi.org/10.1128/MRA.00871-21"),
    "matplotlib": ("Hunter JD. 2007. Matplotlib: a 2D graphics environment. Computing in Science & Engineering "
                   "9(3):90-95. https://doi.org/10.1109/MCSE.2007.55"),
    "shen2016": ("Shen X-X, Salichos L, Rokas A. 2016. A genome-scale investigation of how sequence, function, and "
                 "tree-based gene properties influence phylogenetic inference. Genome Biology and Evolution "
                 "8(8):2565-2580. https://doi.org/10.1093/gbe/evw179"),
    "clipkit": ("Steenwyk JL, Buida TJ, Li Y, Shen X-X, Rokas A. 2020. ClipKIT: a multiple sequence alignment "
                "trimming software for accurate phylogenomic inference. PLOS Biology 18(12):e3001007. "
                "https://doi.org/10.1371/journal.pbio.3001007"),
    "phillips2003": ("Phillips MJ, Penny D. 2003. The root of the mammalian tree inferred from whole mitochondrial "
                     "genomes. Molecular Phylogenetics and Evolution 28(2):171-185. "
                     "https://doi.org/10.1016/S1055-7903(03)00057-5"),
    "lanyon1988": ("Lanyon SM. 1988. The stochastic mode of molecular evolution: what consequences for systematic "
                   "investigations? The Auk 105(3):565-573. https://doi.org/10.1093/auk/105.3.565"),
    "philippe2011": ("Philippe H, Brinkmann H, Lavrov DV, Littlewood DTJ, Manuel M, Woerheide G, Baurain D. 2011. "
                     "Resolving difficult phylogenetic questions: why more sequences are not enough. PLoS Biology "
                     "9(3):e1000602. https://doi.org/10.1371/journal.pbio.1000602"),
    "liu2017": ("Liu L, Zhang J, Rheindt FE, Lei F, Qu Y, Wang Y, Zhang Y, Sullivan C, Nie W, Wang J, Yang F, Chen J, "
                "Edwards SV, Meng J, Wu S. 2017. Genomic evidence reveals a radiation of placental mammals "
                "uninterrupted by the KPg boundary. PNAS 114(35). https://doi.org/10.1073/pnas.1616744114"),
    "telford2014": ("Telford MJ, Lowe CJ, Cameron CB, Ortega-Martinez O, Aronowicz J, Oliveri P, Copley RR. 2014. "
                    "Phylogenomic analysis of echinoderm class relationships supports Asterozoa. Proceedings of the "
                    "Royal Society B 281(1786):20140479. https://doi.org/10.1098/rspb.2014.0479"),
    "chen2017": ("Chen M-Y, Liang D, Zhang P. 2017. Phylogenomic resolution of the phylogeny of laurasiatherian "
                 "mammals: exploring phylogenetic signals within coding and noncoding sequences. Genome Biology and "
                 "Evolution 9(8):1998-2012. https://doi.org/10.1093/gbe/evx147"),
    "struck2014": ("Struck TH. 2014. TreSpEx: detection of misleading signal in phylogenetic reconstructions based "
                   "on tree information. Evolutionary Bioinformatics 10. https://doi.org/10.4137/EBO.S14239"),
    "shen2018": ("Shen X-X, Opulente DA, Kominek J, Zhou X, Steenwyk JL, et al. 2018. Tempo and mode of genome "
                 "evolution in the budding yeast subphylum. Cell 175(6):1533-1545. "
                 "https://doi.org/10.1016/j.cell.2018.10.023"),
    "rf1981": ("Robinson DF, Foulds LR. 1981. Comparison of phylogenetic trees. Mathematical Biosciences "
               "53(1-2):131-147. https://doi.org/10.1016/0025-5564(81)90043-2"),
}
METRIC_REFS = {
    "parsimony_informative_sites": ["shen2016", "clipkit"],
    "rcv": ["phillips2003"],
    "treeness": ["lanyon1988", "phillips2003"],
    "treeness_over_rcv": ["phillips2003"],
    "saturation": ["philippe2011"],
    "dvmc": ["liu2017"],
    "evolutionary_rate": ["telford2014"],
    "mean_pairwise_identity": ["chen2017"],
    "lb_score_sd": ["struck2014"],
    "n_spurious_sequences": ["shen2018"],
    "normalized_rf": ["rf1981"],
}


def write_citations(df: pd.DataFrame, outdir: Path, figure: bool, phykit_version: str, n_genes: int,
                    fraction: float, species_tree: bool):
    keys = ["phykit", "shen2016"]
    for col, refs in METRIC_REFS.items():
        if col in df and df[col].notna().any():
            keys += [k for k in refs if k not in keys]
    if figure:
        keys += ["ggpubfigs", "matplotlib"]
    lines = ["Citations for this analysis (cite all that apply):", ""]
    lines += [f"- {REFS[k]}" for k in keys]
    (outdir / "citations.txt").write_text("\n".join(lines) + "\n")
    pct = int(round(fraction * 100))
    has = lambda c: c in df and df[c].notna().any()

    def join(items):
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + (", and " if len(items) > 2 else " and ") + items[-1]

    aln = [t for c, t in [
        ("alignment_length", "alignment length"),
        ("parsimony_informative_sites", "the number of parsimony-informative sites (Shen et al. 2016)"),
        ("variable_sites_pct", "the percentage of variable sites"),
        ("rcv", "relative composition variability (RCV; Phillips and Penny 2003)"),
        ("mean_pairwise_identity", "average pairwise identity (Chen et al. 2017)"),
    ] if has(c)]
    tre = [t for c, t in [
        ("treeness", "treeness (Lanyon 1988; Phillips and Penny 2003)"),
        ("treeness_over_rcv", "treeness/RCV (Phillips and Penny 2003)"),
        ("dvmc", "the degree of violation of a molecular clock (DVMC; Liu et al. 2017)"),
        ("evolutionary_rate", "evolutionary rate (Telford et al. 2014)"),
        ("mean_bipartition_support", "mean bipartition support"),
        ("lb_score_sd", "the standard deviation of long-branch scores (Struck 2014)"),
    ] if has(c)]
    parts = [f"Gene-wise properties of {n_genes} gene alignments and their corresponding gene trees were "
             f"calculated using PhyKIT v{phykit_version} (Steenwyk et al. 2021)."]
    if aln:
        parts.append(f"Alignment-based properties included {join(aln)}.")
    if tre:
        parts.append(f"Tree-based properties included {join(tre)}.")
    if has("saturation"):
        parts.append("Saturation was estimated as the slope of the regression of uncorrected pairwise distances "
                     "on patristic distances (Philippe et al. 2011).")
    if has("n_spurious_sequences"):
        parts.append("Putatively spurious sequences were identified as terminal branches longer than 20 times the "
                     "median branch length (Shen et al. 2018).")
    if species_tree and has("normalized_rf"):
        parts.append("Topological distance between each gene tree and the species tree was measured using the "
                     "normalized Robinson-Foulds distance (Robinson and Foulds 1981).")
    parts.append("Genes were flagged as outliers when a property fell beyond the 1.5 interquartile range fence in "
                 "the direction associated with poorer phylogenetic informativeness. For each property, the top "
                 f"{pct}% of genes were retained to construct data matrices for sensitivity analyses.")
    if figure:
        parts.append("Figures were generated using matplotlib (Hunter 2007) with colorblind-friendly color "
                     "palettes from pypubfigs, the Python implementation of ggpubfigs (Steenwyk and Rokas 2021).")
    missing = [METRICS[c][0] for c in METRICS if c not in df or not df[c].notna().any()]
    if species_tree is False:
        missing = [m for m in missing if m != METRICS["normalized_rf"][0]]
    methods = " ".join(parts)
    if missing:
        methods += ("\n\n[Note for the author, delete before use: these metrics produced no values and are omitted "
                    "above: " + ", ".join(missing) + ". See errors.txt.]")
    (outdir / "methods_draft.txt").write_text(methods + "\n")
    bib_src = Path(__file__).resolve().parent.parent / "references.bib"
    if bib_src.exists():
        shutil.copy(bib_src, outdir / "references.bib")


STRIP_EXTS = {e.lower() for e in ALN_EXTS | TREE_EXTS} | {".trim", ".trimmed", ".clean", ".filtered", ".msa"}


def gene_id(path: Path, suffix=None) -> str:
    """Remove the given suffix, or else known extensions from the end, keeping internal dots."""
    name = path.name
    if suffix and name.endswith(suffix) and len(name) > len(suffix):
        return name[: -len(suffix)]
    while True:
        stem, dot, ext = name.rpartition(".")
        if dot and stem and ("." + ext.lower()) in STRIP_EXTS:
            name = stem
        else:
            return name


def collect(directory: Path, exts: set, kind: str, suffix=None) -> dict:
    if not directory.is_dir():
        sys.exit(f"Error: {kind} directory '{directory}' not found")
    files = {}
    for p in sorted(directory.iterdir()):
        ok = p.name.endswith(suffix) if suffix else p.suffix.lower() in exts
        if p.is_file() and ok:
            gid = gene_id(p, suffix)
            if gid in files:
                flag = "--aln-suffix" if kind == "alignment" else "--tree-suffix"
                sys.exit(f"Error: two {kind} files map to gene ID '{gid}': {files[gid].name}, {p.name}. "
                         f"Use {flag} to select one (e.g., {flag} .treefile)")
            files[gid] = p
    return files


def pk(phykit: str, *args) -> dict:
    env = dict(os.environ, PHYKIT_THREADS="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    res = subprocess.run([phykit, *map(str, args), "--json"], capture_output=True, text=True, env=env)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip().splitlines()[-1] if res.stderr.strip() else f"exit {res.returncode}")
    out = res.stdout
    start = out.find("{")  # PhyKIT may print warnings before the JSON object
    if start < 0:
        raise RuntimeError("no JSON in PhyKIT output: " + " ".join(out.split())[:120])
    return json.loads(out[start:])


def run_gene(phykit: str, gid: str, aln: Path, tree: Path, species_tree):
    row, errors, spurious = {"gene": gid}, [], []

    def attempt(name, fn):
        try:
            fn()
        except Exception as e:  # keep going; record the failure
            errors.append(f"{name}: {e}")

    def _aln():
        d = pk(phykit, "pis", aln)
        row["alignment_length"] = d["alignment_length"]
        row["parsimony_informative_sites"] = d["parsimony_informative_sites"]
        row["parsimony_informative_sites_pct"] = d["percent_parsimony_informative_sites"]
        d = pk(phykit, "vs", aln)
        row["variable_sites"] = d["variable_sites"]
        row["variable_sites_pct"] = d["percent_variable_sites"]

    def _toverr():
        d = pk(phykit, "toverr", "-a", aln, "-t", tree)
        row["rcv"], row["treeness"], row["treeness_over_rcv"] = d["rcv"], d["treeness"], d["treeness_over_rcv"]

    def _sat():
        row["saturation"] = pk(phykit, "sat", "-a", aln, "-t", tree)["summary"]["slope"]

    def _pi():
        row["mean_pairwise_identity"] = pk(phykit, "pi", aln)["summary"]["mean"]

    def _dvmc():
        row["dvmc"] = pk(phykit, "dvmc", tree)["dvmc"]

    def _evo():
        row["evolutionary_rate"] = pk(phykit, "evo_rate", tree)["evolutionary_rate"]

    def _bss():
        summ = pk(phykit, "bss", tree)["summary"]
        if not summ:
            raise RuntimeError("gene tree has no branch support values")
        row["mean_bipartition_support"] = summ["mean"]

    def _lbs():
        d = pk(phykit, "lbs", tree, "-v")["rows"]
        scores = [r["lb_score"] for r in d]
        row["lb_score_sd"] = float(np.std(scores, ddof=1)) if len(scores) > 1 else np.nan
        top = max(d, key=lambda r: r["lb_score"])
        row["max_lb_score"], row["max_lb_taxon"] = top["lb_score"], top["taxon"]

    def _ss():
        d = pk(phykit, "ss", tree)
        hits = d.get("spurious_sequences") or []
        row["n_spurious_sequences"] = len(hits)
        for h in hits:
            spurious.append({"gene": gid, "taxon": h["taxon"], "branch_length": h["branch_length"],
                             "threshold": h["threshold"], "median_branch_length": h["median"]})

    def _rf():
        row["normalized_rf"] = pk(phykit, "rf", tree, species_tree)["normalized_rf"]

    for name, fn in [("pis/vs", _aln), ("toverr", _toverr), ("sat", _sat), ("pi", _pi), ("dvmc", _dvmc),
                     ("evo_rate", _evo), ("bss", _bss), ("lbs", _lbs), ("ss", _ss)]:
        attempt(name, fn)
    if species_tree:
        attempt("rf", _rf)
    return row, errors, spurious


def tukey_flags(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col, (label, direction) in METRICS.items():
        if col not in df or df[col].notna().sum() < 4:
            continue
        x = df[col]
        q1, q3 = x.quantile([0.25, 0.75])
        lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        if direction in ("high", "none"):
            for g, v in x[x < lo].items():
                rows.append({"gene": df.loc[g, "gene"], "metric": col, "value": v, "fence": lo,
                             "reason": "unusually low" + (" (worse)" if direction == "high" else "")})
        if direction in ("low", "none"):
            for g, v in x[x > hi].items():
                rows.append({"gene": df.loc[g, "gene"], "metric": col, "value": v, "fence": hi,
                             "reason": "unusually high" + (" (worse)" if direction == "low" else "")})
    return pd.DataFrame(rows, columns=["gene", "metric", "value", "fence", "reason"])


def write_subsets(df: pd.DataFrame, outdir: Path, fraction: float) -> list:
    sub = outdir / "subsets"
    sub.mkdir(exist_ok=True)
    pct = int(round(fraction * 100))
    written = []
    for col, (_, direction) in METRICS.items():
        if direction == "none" or col not in df or df[col].notna().sum() == 0:
            continue
        d = df[["gene", col]].dropna().sort_values(col, ascending=(direction == "low"))
        keep = d.head(max(1, int(np.ceil(len(d) * fraction))))
        path = sub / f"top{pct}pct_{col}.txt"
        path.write_text("\n".join(keep["gene"]) + "\n")
        written.append(path)
    return written


def make_figure(df: pd.DataFrame, flags: pd.DataFrame, out_base: Path, palette: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, to_rgba
    try:
        from pypubfigs import friendly_pal, theme_simple
        theme_simple(base_size=7)
        pal = friendly_pal(palette)
    except ImportError:
        # identical hex codes to the ggpubfigs/pypubfigs "contrast_three" palette
        sys.stderr.write("Warning: pypubfigs not installed; using the ggpubfigs contrast_three hex codes.\n"
                         "Install with: pip install pypubfigs\n")
        pal = ["#004488", "#BB5566", "#DDAA33"]
    if len(pal) < 2:
        sys.exit("Error: --palette must have at least two colors")
    plt.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "none", "font.size": 7,
                         "axes.titlesize": 7, "axes.labelsize": 7, "xtick.labelsize": 6, "ytick.labelsize": 6,
                         "axes.linewidth": 0.6, "xtick.major.width": 0.6, "xtick.major.size": 2.5,
                         "ytick.major.width": 0.6, "ytick.major.size": 2.5})
    base_col, flag_col = pal[0], pal[1]
    arrows = {"high": "higher is better →", "low": "← lower is better", "none": ""}

    # metrics with no variation (e.g., nRF = 0 for every gene) carry no information; skip them
    cols = [c for c in METRICS if c in df and df[c].nunique(dropna=True) > 1]
    ncol = 4
    nrow = int(np.ceil(len(cols) / ncol))
    mm = 1 / 25.4
    fig = plt.figure(figsize=(180 * mm, (30 * nrow + 90) * mm))
    gs = fig.add_gridspec(2, 1, height_ratios=[30 * nrow, 90], hspace=0.32)
    gsa = gs[0].subgridspec(nrow, ncol, hspace=1.05, wspace=0.35)
    rng = np.random.default_rng(0)

    flagged = {(r.gene, r.metric) for r in flags.itertuples()}
    for i, col in enumerate(cols):
        ax = fig.add_subplot(gsa[i // ncol, i % ncol])
        label, direction = METRICS[col]
        d = df[["gene", col]].dropna()
        ax.boxplot(d[col], vert=False, widths=0.5, showfliers=False, patch_artist=True,
                   boxprops=dict(facecolor=to_rgba(base_col, 0.18), edgecolor="0.3", linewidth=0.6),
                   medianprops=dict(color="0.1", linewidth=0.9), whiskerprops=dict(color="0.3", linewidth=0.6),
                   capprops=dict(color="0.3", linewidth=0.6))
        is_flag = np.array([(g, col) in flagged for g in d["gene"]])
        n = len(d)
        # scale marks to the number of genes so dense matrices stay readable
        size, alpha = (8, 0.75) if n <= 50 else (4, 0.45) if n <= 300 else (2, 0.3)
        y = 1 + rng.uniform(-0.18, 0.18, n)
        ax.scatter(d[col][~is_flag], y[~is_flag], s=size, color=base_col, alpha=alpha, linewidths=0)
        ax.scatter(d[col][is_flag], y[is_flag], s=size * 2, color=flag_col, alpha=0.9, linewidths=0, zorder=3)
        if is_flag.any():
            ax.text(1.0, 1.02, f"{int(is_flag.sum())} flagged", transform=ax.transAxes, ha="right", va="bottom",
                    fontsize=5, color=flag_col)
        if is_flag.any() and n <= 50:
            # small matrices: label the two most extreme flagged genes (panel C names them for large matrices)
            med, (lo, hi) = d[col].median(), (d[col].min(), d[col].max())
            fl = d[is_flag].assign(ypos=y[is_flag], dist=(d[col][is_flag] - med).abs())
            for k, r in enumerate(fl.sort_values("dist", ascending=False).head(2).itertuples()):
                v = getattr(r, col)
                ha = "right" if hi > lo and (v - lo) / (hi - lo) > 0.5 else "left"
                ax.annotate(r.gene, (v, r.ypos), xytext=(0, 6 if k == 0 else -8), textcoords="offset points",
                            fontsize=5, ha=ha, va="center", color=flag_col)
        ax.set_yticks([])
        ax.set_ylim(0.55, 1.5)
        ax.set_xlabel(label, labelpad=2)
        if arrows[direction]:
            ax.text(0.0, 1.02, arrows[direction], transform=ax.transAxes, ha="left", va="bottom",
                    fontsize=5.5, color="0.4")
        for s in ("left", "right", "top"):
            ax.spines[s].set_visible(False)
        if i == 0:
            ax.text(-0.18, 1.45, "A", transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")

    # Panel B: Spearman correlation among metrics (lower triangle)
    gsb = gs[1].subgridspec(1, 2, width_ratios=[0.64, 0.36], wspace=0.55)
    axb = fig.add_subplot(gsb[0, 0])
    corr = df[cols].corr(method="spearman").values
    labels = [METRICS[c][0] for c in cols]
    # lower triangle without the diagonal: rows 1..n-1, columns 0..n-2
    sub = corr[1:, :-1]
    shown = np.where(np.triu(np.ones_like(sub, dtype=bool), k=1), np.nan, sub)
    cmap = LinearSegmentedColormap.from_list("div", [pal[0], "#FFFFFF", pal[1]])
    im = axb.imshow(shown, cmap=cmap, vmin=-1, vmax=1)
    axb.set_xticks(range(len(cols) - 1))
    axb.set_xticklabels(labels[:-1], rotation=45, ha="right", fontsize=5.5)
    axb.set_yticks(range(len(cols) - 1))
    axb.set_yticklabels(labels[1:], fontsize=5.5)
    for r in range(shown.shape[0]):
        for c in range(shown.shape[1]):
            if not np.isnan(shown[r, c]):
                v = shown[r, c]
                axb.text(c, r, f"{v:.2f}", ha="center", va="center", fontsize=4.5,
                         color="white" if abs(v) > 0.6 else "0.15")
    for s in axb.spines.values():
        s.set_visible(False)
    axb.tick_params(length=0)
    cb = fig.colorbar(im, ax=axb, fraction=0.035, pad=0.02)
    cb.set_label("Spearman's ρ", fontsize=6)
    cb.ax.tick_params(labelsize=5)
    axb.text(-0.45, 1.02, "B", transform=axb.transAxes, fontsize=10, fontweight="bold", va="bottom")

    # Panel C: genes flagged in the most metrics
    axc = fig.add_subplot(gsb[0, 1])
    counts = flags[flags["metric"].isin(cols)]["gene"].value_counts().head(15) if len(flags) else pd.Series(dtype=int)
    if len(counts):
        counts = counts.iloc[::-1]
        axc.barh(range(len(counts)), counts.values, color=[flag_col if v >= 3 else base_col for v in counts.values],
                 height=0.65)
        axc.set_yticks(range(len(counts)))
        axc.set_yticklabels(counts.index, fontsize=5.5)
        axc.set_xlabel("Metrics flagging gene as outlier")
        axc.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
        axc.axvline(3, color="0.5", linewidth=0.6, linestyle="--")
    else:
        axc.text(0.5, 0.5, "No outlier genes", ha="center", va="center", transform=axc.transAxes)
        axc.set_xticks([]); axc.set_yticks([])
    for s in ("right", "top"):
        axc.spines[s].set_visible(False)
    axc.text(-0.45, 1.02, "C", transform=axc.transAxes, fontsize=10, fontweight="bold", va="bottom")

    fig.savefig(out_base.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
    fig.savefig(out_base.with_suffix(".png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return [c for c in METRICS if c in df and c not in cols]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-a", "--alignments", required=True, type=Path, help="directory of trimmed gene alignments")
    ap.add_argument("-t", "--trees", required=True, type=Path, help="directory of gene trees (with support values)")
    ap.add_argument("-s", "--species-tree", type=Path, help="species tree for nRF distances (optional)")
    ap.add_argument("-o", "--outdir", type=Path, default=Path("genewise_diagnostics"))
    ap.add_argument("-p", "--threads", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("-f", "--fraction", type=float, default=0.5, help="fraction of genes kept in each subset (default 0.5)")
    ap.add_argument("--aln-suffix", help="only use alignment files ending with this (e.g., .clipkit)")
    ap.add_argument("--tree-suffix", help="only use tree files ending with this (e.g., .treefile)")
    ap.add_argument("--palette", default="contrast_three", help="pypubfigs palette (color 1 = genes, color 2 = flagged)")
    ap.add_argument("--phykit", default=shutil.which("phykit") or "phykit", help="path to the phykit executable")
    ap.add_argument("--no-figure", action="store_true")
    args = ap.parse_args()

    if not shutil.which(args.phykit) and not Path(args.phykit).exists():
        sys.exit("Error: phykit not found. Install with: pip install phykit")
    palettes = ["contrast_three", "zesty_four", "retro_four", "ibm_five", "nickel_five", "bright_seven",
                "vibrant_seven", "ito_seven", "wong_eight", "tol_eight", "viridis_eight", "cividis_eight",
                "muted_nine", "tableau_ten", "glasbey_twelve"]
    if args.palette not in palettes:
        sys.exit(f"Error: --palette must be a ggpubfigs/pypubfigs palette: {', '.join(palettes)}")
    if not 0 < args.fraction <= 1:
        sys.exit("Error: --fraction must be in (0, 1]")

    alns = collect(args.alignments, ALN_EXTS, "alignment", args.aln_suffix)
    trees = collect(args.trees, TREE_EXTS, "tree", args.tree_suffix)
    shared = sorted(set(alns) & set(trees))
    only_a, only_t = sorted(set(alns) - set(trees)), sorted(set(trees) - set(alns))
    if not shared:
        sys.exit("Error: no gene IDs are shared between the alignment and tree directories")
    if only_a or only_t:
        sys.stderr.write(f"Warning: {len(only_a)} alignments without trees and {len(only_t)} trees without "
                         f"alignments were skipped (see unmatched_files.txt)\n")
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir / "unmatched_files.txt").write_text(
        "".join(f"alignment_only\t{g}\n" for g in only_a) + "".join(f"tree_only\t{g}\n" for g in only_t))

    rows, errs, spur = [], [], []
    with ThreadPoolExecutor(max_workers=args.threads) as ex:
        futs = {ex.submit(run_gene, args.phykit, g, alns[g], trees[g], args.species_tree): g for g in shared}
        for n, fut in enumerate(as_completed(futs), 1):
            row, e, s = fut.result()
            rows.append(row)
            errs += [f"{row['gene']}\t{x}" for x in e]
            spur += s
            if n % 50 == 0 or n == len(shared):
                sys.stderr.write(f"\r{n}/{len(shared)} genes processed")
    sys.stderr.write("\n")

    df = pd.DataFrame(rows).sort_values("gene").reset_index(drop=True)
    df.to_csv(args.outdir / "genewise_metrics.tsv", sep="\t", index=False, float_format="%.6g")
    flags = tukey_flags(df)
    flags.to_csv(args.outdir / "flagged_genes.tsv", sep="\t", index=False, float_format="%.6g")
    pd.DataFrame(spur, columns=["gene", "taxon", "branch_length", "threshold", "median_branch_length"]).to_csv(
        args.outdir / "spurious_sequences.tsv", sep="\t", index=False)
    (args.outdir / "errors.txt").write_text("\n".join(errs) + ("\n" if errs else ""))
    subsets = write_subsets(df, args.outdir, args.fraction)
    skipped = []
    if not args.no_figure:
        skipped = make_figure(df, flags, args.outdir / "genewise_diagnostics", args.palette)

    version = subprocess.run([args.phykit, "--version"], capture_output=True, text=True).stdout
    version = next((l.split(":", 1)[1].strip() for l in version.splitlines() if l.startswith("Version")), "unknown")
    try:
        if tuple(int(x) for x in version.split(".")[:2]) < (2, 9):
            sys.stderr.write(f"Warning: PhyKIT {version} is older than 2.9. Upgrade with: pip install -U phykit "
                             "(PhyKIT >= 2.9 requires Python >= 3.12)\n")
    except ValueError:
        pass
    write_citations(df, args.outdir, not args.no_figure, version, len(df), args.fraction, bool(args.species_tree))
    n_flag_genes = flags["gene"].nunique() if len(flags) else 0
    summary = [
        f"PhyKIT version: {version}",
        f"Genes analyzed: {len(df)}",
        f"Genes flagged as outliers in >=1 metric: {n_flag_genes}",
        f"Genes flagged in >=3 metrics: {int((flags['gene'].value_counts() >= 3).sum()) if len(flags) else 0}",
        f"Putatively spurious sequences: {len(spur)} in {len({s['gene'] for s in spur})} genes",
        f"Commands that failed: {len(errs)} (see errors.txt)",
        "Citations: citations.txt and references.bib; draft methods text: methods_draft.txt",
        f"Subsets written: {len(subsets)} (top {int(round(args.fraction * 100))}% per metric)",
        f"Metrics omitted from figure (no variation): {', '.join(skipped) if skipped else 'none'}",
        "",
        "Median per metric:",
    ] + [f"  {METRICS[c][0]}: {df[c].median():.4g}" for c in METRICS if c in df and df[c].notna().any()]
    (args.outdir / "summary.txt").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
