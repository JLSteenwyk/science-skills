#!/usr/bin/env python3
"""Infer a concatenation-based (supermatrix) species tree with PhyKIT and IQ-TREE, and measure how
well each branch is supported by bootstrap, by gene trees, and by sites.

Steps
  1. PhyKIT create_concatenation_matrix builds the supermatrix, partition file, and occupancy table.
  2. IQ-TREE infers the maximum-likelihood tree with an edge-linked proportional partition model
     (-p), ModelFinder with partition merging (-m MFP+MERGE, relaxed clustering), and 1,000
     ultrafast bootstrap replicates.
  3. IQ-TREE computes gene concordance factors (gCF) from gene trees (supplied, or inferred per
     locus with -S) and likelihood-based site concordance factors (sCFL).
  4. For each branch, the script tests whether the two alternative topologies are equally
     frequent among discordant genes and sites (expected under incomplete lineage sorting alone)
     and flags well-bootstrapped branches that most genes or sites do not support.

Usage:
  concatenation_phylogeny.py -a ALIGNMENT_DIR [-t GENE_TREE_DIR] [-o OUTDIR] [-p THREADS]

Cite PhyKIT: Steenwyk JL et al. 2021. Bioinformatics 37(16):2325-2331. doi:10.1093/bioinformatics/btab096
Cite ggpubfigs (pypubfigs palettes): Steenwyk JL, Rokas A. 2021.
Microbiol Resour Announc 10(44):e00871-21. doi:10.1128/MRA.00871-21
"""
import argparse
import csv
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ALN_EXTS = {".fa", ".fas", ".fasta", ".faa", ".fna", ".aln", ".mafft", ".clipkit", ".phy", ".phylip"}
TREE_EXTS = {".tre", ".tree", ".treefile", ".nwk", ".newick", ".contree"}
STRIP_EXTS = ALN_EXTS | TREE_EXTS | {".trim", ".trimmed", ".clean", ".filtered", ".msa"}

PALETTES = ["contrast_three", "zesty_four", "retro_four", "ibm_five", "nickel_five", "bright_seven",
            "vibrant_seven", "ito_seven", "wong_eight", "tol_eight", "viridis_eight", "cividis_eight",
            "muted_nine", "tableau_ten", "glasbey_twelve"]

# ---- citations (all verified against DOI records) -----------------------------
REFS = {
    "phykit": ("Steenwyk JL, Buida TJ, Labella AL, Li Y, Shen X-X, Rokas A. 2021. PhyKIT: a broadly applicable "
               "UNIX shell toolkit for processing and analyzing phylogenomic data. Bioinformatics 37(16):2325-2331. "
               "https://doi.org/10.1093/bioinformatics/btab096"),
    "iqtree3": ("Wong TKF, Ly-Trong N, Ren H, Demotte P, Baños H, Roger AJ, Susko E, Bielow C, De Maio N, Goldman N, "
                "Hahn MW, dos Reis M, Vinh LS, Huttley G, Lanfear R, Minh BQ. 2026. IQ-TREE 3: phylogenomic inference "
                "software using complex evolutionary models. Molecular Biology and Evolution 43(5):msag117. "
                "https://doi.org/10.1093/molbev/msag117"),
    "iqtree2": ("Minh BQ, Schmidt HA, Chernomor O, Schrempf D, Woodhams MD, von Haeseler A, Lanfear R. 2020. IQ-TREE 2: "
                "new models and efficient methods for phylogenetic inference in the genomic era. Molecular Biology and "
                "Evolution 37(5):1530-1534. https://doi.org/10.1093/molbev/msaa015"),
    "partition": ("Chernomor O, von Haeseler A, Minh BQ. 2016. Terrace aware data structure for phylogenomic "
                  "inference from supermatrices. Systematic Biology 65(6):997-1008. "
                  "https://doi.org/10.1093/sysbio/syw037"),
    "modelfinder": ("Kalyaanamoorthy S, Minh BQ, Wong TKF, von Haeseler A, Jermiin LS. 2017. ModelFinder: fast model "
                    "selection for accurate phylogenetic estimates. Nature Methods 14(6):587-589. "
                    "https://doi.org/10.1038/nmeth.4285"),
    "rcluster": ("Lanfear R, Calcott B, Kainer D, Mayer C, Stamatakis A. 2014. Selecting optimal partitioning schemes "
                 "for phylogenomic datasets. BMC Evolutionary Biology 14:82. https://doi.org/10.1186/1471-2148-14-82"),
    "ufboot": ("Hoang DT, Chernomor O, von Haeseler A, Minh BQ, Vinh LS. 2018. UFBoot2: improving the ultrafast "
               "bootstrap approximation. Molecular Biology and Evolution 35(2):518-522. "
               "https://doi.org/10.1093/molbev/msx281"),
    "cf2020": ("Minh BQ, Hahn MW, Lanfear R. 2020. New methods to calculate concordance factors for phylogenomic "
               "datasets. Molecular Biology and Evolution 37(9):2727-2733. https://doi.org/10.1093/molbev/msaa106"),
    "scfl": ("Mo YK, Lanfear R, Hahn MW, Minh BQ. 2023. Updated site concordance factors minimize effects of homoplasy "
             "and taxon sampling. Bioinformatics 39(1):btac741. https://doi.org/10.1093/bioinformatics/btac741"),
    "bh1995": ("Benjamini Y, Hochberg Y. 1995. Controlling the false discovery rate: a practical and powerful "
               "approach to multiple testing. Journal of the Royal Statistical Society Series B 57(1):289-300. "
               "https://doi.org/10.1111/j.2517-6161.1995.tb02031.x"),
    "ggpubfigs": ("Steenwyk JL, Rokas A. 2021. ggpubfigs: colorblind-friendly color palettes and ggplot2 graphic "
                  "system extensions for publication-quality scientific figures. Microbiology Resource Announcements "
                  "10(44):e00871-21. https://doi.org/10.1128/MRA.00871-21"),
    "matplotlib": ("Hunter JD. 2007. Matplotlib: a 2D graphics environment. Computing in Science & Engineering "
                   "9(3):90-95. https://doi.org/10.1109/MCSE.2007.55"),
}

# ---- minimal Newick handling (no dependencies) ----------------------------------
class Node:
    __slots__ = ("name", "length", "label", "children", "parent")

    def __init__(self, name="", length=None, label=""):
        self.name, self.length, self.label = name, length, label
        self.children, self.parent = [], None

    def is_tip(self):
        return not self.children

    def tips(self):
        if not self.children:
            return [self]
        out = []
        for c in self.children:
            out.extend(c.tips())
        return out

    def nodes(self):  # preorder
        out = [self]
        for c in self.children:
            out.extend(c.nodes())
        return out


def parse_newick(text: str) -> Node:
    """Parse one Newick tree. Quoted labels ('...') may hold any character; [comments] are dropped."""
    s, i, n = text.strip(), 0, len(text.strip())
    root = cur = Node()
    stack = []

    def read_token(i):
        if i < n and s[i] == "'":
            j = i + 1
            buf = []
            while j < n:
                if s[j] == "'":
                    if j + 1 < n and s[j + 1] == "'":
                        buf.append("'"); j += 2; continue
                    break
                buf.append(s[j]); j += 1
            return "".join(buf), j + 1
        j = i
        while j < n and s[j] not in "(),:;[":
            j += 1
        return s[i:j].strip(), j

    while i < n:
        ch = s[i]
        if ch == "[":  # comment
            depth = 0
            while i < n:
                depth += s[i] == "["
                depth -= s[i] == "]"
                i += 1
                if depth == 0:
                    break
            continue
        if ch == "(":
            child = Node(); child.parent = cur; cur.children.append(child)
            stack.append(cur); cur = child; i += 1
        elif ch == ",":
            parent = stack[-1]
            child = Node(); child.parent = parent; parent.children.append(child)
            cur = child; i += 1
        elif ch == ")":
            cur = stack.pop(); i += 1
        elif ch == ":":
            j = i + 1
            while j < n and s[j] not in "(),;[":
                j += 1
            try:
                cur.length = float(s[i + 1:j])
            except ValueError:
                cur.length = None
            i = j
        elif ch == ";":
            break
        elif ch.isspace():
            i += 1
        else:
            tok, i = read_token(i)
            if cur.children:
                cur.label = tok
            else:
                cur.name = tok
    if stack:
        raise ValueError("unbalanced parentheses")
    for nd in root.nodes():
        if nd.is_tip() and not nd.name:
            raise ValueError("unnamed tip")
    return root


def split_newick(text: str) -> list:
    """Split a multi-tree string on ';' outside quotes and [comments]."""
    out, buf, quote, depth = [], [], False, 0
    for ch in text:
        buf.append(ch)
        if ch == "'" and depth == 0:
            quote = not quote
        elif not quote and ch == "[":
            depth += 1
        elif not quote and ch == "]":
            depth -= 1
        elif ch == ";" and not quote and depth == 0:
            out.append("".join(buf).strip()); buf = []
    if "".join(buf).strip():
        out.append("".join(buf).strip() + ";")
    return [t for t in out if t != ";"]


def read_trees(path) -> list:
    return [parse_newick(t) for t in split_newick(open(path).read())]


def to_newick(node: Node, labels=True, lengths=True) -> str:
    def q(x):
        return "'" + x.replace("'", "''") + "'" if any(c in x for c in "(),:;[] '") else x

    def rec(nd):
        if nd.children:
            out = "(" + ",".join(rec(c) for c in nd.children) + ")"
            if labels and nd.label:
                out += q(nd.label)
        else:
            out = q(nd.name)
        if lengths and nd.length is not None and nd.parent is not None:
            out += ":%.6g" % nd.length
        return out

    return rec(node) + ";"


def suppress_unary(root: Node) -> Node:
    """Remove nodes with one child (merging branch lengths); return the new root."""
    for nd in reversed(root.nodes()):
        if len(nd.children) == 1:
            c = nd.children[0]
            if nd.parent is None:
                c.parent = None
                c.length = None
                root = c
                continue
            if nd.length is not None or c.length is not None:
                c.length = (nd.length or 0) + (c.length or 0)
            if not c.label and nd.label:
                c.label = nd.label
            p = nd.parent
            p.children[p.children.index(nd)] = c
            c.parent = p
    return root


def prune(root: Node, keep: set) -> Node:
    for t in root.tips():
        if t.name not in keep:
            p = t.parent
            p.children.remove(t)
            while p is not None and not p.children and p.parent is not None:
                q = p.parent
                q.children.remove(p)
                p = q
    return suppress_unary(root)


def reroot(root: Node, outgroup: set) -> Node:
    """Root on the branch that separates `outgroup` from the other tips. Branch labels move with
    their branches. Raises ValueError if the outgroup is not a clade in the unrooted tree."""
    tips = {t.name for t in root.tips()}
    og = set(outgroup) & tips
    if not og or og == tips:
        raise ValueError("outgroup taxa not found in the tree")
    # undirected edges: store each edge as (child-side node) with its label/length
    target = None
    for nd in root.nodes():
        if nd.parent is None:
            continue
        side = {t.name for t in nd.tips()}
        if side == og or side == tips - og:
            target = nd
            break
    if target is None:
        raise ValueError("outgroup is not monophyletic in this tree: " + ", ".join(sorted(og)))
    # build adjacency
    adj, edge = {}, {}
    for nd in root.nodes():
        adj.setdefault(id(nd), [])
        if nd.parent is not None:
            adj[id(nd)].append(nd.parent)
            adj.setdefault(id(nd.parent), []).append(nd)
            edge[frozenset((id(nd), id(nd.parent)))] = (nd.length, nd.label)
    byid = {id(nd): nd for nd in root.nodes()}
    a, b = target, target.parent
    L, lab = edge[frozenset((id(a), id(b)))]
    new = Node()

    def build(nd, came_from):
        cp = Node(nd.name)
        for nb in adj[id(nd)]:
            if came_from is not None and nb is came_from:
                continue
            if (nd is a and nb is b) or (nd is b and nb is a):
                continue
            ch = build(nb, nd)
            ch.length, ch.label = edge[frozenset((id(nd), id(nb)))]
            ch.parent = cp
            cp.children.append(ch)
        return cp

    ca, cb = build(a, None), build(b, None)
    half = None if L is None else L / 2
    for c in (ca, cb):
        c.length, c.label, c.parent = half, lab, new
        new.children.append(c)
    del byid
    # an old root of degree 2 becomes a unary node; remove it
    return suppress_unary(new)


def midpoint_root(root: Node) -> Node:
    """Root at the midpoint of the longest tip-to-tip path (needs branch lengths)."""
    tips = root.tips()
    if len(tips) < 3 or any(nd.length is None for nd in root.nodes() if nd.parent is not None):
        return root
    adj = {}
    for nd in root.nodes():
        if nd.parent is not None:
            adj.setdefault(id(nd), []).append(nd.parent)
            adj.setdefault(id(nd.parent), []).append(nd)

    def elen(u, v):
        return u.length if u.parent is v else v.length

    def far(src):
        dist, prev, stack = {id(src): 0.0}, {id(src): None}, [src]
        while stack:
            u = stack.pop()
            for v in adj.get(id(u), []):
                if id(v) not in dist:
                    dist[id(v)] = dist[id(u)] + elen(u, v)
                    prev[id(v)] = u
                    stack.append(v)
        return max(tips, key=lambda t: dist[id(t)]), dist, prev

    t1, _, _ = far(tips[0])
    t2, dist, prev = far(t1)
    half = dist[id(t2)] / 2
    u = t2
    while prev[id(u)] is not None and dist[id(prev[id(u)])] > half:
        u = prev[id(u)]
    v = prev[id(u)]
    if v is None:
        return root
    child = u if u.parent is v else v
    try:
        return reroot(root, {t.name for t in child.tips()})
    except ValueError:
        return root


def ladderize(root: Node):
    for nd in reversed(root.nodes()):
        nd.children.sort(key=lambda c: len(c.tips()))


def splits(root: Node) -> dict:
    """Unrooted bipartitions as {canonical_side: node}. The canonical side is the one without the
    alphabetically first taxon. Trivial splits are excluded."""
    names = sorted(t.name for t in root.tips())
    ref, alln, n = names[0], frozenset(names), len(names)
    out = {}
    for nd in root.nodes():
        if nd.parent is None or nd.is_tip():
            continue
        side = frozenset(t.name for t in nd.tips())
        if len(side) < 2 or n - len(side) < 2:
            continue
        canon = alln - side if ref in side else side
        if canon not in out:  # the two root branches of a rooted tree are one unrooted branch
            out[canon] = nd
        elif not out[canon].label and nd.label:
            out[canon] = nd
    return out


def compatible(a: frozenset, b: frozenset, alln: frozenset) -> bool:
    return not (a & b and a - b and b - a and (alln - a - b))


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
                         f"Use {flag} to select one")
            files[gid] = p
    return files


def read_fasta(path: Path) -> list:
    records, name, chunks = [], None, []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if line.startswith(">"):
                if name is not None:
                    records.append((name, "".join(chunks)))
                name, chunks = (line[1:].split() or [""])[0], []
            elif line:
                chunks.append(line)
    if name is not None:
        records.append((name, "".join(chunks)))
    if not records:
        raise ValueError("no FASTA records (alignments must be FASTA)")
    return records


def data_type(records) -> str:
    seq = "".join(s for _, s in records).upper().replace("-", "").replace("?", "").replace(".", "")
    if not seq:
        return "empty"
    return "DNA" if sum(seq.count(c) for c in "ACGTUN") / len(seq) > 0.9 else "AA"


# ---- external tools --------------------------------------------------------------
def run(cmd, log, cwd=None):
    """Run a command. The command (without install paths) goes to `log`; its output to tool_output.log."""
    shown = [Path(str(cmd[0])).name] + [str(c) for c in cmd[1:]]
    with open(log, "a") as fh:
        fh.write("$ " + " ".join(shown) + "\n")
    tool_log = Path(log).with_name("tool_output.log")
    with open(tool_log, "a") as fh:
        fh.write("$ " + " ".join(shown) + "\n")
        fh.flush()
        res = subprocess.run(list(map(str, cmd)), stdout=fh, stderr=subprocess.STDOUT, cwd=cwd)
    if res.returncode != 0:
        sys.exit(f"Error: command failed (exit {res.returncode}); see {tool_log}\n  " + " ".join(shown))


def tool_version(cmd, pattern):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
    except FileNotFoundError:
        return None
    m = re.search(pattern, out)
    return m.group(1) if m else "unknown"


def find_iqtree(user):
    for c in ([user] if user else ["iqtree3", "iqtree2", "iqtree"]):
        if shutil.which(c) or Path(c).is_file():
            return c
    sys.exit("Error: IQ-TREE not found. Install IQ-TREE 2 or 3 (e.g., conda install -c bioconda iqtree) "
             "or pass --iqtree /path/to/iqtree3")


# ---- statistics ------------------------------------------------------------------
def chisq_equal_p(a, b):
    """P-value of the chi-square test (1 df) that two counts are equal."""
    if a is None or b is None or a + b <= 0:
        return None
    x = (a - b) ** 2 / (a + b)
    return math.erfc(math.sqrt(x / 2))


def bh(pvals):
    idx = [i for i, p in enumerate(pvals) if p is not None]
    q = [None] * len(pvals)
    m = len(idx)
    prev = 1.0
    for rank, i in sorted(enumerate(sorted(idx, key=lambda j: pvals[j]), 1), key=lambda x: -x[0]):
        prev = min(prev, pvals[i] * m / rank)
        q[i] = prev
    return q


def read_cf_stat(path):
    rows = {}
    with open(path) as fh:
        lines = [x for x in fh if not x.startswith("#") and x.strip()]
    header = lines[0].rstrip("\n").split("\t")
    for line in lines[1:]:
        vals = dict(zip(header, line.rstrip("\n").split("\t")))
        rows[vals["ID"]] = vals
    return rows


def num(x):
    try:
        v = float(x)
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


# ---- figure ----------------------------------------------------------------------
def phylo_layout(root):
    pos = {}
    for i, t in enumerate(root.tips()):
        pos[id(t)] = [0.0, float(i)]

    def place(nd, x):
        pos.setdefault(id(nd), [0.0, 0.0])
        pos[id(nd)][0] = x
        for c in nd.children:
            place(c, x + (c.length or 0.0))
        if nd.children:
            ys = [pos[id(c)][1] for c in nd.children]
            pos[id(nd)][1] = (min(ys) + max(ys)) / 2

    place(root, 0.0)
    return pos


def make_figure(root, branch_rows, node_of_id, out_base, palette, rooted_note):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    try:
        from pypubfigs import friendly_pal, theme_simple
        theme_simple(base_size=7)
        pal = friendly_pal(palette)
    except ImportError:
        sys.stderr.write("Warning: pypubfigs not installed; using the ggpubfigs ito_seven hex codes.\n"
                         "Install with: pip install pypubfigs\n")
        pal = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#56B4E9", "#E69F00", "#F0E442"]
    if len(pal) < 4:
        sys.exit("Error: --palette needs at least four colors, e.g. ito_seven")
    plt.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "none", "font.size": 7, "axes.titlesize": 7,
                         "axes.labelsize": 7, "xtick.labelsize": 6, "ytick.labelsize": 6, "axes.linewidth": 0.6,
                         "xtick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.width": 0.6,
                         "ytick.major.size": 2.5})
    mm = 1 / 25.4
    tips = root.tips()
    n = len(tips)
    many = n > 40
    tree_h = max(70, min(230, 3.2 * n + 20))
    fig = plt.figure(figsize=(180 * mm, (tree_h + 55) * mm))
    gs = fig.add_gridspec(2, 2, width_ratios=[0.58, 0.42], height_ratios=[tree_h, 40], hspace=0.32, wspace=0.28)

    # A: tree with branch numbers and UFBoot/gCF/sCF
    ax = fig.add_subplot(gs[0, 0])
    pos = phylo_layout(root)
    flag_ids = {r["branch"] for r in branch_rows if r["flag"]}
    rid = {v: k for k, v in node_of_id.items()}
    for nd in root.nodes():
        x, y = pos[id(nd)]
        if nd.parent is not None:
            px = pos[id(nd.parent)][0]
            b = rid.get(id(nd))
            col = pal[1] if b in flag_ids else "0.2"
            ax.plot([px, x], [y, y], color=col, lw=1.6 if b in flag_ids else 0.8, solid_capstyle="butt")
        if nd.children:
            ys = [pos[id(c)][1] for c in nd.children]
            ax.plot([x, x], [min(ys), max(ys)], color="0.2", lw=0.8)
    xmax = max(pos[id(t)][0] for t in tips)
    for t in tips:
        ax.text(pos[id(t)][0] + xmax * 0.015, pos[id(t)][1], t.name, va="center", fontsize=4.5 if many else 6)
    by_id = {r["branch"]: r for r in branch_rows}
    for b, nid in node_of_id.items():
        nd = next((m for m in root.nodes() if id(m) == nid), None)
        if nd is None or nd.parent is None:
            continue
        r = by_id.get(b)
        if r is None:
            continue
        x, y = pos[id(nd)]
        px = pos[id(nd.parent)][0]
        f = lambda v: "-" if v is None else f"{v:.0f}"  # noqa: E731
        txt = f"{f(r['ufboot'])}/{f(r['gCF'])}/{f(r['sCF'])}"
        if not many:
            ax.text((px + x) / 2, y - 0.15, txt, fontsize=4.8, ha="center", va="bottom",
                    color=pal[1] if b in flag_ids else "0.3")
        ax.text(x, y + 0.12, b, fontsize=4.2, ha="right", va="top", color=pal[0])
    ax.set_ylim(n - 0.4, -1.0)
    longest = max(len(t.name) for t in tips)
    ax.set_xlim(-xmax * 0.02, xmax * (1.05 + 0.022 * longest))
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])
    ax.set_xlabel("Substitutions per site")
    ax.text(0.0, 1.0, ("Branch labels: UFBoot / gCF / sCF;\nblue numbers are branch IDs"
                       if not many else "Blue numbers are branch IDs (values in branch_support.tsv)")
            + (f"\n{rooted_note}" if rooted_note else ""), transform=ax.transAxes, fontsize=5, color="0.35",
            va="bottom")
    ax.text(-0.04, 1.06, "A", transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")

    # B: gCF vs sCF
    axb = fig.add_subplot(gs[0, 1])
    pts = [r for r in branch_rows if r["gCF"] is not None and r["sCF"] is not None]
    strong = [r for r in pts if r["ufboot"] is not None and r["ufboot"] >= 95]
    weak = [r for r in pts if not (r["ufboot"] is not None and r["ufboot"] >= 95)]
    axb.scatter([r["gCF"] for r in strong], [r["sCF"] for r in strong], s=14, color=pal[0], label="UFBoot ≥ 95",
                edgecolor="white", linewidth=0.4, zorder=3)
    axb.scatter([r["gCF"] for r in weak], [r["sCF"] for r in weak], s=14, color=pal[2], label="UFBoot < 95",
                edgecolor="white", linewidth=0.4, zorder=3)
    for r in pts:
        if r["flag"] or len(pts) <= 25:
            axb.annotate(r["branch"], (r["gCF"], r["sCF"]), xytext=(2.5, 1.5), textcoords="offset points",
                         fontsize=4.5, color=pal[1] if r["flag"] else "0.35")
    axb.axhline(100 / 3, color="0.6", lw=0.6, ls="--")
    axb.axvline(100 / 3, color="0.6", lw=0.6, ls="--")
    axb.set_xlim(-3, 103)
    axb.set_ylim(min(25, min((r["sCF"] for r in pts), default=25) - 3), 103)
    axb.set_xlabel("Gene concordance factor (gCF, %)")
    axb.set_ylabel("Site concordance factor (sCF, %)")
    axb.legend(fontsize=5.5, frameon=False, loc="upper left", handletextpad=0.2)
    axb.set_box_aspect(1)
    for s in ("right", "top"):
        axb.spines[s].set_visible(False)
    axb.text(-0.3, 1.06, "B", transform=axb.transAxes, fontsize=10, fontweight="bold", va="bottom")

    # C: gene-tree concordance and discordance per branch
    axc = fig.add_subplot(gs[1, :])
    bars = sorted([r for r in branch_rows if r["gCF"] is not None], key=lambda r: r["gCF"])
    if len(bars) > 60:
        bars = bars[:60]
    xs = range(len(bars))
    bottom = [0.0] * len(bars)
    parts = [("gCF", "Concordant (gCF)", pal[0]), ("gDF1", "Alternative 1 (gDF1)", pal[2]),
             ("gDF2", "Alternative 2 (gDF2)", pal[3]), ("gDFP", "Paraphyletic (gDFP)", "0.8")]
    for key, lab, col in parts:
        vals = [r[key] or 0 for r in bars]
        axc.bar(xs, vals, bottom=bottom, color=col, width=0.8, label=lab)
        bottom = [b + v for b, v in zip(bottom, vals)]
    for i, r in enumerate(bars):
        if r["gDF_q"] is not None and r["gDF_q"] <= 0.05:
            axc.text(i, 101, "*", ha="center", va="bottom", fontsize=8, color=pal[1])
    axc.set_xticks(list(xs))
    axc.set_xticklabels([r["branch"] for r in bars], fontsize=5 if len(bars) > 30 else 6)
    for lab, r in zip(axc.get_xticklabels(), bars):
        if r["flag"]:
            lab.set_color(pal[1])
    axc.set_xlim(-0.6, len(bars) - 0.4)
    axc.set_ylim(0, 108)
    axc.set_ylabel("Decisive gene trees (%)")
    axc.set_xlabel("Branch ID (sorted by gCF" + (", 60 lowest shown" if len(branch_rows) > 60 else "") + ")")
    axc.legend(fontsize=5.5, frameon=False, ncol=4, loc="lower left", bbox_to_anchor=(0, 1.0),
               handlelength=1, columnspacing=1.2)
    for s in ("right", "top"):
        axc.spines[s].set_visible(False)
    axc.text(-0.07, 1.06, "C", transform=axc.transAxes, fontsize=10, fontweight="bold", va="bottom")
    fig.text(0.99, 0.005, "Orange: flagged branch (see summary.txt). * gDF1 and gDF2 differ (q ≤ 0.05)",
             ha="right", fontsize=5, color="0.35")
    fig.savefig(out_base.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
    fig.savefig(out_base.with_suffix(".png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def parse_taxa(value):
    if not value:
        return []
    p = Path(value)
    if p.is_file():
        return p.read_text().split()
    return [x for x in value.replace(",", " ").split() if x]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-a", "--alignments", required=True, help="directory of gene alignments (FASTA)")
    ap.add_argument("--aln-suffix", help="only use alignment files ending in this suffix")
    ap.add_argument("-t", "--gene-trees", help="directory of gene trees for gCF (default: infer one per locus)")
    ap.add_argument("--tree-suffix", help="only use tree files ending in this suffix (e.g., .treefile)")
    ap.add_argument("-o", "--outdir", default="concatenation_phylogeny")
    ap.add_argument("-p", "--threads", default="AUTO", help="IQ-TREE threads (default AUTO)")
    ap.add_argument("-m", "--model", default="MFP+MERGE",
                    help="IQ-TREE model option (default MFP+MERGE; MFP keeps one partition per gene; "
                         "a model name such as LG+G4 fixes the model)")
    ap.add_argument("--rcluster", type=float, default=10,
                    help="percentage of partition pairs examined by relaxed clustering when merging (default 10)")
    ap.add_argument("--mset", help="restrict ModelFinder to these models (e.g., LG,WAG,JTT,Q.pfam)")
    ap.add_argument("-B", "--bootstrap", type=int, default=1000, help="ultrafast bootstrap replicates (default 1000)")
    ap.add_argument("--scfl", type=int, default=100, help="quartets sampled per branch for sCFL (default 100; 0 skips)")
    ap.add_argument("--no-gcf", action="store_true", help="skip gene concordance factors")
    ap.add_argument("--min-taxa", type=int, default=4, help="skip alignments with fewer taxa (default 4)")
    ap.add_argument("--outgroup", help="outgroup taxa (comma- or space-separated, or a file) for the rooted tree "
                    "and the figure; default midpoint rooting for display")
    ap.add_argument("--seed", type=int, default=12345, help="random seed passed to IQ-TREE (default 12345)")
    ap.add_argument("--redo", action="store_true", help="rerun IQ-TREE steps whose outputs already exist")
    ap.add_argument("--iqtree", help="path to IQ-TREE (default: iqtree3, iqtree2, or iqtree on PATH)")
    ap.add_argument("--phykit", default="phykit", help="path to phykit (default: phykit on PATH)")
    ap.add_argument("--palette", default="ito_seven", help="pypubfigs palette with >= 4 colors (default ito_seven)")
    ap.add_argument("--no-figure", action="store_true")
    args = ap.parse_args()
    if args.palette not in PALETTES:
        sys.exit(f"Error: --palette must be a ggpubfigs/pypubfigs palette: {', '.join(PALETTES)}")

    for attr in ("phykit", "iqtree"):  # relative tool paths must survive the change of directory below
        v = getattr(args, attr)
        if v and os.sep in v:
            setattr(args, attr, str(Path(v).resolve()))
    out = Path(args.outdir)
    iq_dir = out / "iqtree"
    iq_dir.mkdir(parents=True, exist_ok=True)
    log = out / "commands.log"
    log.write_text("")
    (out / "tool_output.log").write_text("")
    iqtree = find_iqtree(args.iqtree)
    iq_ver = tool_version([iqtree, "--version"], r"version (\d+\.\d+\.\d+)")
    if iq_ver is None:
        sys.exit(f"Error: cannot run IQ-TREE ('{iqtree}')")
    iq_major = int(iq_ver.split(".")[0]) if iq_ver[0].isdigit() else 3
    if iq_major < 2 or (iq_major == 2 and tuple(map(int, iq_ver.split(".")[:2])) < (2, 2)):
        sys.exit(f"Error: IQ-TREE {iq_ver} found; version 2.2 or newer is needed (for --scfl)")
    pk_ver = tool_version([args.phykit, "--version"], r"Version:\s*(\S+)")
    if pk_ver is None:
        sys.exit(f"Error: PhyKIT not found ('{args.phykit}'). Install with: pip install -U phykit (Python >= 3.12)")

    # 1. alignments -> supermatrix with PhyKIT
    alns = collect(Path(args.alignments), ALN_EXTS, "alignment", args.aln_suffix)
    if not alns:
        sys.exit(f"Error: no alignment files found in {args.alignments}")
    skipped, kept, dtypes, taxa_all = [], {}, set(), set()
    for gid, path in alns.items():
        try:
            recs = read_fasta(path)
        except (OSError, ValueError, UnicodeDecodeError) as e:
            skipped.append((gid, f"unreadable: {e}"))
            continue
        names = [n for n, _ in recs]
        dups = sorted({x for x in names if names.count(x) > 1})
        if dups:
            skipped.append((gid, "duplicate taxa " + ",".join(dups[:3]) + " (run ortholog-screening first)"))
            continue
        if len({len(s) for _, s in recs}) > 1:
            skipped.append((gid, "sequences differ in length (not aligned)"))
            continue
        if len(recs) < args.min_taxa:
            skipped.append((gid, f"{len(recs)} taxa < --min-taxa {args.min_taxa}"))
            continue
        dt = data_type(recs)
        if dt == "empty":
            skipped.append((gid, "no residues"))
            continue
        dtypes.add(dt)
        kept[gid] = path
        taxa_all |= set(names)
    if len(dtypes) > 1:
        sys.exit("Error: the alignments mix DNA and protein; concatenate one data type at a time")
    if len(kept) < 2:
        sys.exit("Error: fewer than two usable alignments")
    dtype = dtypes.pop()

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for gid, path in kept.items():
            link = tmp / f"{gid}.fa"
            try:
                link.symlink_to(path.resolve())
            except OSError:
                shutil.copy(path, link)
        (tmp / "alignments.txt").write_text("".join(f"{gid}.fa\n" for gid in kept))
        run([args.phykit, "create_concatenation_matrix", "-a", "alignments.txt", "-p", "supermatrix"], log, cwd=tmp)
        shutil.copy(tmp / "supermatrix.fa", out / "supermatrix.fa")
        occ = (tmp / "supermatrix.occupancy").read_text().splitlines()
        part = (tmp / "supermatrix.partition").read_text().splitlines()
    with open(out / "occupancy.tsv", "w") as fh:
        fh.write("gene\ttaxa_present\ttaxa_missing\toccupancy\tmissing_taxa\n")
        for line in occ:
            if line.strip():
                f = line.split("\t")
                fh.write("\t".join([gene_id(Path(f[0]))] + f[1:]) + "\n")
    charsets = []
    for line in part:
        if "=" in line:
            name, rng = line.split(",", 1)[1].split("=")
            charsets.append((gene_id(Path(name.strip())), rng.strip()))
    (out / "partitions.nex").write_text("#nexus\nbegin sets;\n" + "".join(
        f"  charset {g} = {r};\n" for g, r in charsets) + "end;\n")
    sm_len = sum(len(s) for _, s in read_fasta(out / "supermatrix.fa")[:1])

    redo = ["-redo"] if args.redo else []
    seed = ["-seed", args.seed]

    def done(prefix, ext=".treefile"):
        if (Path(str(prefix) + ext)).exists() and not args.redo:
            with open(log, "a") as fh:
                fh.write(f"# reused {prefix}{ext} from an earlier run (use --redo to recompute)\n")
            return True
        return False

    # 2. ML tree with partition model and UFBoot
    concat = iq_dir / "concat"
    merge = "MERGE" in args.model.upper()
    cmd = [iqtree, "-s", out / "supermatrix.fa", "-p", out / "partitions.nex", "-m", args.model,
           "-B", args.bootstrap, "-T", args.threads, "--prefix", concat, *seed, *redo]
    if merge:
        cmd += ["--rcluster", f"{args.rcluster:g}"]
    if args.mset:
        cmd += ["-mset", args.mset]
    if not done(concat):
        print("IQ-TREE: maximum-likelihood tree with partition model and UFBoot ...", flush=True)
        run(cmd, log)
    scheme = Path(str(concat) + ".best_scheme.nex")
    if not scheme.exists():
        scheme = out / "partitions.nex"

    # 3. gene trees and concordance factors
    gene_trees_note = ""
    loci = None
    if not args.no_gcf:
        loci = out / "gene_trees.tre"
        if args.gene_trees:
            gtf = collect(Path(args.gene_trees), TREE_EXTS, "gene tree", args.tree_suffix)
            use = [g for g in kept if g in gtf]
            missing = [g for g in kept if g not in gtf]
            if len(use) < 2:
                sys.exit("Error: fewer than two gene trees match the alignments (check --tree-suffix)")
            with open(loci, "w") as fh:
                for g in use:
                    for t in read_trees(gtf[g]):
                        fh.write(to_newick(t) + "\n")
                        break
            gene_trees_note = f"{len(use)} supplied gene trees" + (f" ({len(missing)} alignments had none)"
                                                                     if missing else "")
        else:
            lp = iq_dir / "loci"
            if not done(lp):
                print("IQ-TREE: one tree per locus (-S) for gCF ...", flush=True)
                lcmd = [iqtree, "-s", out / "supermatrix.fa", "-S", out / "partitions.nex", "-T", args.threads,
                        "--prefix", lp, *seed, *redo]
                if args.mset:
                    lcmd += ["-mset", args.mset]
                run(lcmd, log)
            shutil.copy(str(lp) + ".treefile", loci)
            gene_trees_note = f"{len(kept)} locus trees inferred with IQ-TREE -S"
        gp = iq_dir / "gcf"
        if not done(gp, ".cf.stat"):
            run([iqtree, "-t", str(concat) + ".treefile", "--gcf", loci, "--prefix", gp, "-T", "1", *redo], log)
    if args.scfl > 0:
        sp = iq_dir / "scfl"
        if not done(sp, ".cf.stat"):
            print("IQ-TREE: likelihood-based site concordance factors (sCFL) ...", flush=True)
            scmd = [iqtree, "-te", str(concat) + ".treefile", "-s", out / "supermatrix.fa", "-p", scheme,
                    "--scfl", args.scfl, "--prefix", sp, "-T", args.threads, *seed, *redo]
            if scheme.name == "partitions.nex":
                scmd += ["-m", args.model.replace("+MERGE", "")]
            run(scmd, log)

    # 4. branch table
    branch_tree_file = (iq_dir / "gcf.cf.branch") if not args.no_gcf else (iq_dir / "scfl.cf.branch")
    ml = read_trees(str(concat) + ".treefile")[0]
    shutil.copy(str(concat) + ".treefile", out / "concat.treefile")
    gstat = read_cf_stat(iq_dir / "gcf.cf.stat") if not args.no_gcf else {}
    sstat = read_cf_stat(iq_dir / "scfl.cf.stat") if args.scfl > 0 else {}
    if branch_tree_file.exists():
        idtree = read_trees(branch_tree_file)[0]
    else:  # neither gCF nor sCF requested: number branches here
        idtree = read_trees(str(concat) + ".treefile")[0]
        k = len(idtree.tips())
        for nd in idtree.nodes():
            if nd.children and nd.parent is not None:
                k += 1
                nd.label = str(k)
    og = parse_taxa(args.outgroup)
    rooted_note = ""
    alln = frozenset(t.name for t in idtree.tips())
    if og:
        missing = [x for x in og if x not in alln]
        if missing:
            sys.exit(f"Error: outgroup taxa not in the tree: {', '.join(missing)}")
        try:
            idtree = reroot(idtree, set(og))
            ml = reroot(ml, set(og))
            rooted_note = "Rooted on " + ", ".join(og)
        except ValueError as e:
            rooted_note = f"Outgroup not monophyletic ({e}); midpoint rooted"
            idtree, ml = midpoint_root(idtree), midpoint_root(ml)
    else:
        idtree, ml = midpoint_root(idtree), midpoint_root(ml)
        rooted_note = "Midpoint rooted for display"
    (out / "concat.rooted.treefile").write_text(to_newick(ml) + "\n")

    node_of_id, clade_of = {}, {}
    ufb = {}
    mlsplits = {s: nd for s, nd in splits(ml).items()}
    for nd in idtree.nodes():
        if nd.parent is None or nd.is_tip() or not nd.label:
            continue
        b = nd.label
        if b in node_of_id:
            continue
        node_of_id[b] = id(nd)
        side = frozenset(t.name for t in nd.tips())
        clade = side
        if og and set(og) <= side:
            clade = alln - side
        elif not og and len(alln - side) < len(side):
            clade = alln - side
        clade_of[b] = clade
        ref = sorted(alln)[0]
        canon = alln - side if ref in side else side
        m = mlsplits.get(canon)
        ufb[b] = num(m.label.split("/")[-1]) if m is not None and m.label else None

    rows = []
    for b in sorted(node_of_id, key=lambda x: int(x) if x.isdigit() else x):
        g, s = gstat.get(b, {}), sstat.get(b, {})
        r = {"branch": b, "clade": " ".join(sorted(clade_of[b])), "n_taxa": len(clade_of[b]),
             "ufboot": ufb.get(b) if ufb.get(b) is not None else num(g.get("Label") or s.get("Label")),
             "length": num(g.get("Length") or s.get("Length")),
             "gCF": num(g.get("gCF")), "gDF1": num(g.get("gDF1")), "gDF2": num(g.get("gDF2")),
             "gDFP": num(g.get("gDFP")), "gN": num(g.get("gN")),
             "gDF1_N": num(g.get("gDF1_N")), "gDF2_N": num(g.get("gDF2_N")),
             "sCF": num(s.get("sCF")), "sDF1": num(s.get("sDF1")), "sDF2": num(s.get("sDF2")),
             "sN": num(s.get("sN")), "sDF1_N": num(s.get("sDF1_N")), "sDF2_N": num(s.get("sDF2_N"))}
        r["gDF_p"] = chisq_equal_p(r["gDF1_N"], r["gDF2_N"])
        r["sDF_p"] = chisq_equal_p(r["sDF1_N"], r["sDF2_N"])
        rows.append(r)
    for key in ("gDF", "sDF"):
        qs = bh([r[f"{key}_p"] for r in rows])
        for r, q in zip(rows, qs):
            r[f"{key}_q"] = q
    for r in rows:
        reasons = []
        if r["gCF"] is not None and max(r["gDF1"] or 0, r["gDF2"] or 0) > r["gCF"]:
            reasons.append("more gene trees support an alternative")
        if r["sCF"] is not None and max(r["sDF1"] or 0, r["sDF2"] or 0) > r["sCF"]:
            reasons.append("more sites support an alternative")
        if r["ufboot"] is not None and r["ufboot"] >= 95 and r["gCF"] is not None and r["gCF"] < 100 / 3:
            reasons.append("UFBoot >= 95 but gCF < 33%")
        if r["gDF_q"] is not None and r["gDF_q"] <= 0.05:
            reasons.append("unequal gene discordance (gDF1 vs gDF2)")
        r["flag"] = "; ".join(reasons)

    cols = ["branch", "clade", "n_taxa", "ufboot", "length", "gCF", "gDF1", "gDF2", "gDFP", "gN", "gDF_p", "gDF_q",
            "sCF", "sDF1", "sDF2", "sN", "sDF_p", "sDF_q", "flag"]
    fmtv = lambda v: "NA" if v is None else (f"{v:.4g}" if isinstance(v, float) else str(v))  # noqa: E731
    with open(out / "branch_support.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(cols)
        for r in rows:
            w.writerow([fmtv(r[c]) for c in cols])

    # annotated tree: UFBoot/gCF/sCF on each branch
    ann = read_trees(branch_tree_file)[0] if branch_tree_file.exists() else read_trees(str(concat) + ".treefile")[0]
    by_b = {r["branch"]: r for r in rows}
    for nd in ann.nodes():
        if nd.label in by_b:
            r = by_b[nd.label]
            f = lambda v: "NA" if v is None else f"{v:.4g}"  # noqa: E731
            nd.label = f"{f(r['ufboot'])}/{f(r['gCF'])}/{f(r['sCF'])}"
    if og:
        try:
            ann = reroot(ann, set(og))
        except ValueError:
            ann = midpoint_root(ann)
    else:
        ann = midpoint_root(ann)
    (out / "concordance.tre").write_text(to_newick(ann) + "\n")

    # model summary
    iq_report = Path(str(concat) + ".iqtree").read_text() if Path(str(concat) + ".iqtree").exists() else ""
    m = re.search(r"Best-fit model according to (\w+): (.+)", iq_report)
    n_parts = None
    if scheme.exists() and scheme.name != "partitions.nex":
        n_parts = scheme.read_text().count("charset")
    lnl = re.search(r"Log-likelihood of the tree: (-?[\d.]+)", iq_report)

    flagged = [r for r in rows if r["flag"]]
    lines = [f"Concatenation analysis of {len(kept)} {('protein' if dtype == 'AA' else 'nucleotide')} alignments "
             f"({len(taxa_all)} taxa, {sm_len:,} aligned sites)",
             f"PhyKIT v{pk_ver}; IQ-TREE v{iq_ver}",
             f"Model option: -m {args.model}" + (f" (rcluster {args.rcluster:g}%)" if merge else "")
             + (f", -mset {args.mset}" if args.mset else ""),
             (f"Partitions after merging: {n_parts} (from {len(kept)} genes)" if merge and n_parts else
              f"Partitions: {len(kept)}"),
             (f"Log-likelihood: {lnl.group(1)}" if lnl else ""),
             f"Gene trees for gCF: {gene_trees_note}" if gene_trees_note else "gCF: skipped",
             f"sCFL: {args.scfl} quartets per branch" if args.scfl > 0 else "sCFL: skipped",
             rooted_note, "",
             f"Internal branches: {len(rows)}; UFBoot >= 95: {sum((r['ufboot'] or 0) >= 95 for r in rows)}; "
             f"flagged: {len(flagged)}"]
    if skipped:
        lines.append(f"Skipped alignments: {len(skipped)} (see skipped_alignments.tsv)")
    lines.append("")
    for r in sorted(rows, key=lambda r: (r["gCF"] if r["gCF"] is not None else 101)):
        f = lambda v: "NA" if v is None else f"{v:.1f}"  # noqa: E731
        clade = r["clade"].split()
        cl = ", ".join(clade) if len(clade) <= 4 else ", ".join(clade[:4]) + f" +{len(clade) - 4}"
        lines.append(f"  branch {r['branch']:>4} ({cl}): UFBoot {f(r['ufboot'])}, gCF {f(r['gCF'])} "
                     f"(gDF1 {f(r['gDF1'])}, gDF2 {f(r['gDF2'])}, gDFP {f(r['gDFP'])}), sCF {f(r['sCF'])}"
                     + (f"  <- {r['flag']}" if r["flag"] else ""))
    summary = "\n".join(x for x in lines if x is not None) + "\n"
    (out / "summary.txt").write_text(summary)
    print(summary)
    with open(out / "skipped_alignments.tsv", "w") as fh:
        fh.write("gene\treason\n" + "".join(f"{g}\t{r}\n" for g, r in skipped))

    figure = not args.no_figure
    if figure:
        make_figure(idtree, rows, node_of_id, out / "concatenation_phylogeny", args.palette, rooted_note)

    # citations and methods
    keys = ["phykit", "iqtree3" if iq_major >= 3 else "iqtree2", "partition"]
    if args.model.upper().startswith("MFP") or "TEST" in args.model.upper():
        keys.append("modelfinder")
    if merge:
        keys.append("rcluster")
    if args.bootstrap:
        keys.append("ufboot")
    if not args.no_gcf or args.scfl:
        keys.append("cf2020")
    if args.scfl:
        keys.append("scfl")
    if any(r["gDF_q"] is not None or r["sDF_q"] is not None for r in rows):
        keys.append("bh1995")
    if figure:
        keys += ["ggpubfigs", "matplotlib"]
    (out / "citations.txt").write_text("Citations for this analysis (cite all that apply):\n\n"
                                       + "".join(f"- {REFS[k]}\n" for k in keys))
    iq_cite = "Wong et al. 2026" if iq_major >= 3 else "Minh et al. 2020"
    crit = m.group(1) if m else "BIC"
    parts = [f"A concatenated data matrix of {len(kept)} gene alignments ({sm_len:,} sites, {len(taxa_all)} taxa) "
             f"was constructed using PhyKIT v{pk_ver} (Steenwyk et al. 2021)."]
    if merge:
        parts.append(f"The maximum-likelihood phylogeny was inferred using IQ-TREE v{iq_ver} ({iq_cite}) with an "
                     "edge-linked proportional partition model (Chernomor et al. 2016), in which partitions with "
                     "similar models were merged and the best-fitting model for each merged partition was selected "
                     f"using ModelFinder (Kalyaanamoorthy et al. 2017) according to the {crit}, examining the top "
                     f"{args.rcluster:g}% of partition pairs with the relaxed clustering algorithm (Lanfear et al. 2014)"
                     + (f"; the best-fitting scheme had {n_parts} partitions." if n_parts else "."))
    elif args.model.upper().startswith("MFP"):
        parts.append(f"The maximum-likelihood phylogeny was inferred using IQ-TREE v{iq_ver} ({iq_cite}) with an "
                     "edge-linked proportional partition model with one partition per gene (Chernomor et al. 2016); "
                     "the best-fitting model for each partition was selected using ModelFinder (Kalyaanamoorthy "
                     f"et al. 2017) according to the {crit}.")
    else:
        parts.append(f"The maximum-likelihood phylogeny was inferred using IQ-TREE v{iq_ver} ({iq_cite}) with an "
                     f"edge-linked proportional partition model with one partition per gene (Chernomor et al. 2016) "
                     f"and the {args.model} model.")
    if args.mset:
        ms = args.mset.split(",")
        parts.append("Candidate substitution models were restricted to "
                     + (" and ".join(ms) if len(ms) <= 2 else ", ".join(ms[:-1]) + ", and " + ms[-1]) + ".")
    if args.bootstrap:
        parts.append(f"Bipartition support was assessed using {args.bootstrap:,} ultrafast bootstrap replicates "
                     "(Hoang et al. 2018).")
    cf = []
    if not args.no_gcf:
        src = ("gene trees" if args.gene_trees else "locus trees inferred separately for each gene")
        cf.append(f"gene concordance factors were calculated from {src}")
    if args.scfl:
        cf.append(f"likelihood-based site concordance factors were calculated from {args.scfl} quartets per branch "
                  "(Mo et al. 2023)")
    if cf:
        parts.append("To quantify genealogical concordance, " + " and ".join(cf) + " using IQ-TREE (Minh et al. 2020).")
        parts.append("For each branch, the frequencies of the two alternative topologies among discordant gene trees "
                     "and sites, which are expected to be equal under incomplete lineage sorting alone, were compared "
                     "with chi-square tests, and p-values were adjusted for multiple tests (Benjamini and Hochberg "
                     "1995).")
    if figure:
        parts.append("Figures were generated using matplotlib (Hunter 2007) with colorblind-friendly color palettes "
                     "from pypubfigs, the Python implementation of ggpubfigs (Steenwyk and Rokas 2021).")
    (out / "methods_draft.txt").write_text(" ".join(parts) + "\n")
    bib = Path(__file__).resolve().parent.parent / "references.bib"
    if bib.exists():
        shutil.copy(bib, out / "references.bib")


if __name__ == "__main__":
    main()
