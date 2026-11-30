#!/usr/bin/env python3
"""Screen putatively single-copy orthologs for spurious sequences with PhyKIT.

Every sequence (one gene x one taxon) is tested with independent lines of
evidence, and sequences supported by several lines are put on a removal list:

  long_branch   PhyKIT spurious_sequence: terminal branch >= 20x the median
                terminal branch (median-factor), or an outlier in the
                tree-diameter-impact test calibrated across all gene trees
                (TreeShrink-like), after Benjamini-Hochberg correction
  divergent     PhyKIT alignment_outlier_taxa: unusual composition or mean
                distance to the other sequences
  length        sequence much shorter or longer than the gene's median, or
                PhyKIT alignment_outlier_taxa gap/occupancy outlier
  local         PhyKIT alignment_outlier_regions (TAPER-inspired): a local
                stretch of non-homologous or misaligned residues
  paralogy      taxon present more than once in the alignment, or a taxon
                that breaks an expected clade on a well-supported branch
                (hidden paralogy; requires --clades)

Usage:
  ortholog_screening.py -a ALIGNMENT_DIR [-t TREE_DIR] [-c CLADES] [-o OUTDIR]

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
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ALN_EXTS = {".fa", ".fas", ".fasta", ".faa", ".fna", ".aln", ".mafft", ".clipkit", ".phy", ".phylip"}
TREE_EXTS = {".tre", ".tree", ".treefile", ".nwk", ".newick", ".contree"}
STRIP_EXTS = ALN_EXTS | TREE_EXTS | {".trim", ".trimmed", ".clean", ".filtered", ".msa"}
GAP_CHARS = set("-?.Xx*Nn")

CATEGORIES = {  # column -> label used in tables and the figure
    "long_branch": "Long branch",
    "divergent": "Divergent sequence",
    "length": "Length/occupancy",
    "local": "Local non-homology",
    "paralogy": "Paralogy",
}
AOT_LENGTH = {"gap_rate", "occupancy"}
# Not counted as evidence (still written to raw/outlier_taxa.tsv):
#  rcvt            count based, so it rises with sequence length as well as composition and
#                  double counts the length line; composition_distance covers composition.
#                  (PhyKIT 2.9.3 also reported it on the wrong scale; fixed in 2.10.1.)
#  entropy_burden  high when a partial sequence covers mostly variable sites; it tracks coverage,
#                  not orthology, and double counts the length line on real data
AOT_IGNORED = {"rcvt", "entropy_burden"}

PALETTES = ["contrast_three", "zesty_four", "retro_four", "ibm_five", "nickel_five", "bright_seven",
            "vibrant_seven", "ito_seven", "wong_eight", "tol_eight", "viridis_eight", "cividis_eight",
            "muted_nine", "tableau_ten", "glasbey_twelve"]

# ---- citations (all verified against DOI records) -----------------------------
REFS = {
    "phykit": ("Steenwyk JL, Buida TJ, Labella AL, Li Y, Shen X-X, Rokas A. 2021. PhyKIT: a broadly applicable "
               "UNIX shell toolkit for processing and analyzing phylogenomic data. Bioinformatics 37(16):2325-2331. "
               "https://doi.org/10.1093/bioinformatics/btab096"),
    "shen2018": ("Shen X-X, Opulente DA, Kominek J, Zhou X, Steenwyk JL, et al. 2018. Tempo and mode of genome "
                 "evolution in the budding yeast subphylum. Cell 175(6):1533-1545. "
                 "https://doi.org/10.1016/j.cell.2018.10.023"),
    "treeshrink": ("Mai U, Mirarab S. 2018. TreeShrink: fast and accurate detection of outlier long branches in "
                   "collections of phylogenetic trees. BMC Genomics 19(S5). "
                   "https://doi.org/10.1186/s12864-018-4620-2"),
    "bh1995": ("Benjamini Y, Hochberg Y. 1995. Controlling the false discovery rate: a practical and powerful "
               "approach to multiple testing. Journal of the Royal Statistical Society Series B 57(1):289-300. "
               "https://doi.org/10.1111/j.2517-6161.1995.tb02031.x"),
    "taper": ("Zhang C, Zhao Y, Braun EL, Mirarab S. 2021. TAPER: pinpointing errors in multiple sequence "
              "alignments despite varying rates of evolution. Methods in Ecology and Evolution 12(11):2145-2158. "
              "https://doi.org/10.1111/2041-210X.13696"),
    "siuting2019": ("Siu-Ting K, Torres-Sanchez M, San Mauro D, Wilcockson D, Wilkinson M, Pisani D, O'Connell MJ, "
                    "Creevey CJ. 2019. Inadvertent paralog inclusion drives artifactual topologies and timetree "
                    "estimates in phylogenomics. Molecular Biology and Evolution 36(6):1344-1356. "
                    "https://doi.org/10.1093/molbev/msz067"),
    "ggpubfigs": ("Steenwyk JL, Rokas A. 2021. ggpubfigs: colorblind-friendly color palettes and ggplot2 graphic "
                  "system extensions for publication-quality scientific figures. Microbiology Resource Announcements "
                  "10(44):e00871-21. https://doi.org/10.1128/MRA.00871-21"),
    "matplotlib": ("Hunter JD. 2007. Matplotlib: a 2D graphics environment. Computing in Science & Engineering "
                   "9(3):90-95. https://doi.org/10.1109/MCSE.2007.55"),
}


# ---- input handling ------------------------------------------------------------
def gene_id(path: Path, suffix=None) -> str:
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


def read_fasta(path: Path) -> list:
    """Return [(id, sequence)] in file order; duplicate IDs are kept."""
    records, name, chunks = [], None, []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if line.startswith(">"):
                if name is not None:
                    records.append((name, "".join(chunks)))
                name, chunks = line[1:].split()[0] if line[1:].split() else "", []
            elif line:
                chunks.append(line)
    if name is not None:
        records.append((name, "".join(chunks)))
    if not records:
        raise ValueError("no FASTA records (alignments must be FASTA)")
    return records


def read_clades(path: Path) -> list:
    clades = []
    for line in path.read_text().splitlines():
        taxa = line.split()
        if line.strip().startswith("#") or len(taxa) < 2:
            continue
        clades.append(frozenset(taxa))
    if not clades:
        sys.exit(f"Error: no clades with two or more taxa in {path}")
    return clades


# ---- PhyKIT --------------------------------------------------------------------
def pk(phykit: str, *args) -> dict:
    env = dict(os.environ, PHYKIT_THREADS="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    res = subprocess.run([phykit, *map(str, args), "--json"], capture_output=True, text=True, env=env)
    if res.returncode != 0:
        msg = (res.stderr.strip() or res.stdout.strip()).splitlines()
        raise RuntimeError(msg[-1] if msg else f"exit {res.returncode}")
    out = res.stdout
    start = out.find("{")  # PhyKIT may print warnings before the JSON object
    if start < 0:
        raise RuntimeError("no JSON in PhyKIT output: " + " ".join(out.split())[:120])
    return json.loads(out[start:])


# ---- trees ---------------------------------------------------------------------
def parse_tree(path: Path):
    """Return (tips, terminal_lengths, splits) with splits = [(frozenset_of_tips, support_or_None)]."""
    try:
        from Bio import Phylo
    except ImportError:
        sys.exit("Error: Biopython is required for tree checks. Install with: pip install biopython")
    tree = Phylo.read(StringIO(path.read_text()), "newick")
    tips = frozenset(t.name for t in tree.get_terminals())
    lengths = {t.name: t.branch_length for t in tree.get_terminals() if t.branch_length is not None}
    splits = []
    for clade in tree.find_clades(order="postorder"):
        if clade.is_terminal() or clade is tree.root:
            continue
        side = frozenset(t.name for t in clade.get_terminals())
        if len(side) < 2 or len(tips) - len(side) < 2:
            continue
        sup = clade.confidence
        if sup is None and clade.name:  # IQ-TREE "SH-aLRT/UFBoot" labels: use the last value
            try:
                sup = float(str(clade.name).split("/")[-1])
            except ValueError:
                sup = None
        splits.append((side, sup))
    return tips, lengths, splits


def clade_conflicts(clade: frozenset, tips: frozenset, splits: list, drop=frozenset()) -> list:
    """Supported splits incompatible with `clade`, after removing taxa in `drop`."""
    t = tips - drop
    c = clade & t
    if len(c) < 2 or len(t - c) < 2:
        return []
    bad = []
    for side, sup in splits:
        s = side - drop
        if len(s) < 2 or len(t - s) < 2:
            continue
        if (s & c) and (s - c) and (c - s) and (t - s - c):
            bad.append((side, sup))
    return bad


def check_clades(clades, tips, splits, min_support):
    """Return per-clade results with the taxa whose removal resolves every supported conflict."""
    supported = [(s, v) for s, v in splits if v is None or v >= min_support]
    out = []
    for clade in clades:
        present = clade & tips
        if len(present) < 2 or len(tips - present) < 2:
            continue
        conf = clade_conflicts(clade, tips, supported)
        if not conf:
            continue
        culprits = sorted(x for x in tips if not clade_conflicts(clade, tips, supported, frozenset([x])))
        out.append({"clade": " ".join(sorted(present)), "conflicting_splits": len(conf),
                    "max_conflict_support": max((v for _, v in conf if v is not None), default=None),
                    "culprits": culprits})
    return out


# ---- per-gene work -------------------------------------------------------------
def screen_gene(phykit, gid, aln, tree, clades, taxon_of, args):
    ev = defaultdict(lambda: defaultdict(list))   # seq_id -> category -> [detail strings]
    rows = defaultdict(list)                      # table name -> rows
    gene_notes, errors = [], []
    records = read_fasta(aln)
    ids = [r[0] for r in records]
    counts = Counter(ids)
    taxa_counts = Counter(taxon_of(i) for i in ids)
    dup_ids = {i for i, n in counts.items() if n > 1}
    dup_taxa = {t for t, n in taxa_counts.items() if n > 1}

    # paralogy: duplicated taxa within one alignment
    for sid in sorted(set(ids)):
        tx = taxon_of(sid)
        if tx in dup_taxa:
            ev[sid]["paralogy"].append(f"taxon {tx} occurs {taxa_counts[tx]} times")
            rows["duplicates"].append({"gene": gid, "sequence": sid, "taxon": tx, "copies": taxa_counts[tx]})
    if dup_taxa:
        gene_notes.append(f"multi-copy taxa: {', '.join(sorted(dup_taxa))}")

    # length relative to the gene median (ungapped residues)
    ungapped = {}
    for sid, seq in records:
        ungapped[sid] = max(ungapped.get(sid, 0), sum(ch not in GAP_CHARS for ch in seq))
    med = float(np.median(list(ungapped.values())))
    for sid, n in ungapped.items():
        ratio = n / med if med > 0 else np.nan
        rows["lengths"].append({"gene": gid, "sequence": sid, "ungapped_length": n, "gene_median": med,
                                "ratio": round(ratio, 4)})
        if ratio < args.short:
            ev[sid]["length"].append(f"{ratio:.2f}x median length (short)")
        elif ratio > args.long:
            ev[sid]["length"].append(f"{ratio:.2f}x median length (long)")

    # PhyKIT alignment-based checks are ambiguous when IDs repeat
    if dup_ids:
        errors.append("alignment_outlier_taxa/alignment_outlier_regions skipped: duplicate sequence IDs")
    else:
        try:
            z = args.aot_z
            d = pk(phykit, "alignment_outlier_taxa", aln, "--gap-z", z, "--composition-z", z,
                   "--distance-z", z, "--entropy-z", z, "--occupancy-z", z)
            # an "outlier" shared by most taxa is not an outlier (PhyKIT's zero-MAD fallback can do this)
            n_flag = Counter(reason["feature"] for r in d.get("outliers", []) for reason in r.get("reasons", []))
            majority = {f for f, k in n_flag.items() if k > len(set(ids)) / 2}
            if majority:
                errors.append(f"alignment_outlier_taxa: ignored {', '.join(sorted(majority))} "
                              "(flagged in most taxa)")
            for r in d.get("outliers", []):
                for reason in r.get("reasons", []):
                    f = reason["feature"]
                    short = ungapped.get(r["taxon"], 0) < args.short * med
                    # composition from few residues is noise, and would double count the length line
                    noisy_comp = f == "composition_distance" and (
                        short or any(x["feature"] in AOT_LENGTH for x in r.get("reasons", [])))
                    counted = f not in AOT_IGNORED and f not in majority and not noisy_comp
                    rows["outlier_taxa"].append({"gene": gid, "sequence": r["taxon"], "feature": f,
                                                 "value": reason["value"], "threshold": reason["threshold"],
                                                 "direction": reason.get("direction", ""), "counted": counted})
                    if not counted:
                        continue
                    cat = "length" if f in AOT_LENGTH else "divergent"
                    ev[r["taxon"]][cat].append(f"{f}={reason['value']:.4g} (threshold {reason['threshold']:.4g})")
        except Exception as e:
            errors.append(f"alignment_outlier_taxa: {e}")
        try:
            argv = ["alignment_outlier_regions", aln, "--cutoff", args.region_cutoff]
            if args.mask_dir:
                argv += ["--mask-output", args.mask_dir / f"{gid}.masked.fa"]
            d = pk(phykit, *argv)
            per_seq = defaultdict(int)
            for r in d.get("regions", []):
                per_seq[r["taxon"]] += r["length"]
                rows["outlier_regions"].append({"gene": gid, "sequence": r["taxon"], "start": r["alignment_start"],
                                                "end": r["alignment_end"], "length": r["length"],
                                                "mean_score": r["mean_divergence_score"],
                                                "max_score": r["max_divergence_score"]})
            for sid, n in per_seq.items():
                frac = n / ungapped.get(sid, n) if ungapped.get(sid) else 1.0
                if n >= args.min_region and frac >= args.min_region_frac:
                    ev[sid]["local"].append(f"{n} residues in outlier regions ({frac:.1%} of sequence)")
        except Exception as e:
            errors.append(f"alignment_outlier_regions: {e}")

    # tree-based checks
    if tree is not None:
        try:
            tips, lengths, splits = parse_tree(tree)
            missing = set(ids) - tips
            if missing:
                errors.append(f"{len(missing)} alignment sequences are not tips in the tree")
            med_t = float(np.median(list(lengths.values()))) if lengths else np.nan
            for sid, bl in lengths.items():
                rows["branches"].append({"gene": gid, "sequence": sid, "terminal_branch_length": bl,
                                         "median_terminal_branch_length": med_t,
                                         "ratio": bl / med_t if med_t > 0 else np.nan})
            d = pk(phykit, "spurious_sequence", tree, "-f", args.factor)
            for h in d.get("spurious_sequences") or []:
                ev[h["taxon"]]["long_branch"].append(
                    f"terminal branch {h['branch_length']:.4g} >= {args.factor:g}x median ({h['median']:.4g})")
                rows["long_branches"].append({"gene": gid, "sequence": h["taxon"], "branch_length": h["branch_length"],
                                              "threshold": h["threshold"], "median": h["median"]})
            if clades:
                if taxon_of is not IDENTITY:
                    by_taxon = defaultdict(set)
                    for t in tips:
                        by_taxon[taxon_of(t)].add(t)
                    to_tip = lambda cl: frozenset(t for x in cl for t in by_taxon.get(x, ()))
                    gclades = [to_tip(c) for c in clades]
                else:
                    gclades = clades
                for res in check_clades(gclades, tips, splits, args.min_support):
                    rows["clade_conflicts"].append({"gene": gid, **{k: (" ".join(v) if isinstance(v, list) else v)
                                                                     for k, v in res.items()}})
                    if 0 < len(res["culprits"]) <= args.max_culprits:
                        for sid in res["culprits"]:
                            ev[sid]["paralogy"].append(f"breaks expected clade [{res['clade']}]")
                    else:
                        gene_notes.append(f"expected clade [{res['clade']}] broken; no single taxon explains it")
        except Exception as e:
            errors.append(f"tree checks: {e}")
    return gid, ev, rows, gene_notes, errors


IDENTITY = lambda x: x  # noqa: E731


def bh(p):
    p = np.asarray(p, dtype=float)
    n = len(p)
    if n == 0:
        return p
    order = np.argsort(p)
    q = p[order] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1)
    return out


def diameter_impact(phykit, trees: dict, per_species: bool, alpha: float, tmpdir: Path):
    """Run diameter-impact across all trees and return rows with BH-adjusted q-values."""
    # Link each tree under a numbered name next to the list, so PhyKIT never
    # sees (or reports) the user's directory names and duplicate basenames
    # cannot collide. Map back by file name, which works whether PhyKIT reports
    # the list entry as written (newer) or the resolved path (2.9.3).
    lst = tmpdir / "trees.txt"
    order = sorted(trees)
    back = {}
    for i, g in enumerate(order):
        link = tmpdir / f"tree_{i}.tre"
        try:
            os.symlink(trees[g].resolve(), link)
        except OSError:
            shutil.copyfile(trees[g], link)
        back[link.name] = g
    lst.write_text("".join(f"{name}\n" for name in back))
    argv = ["spurious_sequence", lst, "--method", "diameter-impact", "--tree-list", "--alpha", "0.999999"]
    if per_species:
        argv.append("--per-species")
    d = pk(phykit, *argv)
    rows = [{"gene": back.get(Path(r["tree"]).name, Path(r["tree"]).name), "sequence": r["taxon"],
             "signature": r["signature"], "p_value": r["p_value"], "removal_rank": r["removal_rank"],
             "terminal_branch_length": r["terminal_branch_length"],
             "diameter_before": r["diameter_before"], "diameter_after": r["diameter_after"]}
            for r in d.get("rows", [])]
    df = pd.DataFrame(rows, columns=["gene", "sequence", "signature", "p_value", "removal_rank",
                                     "terminal_branch_length", "diameter_before", "diameter_after"])
    df["q_value"] = bh(df["p_value"].values) if len(df) else []
    df["significant"] = df["q_value"] <= alpha
    return df


# ---- outputs -------------------------------------------------------------------
def write_citations(outdir, version, n_genes, has_trees, has_clades, figure, args, n_removed, cleaned):
    keys = ["phykit"]
    if has_trees:
        keys += ["shen2018", "treeshrink", "bh1995"]
    keys += ["taper"]
    if has_clades:
        keys += ["siuting2019"]
    if figure:
        keys += ["ggpubfigs", "matplotlib"]
    (outdir / "citations.txt").write_text(
        "Citations for this analysis (cite all that apply):\n\n" + "".join(f"- {REFS[k]}\n" for k in keys))
    parts = [f"To identify putatively spurious orthologs, every sequence in {n_genes} gene alignments was "
             f"screened using PhyKIT v{version} (Steenwyk et al. 2021)."]
    if has_trees:
        parts.append(f"Sequences with long terminal branches were identified as those with a terminal branch at least "
                     f"{args.factor:g} times the median terminal branch length of the gene tree (Shen et al. 2018) "
                     "and with a tree-diameter-impact test calibrated across all gene trees"
                     + (" separately for each taxon" if args.per_species else "") +
                     ", similar to TreeShrink (Mai and Mirarab 2018), retaining sequences with a Benjamini-Hochberg "
                     f"adjusted q-value of {args.alpha:g} or less (Benjamini and Hochberg 1995).")
    parts.append("Sequences with unusual composition or high mean distance to the other sequences in the alignment "
                 f"were identified using the alignment_outlier_taxa function with a robust z-score threshold of {args.aot_z:g}, "
                 "and localized stretches of "
                 "non-homologous or misaligned residues were identified using the alignment_outlier_regions "
                 f"function with a cutoff of {args.region_cutoff:g}, which follows the approach of TAPER "
                 f"(Zhang et al. 2021); sequences with at least {args.min_region_frac:.0%} of their residues in such "
                 "regions were considered locally non-homologous.")
    parts.append(f"Sequences shorter than {args.short:g} times or longer than {args.long:g} times the median ungapped "
                 "length of their alignment were considered incomplete or extended, and taxa represented by more "
                 "than one sequence in an alignment were considered evidence of paralogy.")
    if has_clades:
        parts.append(f"Hidden paralogy was assessed by testing whether expected clades were contradicted by gene-tree "
                     f"branches with ultrafast bootstrap support of {args.min_support:g} or greater (Siu-Ting et al. "
                     "2019); the taxa whose removal resolved every supported conflict were considered putative "
                     "paralogs.")
    parts.append(f"Sequences supported by at least {args.min_evidence} independent lines of evidence (long branch, "
                 "divergent sequence, length or occupancy, local non-homology, and paralogy) were considered "
                 "putatively spurious" + ("" if args.paralogy_not_decisive else
                 ", as were sequences with evidence of paralogy alone, because a single-copy ortholog should "
                 "neither occur twice in one taxon nor contradict a well-supported expected clade") +
                 f"; {n_removed} sequences met these criteria"
                 + (" and were removed before downstream analyses." if cleaned else "."))
    if figure:
        parts.append("Figures were generated using matplotlib (Hunter 2007) with colorblind-friendly color palettes "
                     "from pypubfigs, the Python implementation of ggpubfigs (Steenwyk and Rokas 2021).")
    (outdir / "methods_draft.txt").write_text(" ".join(parts) + "\n")
    bib = Path(__file__).resolve().parent.parent / "references.bib"
    if bib.exists():
        shutil.copy(bib, outdir / "references.bib")


def write_cleaned(alns, removal, mask_dir, outdir, region_genes=frozenset()):
    cdir = outdir / "cleaned_alignments"
    cdir.mkdir(exist_ok=True)
    drop = defaultdict(set)
    for r in removal.itertuples():
        drop[r.gene].add(r.sequence)
    log = []
    for gid, path in sorted(alns.items()):
        masked = mask_dir / f"{gid}.masked.fa" if mask_dir else None
        src = masked if masked and gid in region_genes and masked.exists() else path
        recs = read_fasta(src)
        kept = [(i, s) for i, s in recs if i not in drop[gid]]
        with open(cdir / f"{gid}.fa", "w") as fh:
            for i, s in kept:
                fh.write(f">{i}\n" + "\n".join(s[k:k + 60] for k in range(0, len(s), 60)) + "\n")
        for i in sorted(drop[gid]):
            log.append(f"{gid}\tremoved\t{i}")
        if src != path:
            log.append(f"{gid}\tmasked_regions\tfrom alignment_outlier_regions")
    (cdir / "changes.tsv").write_text("gene\taction\tsequence\n" + "\n".join(log) + ("\n" if log else ""))
    return cdir


def make_figure(evidence, branches, taxon_summary, out_base, palette, factor, min_evidence):
    removal_label = "Removal list"
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap, BoundaryNorm
    try:
        from pypubfigs import friendly_pal, theme_simple
        theme_simple(base_size=7)
        pal = friendly_pal(palette)
    except ImportError:
        sys.stderr.write("Warning: pypubfigs not installed; using the ggpubfigs ito_seven hex codes.\n"
                         "Install with: pip install pypubfigs\n")
        pal = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#56B4E9", "#E69F00", "#F0E442"]
    if len(pal) < 5:
        sys.exit("Error: --palette needs at least five colors (one per line of evidence), e.g. ito_seven")
    plt.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "none", "font.size": 7, "axes.titlesize": 7,
                         "axes.labelsize": 7, "xtick.labelsize": 6, "ytick.labelsize": 6, "axes.linewidth": 0.6,
                         "xtick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.width": 0.6,
                         "ytick.major.size": 2.5})
    cat_col = dict(zip(CATEGORIES, pal[:5]))
    trunc = lambda x, n=26: x if len(x) <= n else x[: n - 1] + "…"  # noqa: E731
    mm = 1 / 25.4
    longest = max((len(trunc(t)) for t in evidence.loc[evidence["n_lines"] > 0, "taxon"]), default=10)
    fig = plt.figure(figsize=(180 * mm, (165 + 1.2 * max(0, longest - 12)) * mm))
    gs = fig.add_gridspec(2, 2, width_ratios=[0.55, 0.45], height_ratios=[0.62, 0.38],
                          hspace=0.5 + 0.025 * max(0, longest - 12), wspace=0.62)

    # A: genes x taxa; color = decision, number = lines of evidence
    axa = fig.add_subplot(gs[0, 0])
    ev = evidence[evidence["n_lines"] > 0]
    if len(ev):
        rank = ev.assign(rm=ev["removal"].astype(int)).groupby("gene")[["rm", "n_lines"]].sum()
        genes = list(rank.sort_values(["rm", "n_lines"], ascending=False).index[:40])
        sub = ev[ev["gene"].isin(genes)]
        taxa = list(sub.assign(rm=sub["removal"].astype(int)).groupby("taxon")[["rm", "n_lines"]].sum()
                    .sort_values(["rm", "n_lines"], ascending=False).index[:30])
        sub = sub[sub["taxon"].isin(taxa)]
        state = (sub.assign(v=np.where(sub["removal"], 2, 1)).groupby(["gene", "taxon"])["v"].max().unstack()
                 .reindex(index=genes, columns=taxa).fillna(0).astype(int))
        lines = (sub.groupby(["gene", "taxon"])["n_lines"].max().unstack()
                 .reindex(index=genes, columns=taxa).fillna(0).astype(int))
        review_col = "#EBCFC4"
        cmap = ListedColormap(["#F4F4F4", review_col, pal[1]])
        axa.imshow(state.values, cmap=cmap, vmin=-0.5, vmax=2.5, aspect="auto", interpolation="nearest")
        axa.set_xticks(range(len(taxa)))
        axa.set_xticklabels([trunc(t) for t in taxa], rotation=90, fontsize=4.5 if len(taxa) > 15 else 6)
        axa.set_yticks(range(len(genes)))
        axa.set_yticklabels(genes, fontsize=4.5 if len(genes) > 25 else 6)
        if state.size <= 600:
            for r_ in range(state.shape[0]):
                for c_ in range(state.shape[1]):
                    if lines.values[r_, c_]:
                        axa.text(c_, r_, str(lines.values[r_, c_]), ha="center", va="center", fontsize=5,
                                 color="white" if state.values[r_, c_] == 2 else "0.25")
        axa.set_xticks(np.arange(-0.5, len(taxa)), minor=True)
        axa.set_yticks(np.arange(-0.5, len(genes)), minor=True)
        axa.grid(which="minor", color="white", linewidth=0.6)
        axa.tick_params(which="both", length=0)
        for sp_ in axa.spines.values():
            sp_.set_visible(False)
        from matplotlib.patches import Patch
        axa.legend(handles=[Patch(color=pal[1], label="Removal list"), Patch(color=review_col, label="Review only")],
                   fontsize=5.5, frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2,
                   handlelength=1, columnspacing=1.0, borderaxespad=0.2)
        n_genes_flagged = ev["gene"].nunique()
        axa.set_ylabel(f"Gene ({len(genes)} of {n_genes_flagged} with flags)" if n_genes_flagged > len(genes)
                       else "Gene", fontsize=6)
    else:
        axa.text(0.5, 0.5, "No sequence flagged", ha="center", va="center", transform=axa.transAxes)
        axa.set_axis_off()
    axa.text(-0.2, 1.08, "A", transform=axa.transAxes, fontsize=10, fontweight="bold", va="bottom")

    # B: flags per taxon, stacked by line of evidence
    axb = fig.add_subplot(gs[0, 1])
    ts = taxon_summary[taxon_summary[list(CATEGORIES)].sum(axis=1) > 0].head(25)
    if len(ts):
        ts = ts.iloc[::-1]
        left = np.zeros(len(ts))
        for c, lab in CATEGORIES.items():
            axb.barh(range(len(ts)), ts[c].values, left=left, color=cat_col[c], height=0.7, label=lab)
            left += ts[c].values
        axb.set_yticks(range(len(ts)))
        axb.set_yticklabels([trunc(t) for t in ts["taxon"]], fontsize=5 if len(ts) > 15 else 6)
        axb.set_xlabel("Flags summed over genes")
        axb.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
        axb.legend(fontsize=5.5, frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2,
                   handlelength=1, columnspacing=1.0, borderaxespad=0.2)
        for s in ("right", "top"):
            axb.spines[s].set_visible(False)
    else:
        axb.set_axis_off()
    axb.text(-0.75, 1.08, "B", transform=axb.transAxes, fontsize=10, fontweight="bold", va="bottom")

    # C: terminal branch relative to the gene's median terminal branch
    axc = fig.add_subplot(gs[1, :])
    if len(branches):
        b = branches.dropna(subset=["ratio"]).copy()
        b = b[b["ratio"] > 0]
        rem = set(zip(evidence.loc[evidence["removal"], "gene"], evidence.loc[evidence["removal"], "sequence"]))
        b["removed"] = [(g, s) in rem for g, s in zip(b["gene"], b["sequence"])]
        # near-zero medians give extreme ratios; pool everything beyond 1e-2 and 1e3 in the end bins
        lo_c = max(1e-2, 10 ** np.floor(np.log10(b["ratio"].min())))
        hi_c = min(1e3, 10 ** np.ceil(np.log10(max(b["ratio"].max(), factor * 2))))
        r = b["ratio"].clip(lo_c, hi_c)
        bins = np.logspace(np.log10(lo_c), np.log10(hi_c), int(12 * np.log10(hi_c / lo_c)) + 1)
        axc.hist([r[~b["removed"]], r[b["removed"]]], bins=bins, stacked=True, color=[pal[0], pal[1]],
                 label=["Retained", removal_label])
        n_out = int(((b["ratio"] < lo_c) | (b["ratio"] > hi_c)).sum())
        if n_out:
            axc.text(1.0, -0.32, f"{n_out} values beyond the axis are pooled in the end bins", fontsize=5,
                     color="0.4", ha="right", transform=axc.transAxes)
        axc.set_xscale("log")
        axc.set_yscale("symlog", linthresh=10)
        axc.axvline(factor, color="0.35", linestyle="--", linewidth=0.7)
        axc.text(factor, axc.get_ylim()[1], f" {factor:g}× median", fontsize=5.5, color="0.35", va="top")
        axc.set_xlabel("Terminal branch length / median terminal branch length of the gene tree")
        axc.set_ylabel("Sequences")
        axc.legend(fontsize=5.5, frameon=False, loc="upper left")
        for s in ("right", "top"):
            axc.spines[s].set_visible(False)
    else:
        axc.text(0.5, 0.5, "No gene trees supplied", ha="center", va="center", transform=axc.transAxes)
        axc.set_axis_off()
    axc.text(-0.06, 1.04, "C", transform=axc.transAxes, fontsize=10, fontweight="bold", va="bottom")

    fig.savefig(out_base.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
    fig.savefig(out_base.with_suffix(".png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-a", "--alignments", required=True, type=Path, help="directory of gene alignments (FASTA)")
    ap.add_argument("-t", "--trees", type=Path, help="directory of gene trees (recommended)")
    ap.add_argument("-c", "--clades", type=Path, help="expected clades, one per line, taxa separated by spaces")
    ap.add_argument("-o", "--outdir", type=Path, default=Path("ortholog_screening"))
    ap.add_argument("-p", "--threads", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--taxon-delimiter", help="sequence IDs are TAXON<delim>rest (e.g. '|'); default: ID = taxon")
    ap.add_argument("--min-evidence", type=int, default=2, help="lines of evidence for the removal list (default 2)")
    ap.add_argument("--factor", type=float, default=20, help="median-factor long-branch threshold (default 20)")
    ap.add_argument("--alpha", type=float, default=0.05, help="BH q-value cutoff for diameter impact (default 0.05)")
    ap.add_argument("--di-mode", choices=["auto", "per-species", "all-genes"], default="auto",
                    help="diameter-impact calibration; auto = per-species with >= 100 trees (default auto)")
    ap.add_argument("--aot-z", type=float, default=4.0, help="robust z threshold for alignment_outlier_taxa (default 4)")
    ap.add_argument("--region-cutoff", type=float, default=3.0, help="alignment_outlier_regions cutoff (default 3)")
    ap.add_argument("--min-region", type=int, default=10, help="residues in outlier regions to count (default 10)")
    ap.add_argument("--min-region-frac", type=float, default=0.2,
                    help="fraction of a sequence in outlier regions to count as evidence (default 0.2)")
    ap.add_argument("--short", type=float, default=0.5, help="short if ungapped length < this x median (default 0.5)")
    ap.add_argument("--long", type=float, default=1.5, help="long if ungapped length > this x median (default 1.5)")
    ap.add_argument("--paralogy-not-decisive", action="store_true",
                    help="require --min-evidence lines for paralogy too (default: paralogy alone is enough)")
    ap.add_argument("--min-support", type=float, default=95, help="support needed for a clade conflict (default 95)")
    ap.add_argument("--max-culprits", type=int, default=2, help="max taxa blamed for one clade conflict (default 2)")
    ap.add_argument("--write-cleaned", action="store_true", help="write alignments without removal-list sequences")
    ap.add_argument("--mask-regions", action="store_true", help="with --write-cleaned, also mask outlier regions")
    ap.add_argument("--aln-suffix")
    ap.add_argument("--tree-suffix")
    ap.add_argument("--palette", default="ito_seven", help="pypubfigs palette with >= 5 colors (default ito_seven)")
    ap.add_argument("--phykit", default=shutil.which("phykit") or "phykit")
    ap.add_argument("--no-figure", action="store_true")
    args = ap.parse_args()

    if not shutil.which(args.phykit) and not Path(args.phykit).exists():
        sys.exit("Error: phykit not found. Install with: pip install phykit")
    if args.palette not in PALETTES:
        sys.exit(f"Error: --palette must be a ggpubfigs/pypubfigs palette: {', '.join(PALETTES)}")
    if args.mask_regions and not args.write_cleaned:
        sys.exit("Error: --mask-regions requires --write-cleaned")
    if args.region_cutoff <= 1:
        sys.exit("Error: --region-cutoff must be > 1")
    version = subprocess.run([args.phykit, "--version"], capture_output=True, text=True).stdout
    version = next((l.split(":", 1)[1].strip() for l in version.splitlines() if l.startswith("Version")), "unknown")
    try:
        if tuple(int(x) for x in version.split(".")[:3]) < (2, 9, 3):
            sys.exit(f"Error: PhyKIT {version} found; this skill needs PhyKIT >= 2.9.3 (Python >= 3.12). "
                     "Upgrade with: pip install -U phykit, or pass --phykit /path/to/newer/phykit")
    except ValueError:
        pass

    alns = collect(args.alignments, ALN_EXTS, "alignment", args.aln_suffix)
    if not alns:
        sys.exit("Error: no alignment files found")
    trees = collect(args.trees, TREE_EXTS, "tree", args.tree_suffix) if args.trees else {}
    clades = read_clades(args.clades) if args.clades else []
    if clades and not trees:
        sys.exit("Error: --clades requires gene trees (-t)")
    args.outdir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="orthoscreen_"))
    args.mask_dir = None
    if args.mask_regions:
        args.mask_dir = tmp / "masked"
        args.mask_dir.mkdir()
    delim = args.taxon_delimiter
    taxon_of = (lambda s: s.split(delim)[0]) if delim else IDENTITY
    no_tree = sorted(set(alns) - set(trees)) if trees else []
    (args.outdir / "unmatched_files.txt").write_text(
        "".join(f"alignment_only\t{g}\n" for g in no_tree)
        + "".join(f"tree_only\t{g}\n" for g in sorted(set(trees) - set(alns))))

    # per-gene checks
    results, errors, notes = {}, [], []
    tables = defaultdict(list)
    with ThreadPoolExecutor(max_workers=args.threads) as ex:
        futs = [ex.submit(screen_gene, args.phykit, g, alns[g], trees.get(g), clades, taxon_of, args)
                for g in sorted(alns)]
        for n, fut in enumerate(as_completed(futs), 1):
            gid, ev, rows, gnotes, errs = fut.result()
            results[gid] = ev
            for k, v in rows.items():
                tables[k] += v
            errors += [f"{gid}\t{e}" for e in errs]
            notes += [f"{gid}\t{x}" for x in gnotes]
            if n % 50 == 0 or n == len(futs):
                sys.stderr.write(f"\r{n}/{len(futs)} genes screened")
    sys.stderr.write("\n")

    # cross-gene diameter-impact test
    di = pd.DataFrame()
    tree_ok = {g: trees[g] for g in trees if g in alns}
    args.per_species = args.di_mode == "per-species" or (args.di_mode == "auto" and len(tree_ok) >= 100)
    if tree_ok:
        try:
            di = diameter_impact(args.phykit, tree_ok, args.per_species, args.alpha, tmp)
            di.attrs["mode"] = "per-species" if args.per_species else "all-genes"
            for r in di[di["significant"]].itertuples():
                results.setdefault(r.gene, defaultdict(lambda: defaultdict(list)))
                results[r.gene][r.sequence]["long_branch"].append(
                    f"diameter impact q={r.q_value:.3g} (log reduction {r.signature:.3g})")
        except Exception as e:
            errors.append(f"ALL\tdiameter-impact: {e}")

    # evidence table: one row per gene x sequence
    all_seqs = {(g, s) for g in alns for s, _ in read_fasta(alns[g])}
    ev_rows = []
    for g, s in sorted(all_seqs):
        e = results.get(g, {}).get(s, {})
        row = {"gene": g, "sequence": s, "taxon": taxon_of(s)}
        for c in CATEGORIES:
            row[c] = int(bool(e.get(c)))
        row["n_lines"] = sum(row[c] for c in CATEGORIES)
        row["details"] = "; ".join(f"{c}: {d}" for c in CATEGORIES for d in e.get(c, []))
        ev_rows.append(row)
    evidence = pd.DataFrame(ev_rows)
    out = args.outdir
    evidence.sort_values(["n_lines", "gene", "sequence"], ascending=[False, True, True]).to_csv(
        out / "sequence_evidence.tsv", sep="\t", index=False)
    decisive = (evidence["paralogy"] == 1) if not args.paralogy_not_decisive else False
    evidence["removal"] = (evidence["n_lines"] >= args.min_evidence) | decisive
    evidence["reason"] = np.where(evidence["n_lines"] >= args.min_evidence, f">={args.min_evidence} lines",
                                  np.where(evidence["removal"], "paralogy", ""))
    removal = evidence[evidence["removal"]]
    review = evidence[(evidence["n_lines"] > 0) & ~evidence["removal"]]
    cols = ["gene", "sequence", "taxon", "n_lines", "reason", "details"]
    removal.sort_values(["gene", "sequence"])[cols].to_csv(out / "removal_list.tsv", sep="\t", index=False)
    review.sort_values(["gene", "sequence"])[cols].to_csv(out / "review_list.tsv", sep="\t", index=False)

    n_genes_tax = evidence.groupby("taxon")["gene"].nunique()
    ts = evidence.groupby("taxon")[list(CATEGORIES)].sum()
    ts["genes_present"] = n_genes_tax
    ts["genes_flagged"] = evidence[evidence["n_lines"] > 0].groupby("taxon")["gene"].nunique()
    ts["genes_on_removal_list"] = removal.groupby("taxon")["gene"].nunique()
    ts = ts.fillna(0).astype(int)
    ts["fraction_flagged"] = (ts["genes_flagged"] / ts["genes_present"]).round(4)
    ts = ts.sort_values(["genes_flagged", "genes_on_removal_list"], ascending=False).reset_index()
    ts.to_csv(out / "taxon_summary.tsv", sep="\t", index=False)

    raw = out / "raw"
    raw.mkdir(exist_ok=True)
    schema = {"long_branches": ["gene", "sequence", "branch_length", "threshold", "median"],
              "outlier_taxa": ["gene", "sequence", "feature", "value", "threshold", "direction", "counted"],
              "outlier_regions": ["gene", "sequence", "start", "end", "length", "mean_score", "max_score"],
              "lengths": ["gene", "sequence", "ungapped_length", "gene_median", "ratio"],
              "duplicates": ["gene", "sequence", "taxon", "copies"],
              "clade_conflicts": ["gene", "clade", "conflicting_splits", "max_conflict_support", "culprits"],
              "branches": ["gene", "sequence", "terminal_branch_length", "median_terminal_branch_length", "ratio"]}
    for name, columns in schema.items():
        if name == "clade_conflicts" and not clades:
            continue
        if name == "branches" and not trees:
            continue
        # Sort on the leading columns (gene, sequence, feature/...) so that row
        # order does not depend on which worker thread finished first.
        pd.DataFrame(tables[name], columns=columns).sort_values(
            list(columns[:3]), kind="stable").to_csv(
            raw / f"{name}.tsv", sep="\t", index=False, float_format="%.6g")
    if len(di):
        di.sort_values("p_value").to_csv(raw / "diameter_impact.tsv", sep="\t", index=False, float_format="%.6g")
    (out / "gene_notes.txt").write_text("\n".join(sorted(notes)) + ("\n" if notes else ""))
    (out / "errors.txt").write_text("\n".join(sorted(errors)) + ("\n" if errors else ""))

    cleaned = None
    if args.write_cleaned:
        cleaned = write_cleaned(alns, removal, args.mask_dir, out, {r["gene"] for r in tables["outlier_regions"]})
    branches = pd.DataFrame(tables["branches"], columns=schema["branches"])
    if not args.no_figure:
        make_figure(evidence, branches, ts, out / "ortholog_screening", args.palette, args.factor, args.min_evidence)
    shutil.rmtree(tmp, ignore_errors=True)

    write_citations(out, version, len(alns), bool(trees), bool(clades), not args.no_figure, args,
                    len(removal), bool(cleaned))
    top_taxa = ts[ts["genes_flagged"] > 0].head(5)
    summary = [
        f"PhyKIT version: {version}",
        f"Genes screened: {len(alns)} ({len(tree_ok)} with gene trees)",
        f"Diameter-impact calibration: {'per species' if args.per_species else 'across all genes'}"
        + ("" if tree_ok else " (not run; no trees)"),
        f"Sequences screened: {len(evidence)}",
        f"Sequences with >=1 line of evidence: {int((evidence['n_lines'] > 0).sum())}",
        f"Removal list (>= {args.min_evidence} lines" + ("" if args.paralogy_not_decisive else ", or paralogy") +
        f"): {len(removal)} sequences in {removal['gene'].nunique()} genes",
        "Flags per line of evidence: " + ", ".join(f"{CATEGORIES[c]} {int(evidence[c].sum())}" for c in CATEGORIES),
        f"Genes with gene-level notes (multi-copy taxa, unexplained clade conflicts): "
        f"{len({n.split(chr(9))[0] for n in notes})} (see gene_notes.txt)",
        f"Commands that failed or were skipped: {len(errors)} (see errors.txt)",
        "Most frequently flagged taxa: " + (", ".join(f"{r.taxon} ({r.genes_flagged}/{r.genes_present} genes)"
                                                     for r in top_taxa.itertuples()) or "none"),
        f"Cleaned alignments: {cleaned.name + '/' if cleaned else 'not written (use --write-cleaned)'}",
        "Citations: citations.txt and references.bib; draft methods text: methods_draft.txt",
    ]
    (out / "summary.txt").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
