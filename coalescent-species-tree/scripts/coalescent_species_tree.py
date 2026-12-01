#!/usr/bin/env python3
"""Infer a coalescent-based species tree from gene trees with ASTER (weighted ASTRAL or ASTRAL-IV),
and describe the gene-tree discordance behind every branch.

Steps
  1. Gene trees are read from a directory (one tree per file) or one multi-tree file. IQ-TREE labels
     such as 'SH-aLRT/UFBoot' are reduced to one support value. With --method astral4, branches below
     --collapse are contracted first.
  2. The species tree is inferred with weighted ASTRAL (hybrid weighting by gene-tree support and
     branch length; default) or ASTRAL-IV. Branch support is the local posterior probability.
  3. The species tree is rescored with unweighted ASTRAL-IV to get the quartet frequencies of the
     three resolutions of every branch. These give the polytomy test (H0: the three are equally
     frequent; a branch whose test is not rejected may be a real or soft polytomy) and a test of
     whether the two alternative resolutions are equally frequent, as expected under incomplete
     lineage sorting alone.
  4. Each gene tree is compared with the species tree (normalized Robinson-Foulds distance after
     pruning to shared taxa) to find unusually discordant genes.

Usage:
  coalescent_species_tree.py -t GENE_TREES [-o OUTDIR] [--outgroup TAXA] [-p THREADS]

Cite ggpubfigs (pypubfigs palettes): Steenwyk JL, Rokas A. 2021.
Microbiol Resour Announc 10(44):e00871-21. doi:10.1128/MRA.00871-21
"""
import argparse
import csv
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

TREE_EXTS = {".tre", ".tree", ".treefile", ".nwk", ".newick", ".contree", ".trees"}
STRIP_EXTS = TREE_EXTS | {".fa", ".fas", ".fasta", ".faa", ".fna", ".aln", ".mafft", ".clipkit", ".phy", ".phylip",
                          ".trim", ".trimmed", ".clean", ".filtered", ".msa"}

PALETTES = ["contrast_three", "zesty_four", "retro_four", "ibm_five", "nickel_five", "bright_seven",
            "vibrant_seven", "ito_seven", "wong_eight", "tol_eight", "viridis_eight", "cividis_eight",
            "muted_nine", "tableau_ten", "glasbey_twelve"]

# ---- citations (all verified against DOI records) -----------------------------
REFS = {
    "aster": ("Zhang C, Nielsen R, Mirarab S. 2025. ASTER: a package for large-scale phylogenomic reconstructions. "
              "Molecular Biology and Evolution 42(8):msaf172. https://doi.org/10.1093/molbev/msaf172"),
    "wastral": ("Zhang C, Mirarab S. 2022. Weighting by gene tree uncertainty improves accuracy of quartet-based "
                "species trees. Molecular Biology and Evolution 39(12):msac215. https://doi.org/10.1093/molbev/msac215"),
    "astral3": ("Zhang C, Rabiee M, Sayyari E, Mirarab S. 2018. ASTRAL-III: polynomial time species tree "
                "reconstruction from partially resolved gene trees. BMC Bioinformatics 19(S6):153. "
                "https://doi.org/10.1186/s12859-018-2129-y"),
    "localpp": ("Sayyari E, Mirarab S. 2016. Fast coalescent-based computation of local branch support from quartet "
                "frequencies. Molecular Biology and Evolution 33(7):1654-1668. https://doi.org/10.1093/molbev/msw079"),
    "polytomy": ("Sayyari E, Mirarab S. 2018. Testing for polytomies in phylogenetic species trees using quartet "
                 "frequencies. Genes 9(3):132. https://doi.org/10.3390/genes9030132"),
    "rf1981": ("Robinson DF, Foulds LR. 1981. Comparison of phylogenetic trees. Mathematical Biosciences "
               "53(1-2):131-147. https://doi.org/10.1016/0025-5564(81)90043-2"),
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


# ---- input -----------------------------------------------------------------------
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


def load_gene_trees(src: Path, suffix=None):
    """Return [(gene_id, Node)]."""
    if src.is_file():
        trees = read_trees(src)
        return [(f"tree{i + 1}", t) for i, t in enumerate(trees)]
    if not src.is_dir():
        sys.exit(f"Error: gene trees '{src}' not found")
    out, seen = [], set()
    for p in sorted(src.iterdir()):
        ok = p.name.endswith(suffix) if suffix else p.suffix.lower() in TREE_EXTS
        if not (p.is_file() and ok):
            continue
        gid = gene_id(p, suffix)
        if gid in seen:
            sys.exit(f"Error: two tree files map to gene ID '{gid}'. Use --tree-suffix to select one")
        seen.add(gid)
        ts = read_trees(p)
        if ts:
            out.append((gid, ts[0]))
    return out


def support_value(label):
    if not label:
        return None
    try:
        return float(label.split("/")[-1])
    except ValueError:
        return None


def collapse(root, threshold):
    """Contract internal branches with support below `threshold`."""
    n = 0
    for nd in reversed(root.nodes()):
        if nd.parent is None or nd.is_tip():
            continue
        s = support_value(nd.label)
        if s is not None and s < threshold:
            p = nd.parent
            i = p.children.index(nd)
            for c in nd.children:
                c.parent = p
            p.children[i:i + 1] = nd.children
            n += 1
    return n


def find_bin(user, names):
    for c in ([user] if user else names):
        if c and (shutil.which(c) or Path(c).is_file()):
            return c
    return None


def run(cmd, log):
    """Run a command. The command (without install paths) goes to `log`; its output to tool_output.log."""
    shown = [Path(str(cmd[0])).name] + [str(c) for c in cmd[1:]]
    with open(log, "a") as fh:
        fh.write("$ " + " ".join(shown) + "\n")
    tool_log = Path(log).with_name("tool_output.log")
    with open(tool_log, "a") as fh:
        fh.write("$ " + " ".join(shown) + "\n")
        fh.flush()
        res = subprocess.run(list(map(str, cmd)), stdout=fh, stderr=subprocess.STDOUT)
    if res.returncode != 0:
        sys.exit(f"Error: command failed (exit {res.returncode}); see {tool_log}\n  " + " ".join(shown))


def aster_version(binary):
    out = subprocess.run([binary, "-h"], capture_output=True, text=True)
    m = re.search(r"Version:\s*v?([\d.]+)", out.stdout + out.stderr)
    return m.group(1) if m else "unknown"


def parse_kv(label):
    if not label or "=" not in label:
        return {}
    kv = {}
    for x in label.strip("[]").split(";"):
        if "=" in x:
            k, v = x.split("=", 1)
            try:
                kv[k] = float(v)
            except ValueError:
                pass
    return kv


# ---- statistics ------------------------------------------------------------------
def chisq_p(obs, df):
    """Upper-tail chi-square probability for df = 1 or 2."""
    if df == 2:
        return math.exp(-obs / 2)
    return math.erfc(math.sqrt(obs / 2))


def polytomy_p(f1, f2, f3):
    n = f1 + f2 + f3
    if n <= 0:
        return None
    e = n / 3
    return chisq_p(sum((f - e) ** 2 / e for f in (f1, f2, f3)), 2)


def alt_equal_p(f2, f3):
    if f2 + f3 <= 0:
        return None
    return chisq_p((f2 - f3) ** 2 / (f2 + f3), 1)


def bh(pvals):
    idx = [i for i, p in enumerate(pvals) if p is not None]
    q = [None] * len(pvals)
    m, prev = len(idx), 1.0
    for rank, i in sorted(enumerate(sorted(idx, key=lambda j: pvals[j]), 1), key=lambda x: -x[0]):
        prev = min(prev, pvals[i] * m / rank)
        q[i] = prev
    return q


# ---- figure ----------------------------------------------------------------------
def clado_layout(root):
    pos = {}
    for i, t in enumerate(root.tips()):
        pos[id(t)] = [None, float(i)]

    def height(nd):
        return 0 if nd.is_tip() else 1 + max(height(c) for c in nd.children)

    H = height(root)

    def place(nd):
        for c in nd.children:
            place(c)
        if nd.is_tip():
            pos[id(nd)][0] = H
        else:
            ys = [pos[id(c)][1] for c in nd.children]
            pos[id(nd)] = [min(pos[id(c)][0] for c in nd.children) - 1, (min(ys) + max(ys)) / 2]

    place(root)
    return pos, H


def make_figure(root, rows, node_of, genes, out_base, palette, alpha, rooted_note, method_label):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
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
    gs = fig.add_gridspec(2, 2, width_ratios=[0.58, 0.42], height_ratios=[tree_h, 40], hspace=0.32, wspace=0.3)
    by_id = {r["branch"]: r for r in rows}
    soft = {r["branch"] for r in rows if r["polytomy_p"] is not None and r["polytomy_p"] > alpha}

    # A: species tree (cladogram) with local posterior probabilities
    ax = fig.add_subplot(gs[0, 0])
    pos, H = clado_layout(root)
    rid = {v: k for k, v in node_of.items()}
    for nd in root.nodes():
        x, y = pos[id(nd)]
        if nd.parent is not None:
            px = pos[id(nd.parent)][0]
            b = rid.get(id(nd))
            col = pal[1] if b in soft else "0.2"
            ax.plot([px, x], [y, y], color=col, lw=1.6 if b in soft else 0.8, solid_capstyle="butt",
                    ls=(0, (2, 1)) if b in soft else "-")
        if nd.children:
            ys = [pos[id(c)][1] for c in nd.children]
            ax.plot([x, x], [min(ys), max(ys)], color="0.2", lw=0.8)
    for t in tips:
        ax.text(H + 0.12, pos[id(t)][1], t.name, va="center", fontsize=4.5 if many else 6)
    for b, nid in node_of.items():
        nd = next((m for m in root.nodes() if id(m) == nid), None)
        if nd is None or nd.parent is None:
            continue
        r = by_id[b]
        x, y = pos[id(nd)]
        px = pos[id(nd.parent)][0]
        if not many and r["localPP"] is not None:
            ax.text((px + x) / 2, y - 0.15, f"{r['localPP']:.2f}", fontsize=4.8, ha="center", va="bottom",
                    color=pal[1] if b in soft else "0.3")
        ax.text(x - 0.05, y + 0.12, b, fontsize=4.2, ha="right", va="top", color=pal[0])
    longest = max(len(t.name) for t in tips)
    ax.set_xlim(-0.3, H + 0.3 + longest * 0.11 * max(1, H / 8))
    ax.set_ylim(n - 0.4, -1.0)
    ax.set_axis_off()
    ax.text(0.0, 1.0, f"{method_label}. Branch labels: local posterior probability;\nblue numbers are branch IDs"
            + (f"\n{rooted_note}" if rooted_note else ""), transform=ax.transAxes, fontsize=5, color="0.35",
            va="bottom")
    ax.legend(handles=[Line2D([], [], color=pal[1], lw=1.6, ls=(0, (2, 1)),
                              label=f"Polytomy not rejected (p > {alpha:g})")],
              fontsize=5.5, frameon=False, loc="lower left", bbox_to_anchor=(0, -0.06))
    ax.text(-0.04, 1.06, "A", transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")

    # B: per-gene discordance with the species tree
    axb = fig.add_subplot(gs[0, 1])
    vals = [g["nRF"] for g in genes if g["nRF"] is not None]
    if vals:
        mx = {g["max_RF"] for g in genes if g["nRF"] is not None}
        # same taxa in every tree: RF takes even values only (binary trees), so bin in steps of 2
        step = 2 / next(iter(mx)) if len(mx) == 1 and next(iter(mx)) > 0 else None
        bins = ([(i - 0.5) * step for i in range(int(round(1 / step)) + 2)] if step and step >= 1 / 20
                else [i / 20 for i in range(21)])
        axb.hist(vals, bins=bins, color=pal[0], edgecolor="white", linewidth=0.4)
        med = sorted(vals)[len(vals) // 2]
        axb.axvline(med, color="0.35", lw=0.7, ls="--")
        axb.text(med, axb.get_ylim()[1], f" median {med:.2f}", fontsize=5.5, color="0.35", va="top")
        axb.set_xlim(-0.03, 1.03)
        axb.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    axb.set_xlabel("Normalized RF distance, gene tree vs species tree")
    axb.set_ylabel("Gene trees")
    axb.set_box_aspect(1)
    for s in ("right", "top"):
        axb.spines[s].set_visible(False)
    axb.text(-0.3, 1.06, "B", transform=axb.transAxes, fontsize=10, fontweight="bold", va="bottom")

    # C: quartet frequencies of the three resolutions of each branch
    axc = fig.add_subplot(gs[1, :])
    bars = sorted([r for r in rows if r["q1"] is not None], key=lambda r: r["q1"])[:60]
    xs = range(len(bars))
    bottom = [0.0] * len(bars)
    for key, lab, col in (("q1", "Species-tree resolution (q1)", pal[0]), ("q2", "Alternative 1 (q2)", pal[2]),
                          ("q3", "Alternative 2 (q3)", pal[3])):
        v = [100 * (r[key] or 0) for r in bars]
        axc.bar(xs, v, bottom=bottom, color=col, width=0.8, label=lab)
        bottom = [b + x for b, x in zip(bottom, v)]
    axc.axhline(100 / 3, color="white", lw=0.8, ls="--")
    for i, r in enumerate(bars):
        if r["alt_q"] is not None and r["alt_q"] <= 0.05:
            axc.text(i, 101, "*", ha="center", va="bottom", fontsize=8, color=pal[1])
    axc.set_xticks(list(xs))
    axc.set_xticklabels([r["branch"] for r in bars], fontsize=5 if len(bars) > 30 else 6)
    for lab, r in zip(axc.get_xticklabels(), bars):
        if r["branch"] in soft:
            lab.set_color(pal[1])
    axc.set_xlim(-0.6, len(bars) - 0.4)
    axc.set_ylim(0, 108)
    axc.set_ylabel("Gene-tree quartets (%)")
    axc.set_xlabel("Branch ID (sorted by q1" + (", 60 lowest shown" if len(rows) > 60 else "") + ")")
    axc.legend(fontsize=5.5, frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0),
               handlelength=1, columnspacing=1.2)
    for s in ("right", "top"):
        axc.spines[s].set_visible(False)
    axc.text(-0.07, 1.06, "C", transform=axc.transAxes, fontsize=10, fontweight="bold", va="bottom")
    fig.text(0.99, 0.005, "Dashed line: 1/3 (polytomy expectation). * q2 and q3 differ (q ≤ 0.05)",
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


def clean_tree(root, keep_support=True):
    """Copy of a gene tree with one support value per internal branch and no tip-name quirks."""
    for nd in root.nodes():
        if nd.children:
            s = support_value(nd.label)
            nd.label = (f"{s:g}" if s is not None else "") if keep_support else ""
    return root


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-t", "--gene-trees", required=True,
                    help="directory of gene trees (one per file) or a file with one tree per line")
    ap.add_argument("--tree-suffix", help="only use tree files ending in this suffix (e.g., .treefile)")
    ap.add_argument("-o", "--outdir", default="coalescent_species_tree")
    ap.add_argument("-p", "--threads", type=int, default=1, help="threads for ASTER (default 1)")
    ap.add_argument("--method", choices=["wastral", "astral4"], default="wastral",
                    help="wastral: weighted ASTRAL, hybrid weighting (default); astral4: unweighted ASTRAL-IV")
    ap.add_argument("--collapse", type=float, default=None,
                    help="astral4 only: contract gene-tree branches with support below this value first")
    ap.add_argument("--mapping", help="file mapping gene-tree tip names to species (one 'tip species' pair per "
                    "line) for several individuals or copies per species")
    ap.add_argument("--outgroup", help="outgroup taxa (comma- or space-separated, or a file) to root the species tree")
    ap.add_argument("--alpha", type=float, default=0.05, help="polytomy-test significance level (default 0.05)")
    ap.add_argument("--more-rounds", action="store_true", help="more placement and subsampling rounds (ASTER -R)")
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument("--wastral", help="path to wastral (default: wastral on PATH)")
    ap.add_argument("--astral4", help="path to astral4 (default: astral4 on PATH)")
    ap.add_argument("--palette", default="ito_seven", help="pypubfigs palette with >= 4 colors (default ito_seven)")
    ap.add_argument("--no-figure", action="store_true")
    args = ap.parse_args()
    if args.palette not in PALETTES:
        sys.exit(f"Error: --palette must be a ggpubfigs/pypubfigs palette: {', '.join(PALETTES)}")
    if args.collapse is not None and args.method != "astral4":
        sys.exit("Error: --collapse applies to --method astral4; weighted ASTRAL uses support as weights instead")

    a4 = find_bin(args.astral4, ["astral4", "astral"])
    wa = find_bin(args.wastral, ["wastral"]) if args.method == "wastral" else None
    if a4 is None or (args.method == "wastral" and wa is None):
        sys.exit("Error: ASTER not found (needs astral4" + (" and wastral" if args.method == "wastral" else "")
                 + "). Install with: conda install -c bioconda aster")
    out = Path(args.outdir)
    (out / "aster").mkdir(parents=True, exist_ok=True)
    log = out / "commands.log"
    log.write_text("")
    (out / "tool_output.log").write_text("")

    genes = load_gene_trees(Path(args.gene_trees), args.tree_suffix)
    usable, skipped = [], []
    for gid, t in genes:
        names = [x.name for x in t.tips()]
        if len(set(names)) < 4:
            skipped.append((gid, f"{len(set(names))} taxa"))
            continue
        if len(set(names)) < len(names) and not args.mapping:
            skipped.append((gid, "duplicate tip names (use --mapping for several copies per species)"))
            continue
        usable.append((gid, clean_tree(t)))
    if len(usable) < 3:
        sys.exit(f"Error: {len(usable)} usable gene trees; at least 3 are needed")
    sups = [support_value(nd.label) for _, t in usable for nd in t.nodes() if nd.children and nd.parent is not None]
    sups = [s for s in sups if s is not None]
    has_support = len(sups) > 0
    scale = (100.0 if max(sups) > 1 else 1.0) if has_support else None
    has_len = all(nd.length is not None for _, t in usable for nd in t.nodes() if nd.parent is not None)

    n_collapsed = 0
    gt_file = out / "gene_trees.tre"
    with open(gt_file, "w") as fh:
        for gid, t in usable:
            fh.write(to_newick(t) + "\n")
    input_file = gt_file
    if args.collapse is not None:
        if not has_support:
            sys.exit("Error: --collapse needs gene trees with support values")
        input_file = out / "gene_trees.collapsed.tre"
        with open(input_file, "w") as fh:
            for gid, t in usable:
                c = parse_newick(to_newick(t))
                n_collapsed += collapse(c, args.collapse)
                fh.write(to_newick(c) + "\n")

    common = ["-t", args.threads, "--seed", args.seed]
    if args.mapping:
        common += ["-a", args.mapping]
    raw = out / "aster" / "species_tree.raw.tre"
    method_label = "ASTRAL-IV"
    mode_note = ""
    if args.method == "wastral":
        wcmd = [wa, *common, "-u", 2, "-o", raw]
        if not has_support:
            if not has_len:
                sys.exit("Error: gene trees have neither support values nor branch lengths; use --method astral4")
            wcmd += ["--mode", 3]
            mode_note = "length-only weighting (gene trees have no support values)"
        elif scale == 100.0:
            wcmd += ["-x", 100, "-n", 0]  # bootstrap-like support (UFBoot, standard bootstrap)
            mode_note = "hybrid weighting, support on a 0-100 scale"
        else:
            mode_note = "hybrid weighting, support on a 0-1 scale (range detected by wASTRAL)"
        if args.more_rounds:
            wcmd.append("-R")
        print("wASTRAL: species tree ...", flush=True)
        run(wcmd + [input_file], log)
        method_label = "Weighted ASTRAL"
        version = aster_version(wa)
    else:
        acmd = [a4, *common, "-u", 2, "-o", raw]
        if args.more_rounds:
            acmd.append("-R")
        print("ASTRAL-IV: species tree ...", flush=True)
        run(acmd + [input_file], log)
        version = aster_version(a4)

    sp = read_trees(raw)[0]
    # unweighted quartet frequencies on the same topology (for the polytomy test)
    topo = out / "aster" / "species_tree.topology.tre"
    topo.write_text(to_newick(parse_newick(to_newick(sp, labels=False, lengths=False)), labels=False,
                                lengths=False) + "\n")
    scored = out / "aster" / "species_tree.scored.tre"
    print("ASTRAL-IV: quartet frequencies on the species tree ...", flush=True)
    run([a4, *common, "-C", "-c", topo, "-u", 2, "-o", scored, input_file], log)
    sc = read_trees(scored)[0]

    alln = frozenset(t.name for t in sp.tips())
    ref = sorted(alln)[0]
    main_kv = {s: parse_kv(nd.label) for s, nd in splits(sp).items()}
    unw_kv = {s: parse_kv(nd.label) for s, nd in splits(sc).items()}

    og = parse_taxa(args.outgroup)
    rooted_note = ""
    disp = parse_newick(to_newick(sp))
    if og:
        miss = [x for x in og if x not in alln]
        if miss:
            sys.exit(f"Error: outgroup taxa not in the species tree: {', '.join(miss)}")
        try:
            disp = reroot(disp, set(og))
            rooted_note = "Rooted on " + ", ".join(og)
        except ValueError as e:
            rooted_note = f"Outgroup not monophyletic ({e}); root as output by ASTER"
    else:
        rooted_note = "Unrooted; drawn with the root ASTER output (pass --outgroup to root it)"
    ladderize(disp)

    # number branches in preorder on the display tree
    node_of, rows, k = {}, [], 0
    seen = set()
    for nd in disp.nodes():
        if nd.parent is None or nd.is_tip():
            continue
        side = frozenset(t.name for t in nd.tips())
        if len(side) < 2 or len(alln) - len(side) < 2:
            continue
        canon = alln - side if ref in side else side
        if canon in seen:
            continue
        seen.add(canon)
        k += 1
        b = str(k)
        node_of[b] = id(nd)
        clade = side if not (og and set(og) <= side) else alln - side
        if not og and len(alln - side) < len(side):
            clade = alln - side
        mk, uk = main_kv.get(canon, {}), unw_kv.get(canon, {})
        f1, f2, f3 = uk.get("f1"), uk.get("f2"), uk.get("f3")
        rows.append({
            "branch": b, "clade": " ".join(sorted(clade)), "n_taxa": len(clade),
            "localPP": mk.get("localPP", mk.get("pp1")), "length_CU": mk.get("CULength"),
            "q1_weighted" if args.method == "wastral" else "q1_main": mk.get("q1"),
            "q1": uk.get("q1"), "q2": uk.get("q2"), "q3": uk.get("q3"),
            "f1": f1, "f2": f2, "f3": f3, "localPP_unweighted": uk.get("localPP", uk.get("pp1")),
            "polytomy_p": polytomy_p(f1, f2, f3) if None not in (f1, f2, f3) else None,
            "alt_p": alt_equal_p(f2, f3) if None not in (f2, f3) else None,
            "_canon": canon,
        })
    for key in ("alt",):
        for r, q in zip(rows, bh([r[f"{key}_p"] for r in rows])):
            r[f"{key}_q"] = q
    for r in rows:
        notes = []
        if r["polytomy_p"] is not None and r["polytomy_p"] > args.alpha:
            notes.append(f"polytomy not rejected (p = {r['polytomy_p']:.3g})")
        if r["localPP"] is not None and r["localPP"] < 0.95:
            notes.append("localPP < 0.95")
        if r["q1"] is not None and max(r["q2"] or 0, r["q3"] or 0) > r["q1"]:
            notes.append("an alternative resolution is more frequent")
        if r["alt_q"] is not None and r["alt_q"] <= 0.05:
            notes.append("alternative resolutions unequal (q2 vs q3)")
        r["flag"] = "; ".join(notes)

    # species tree outputs: localPP labels, CU lengths
    for nd in disp.nodes():
        if nd.children and nd.parent is not None:
            kv = parse_kv(nd.label)
            v = kv.get("localPP", kv.get("pp1"))
            nd.label = f"{v:.4g}" if v is not None else ""
    (out / "species_tree.tre").write_text(to_newick(disp) + "\n")
    shutil.copy(raw, out / "species_tree.annotated.tre")

    # gene-tree discordance with the species tree
    gene_rows = []
    for gid, t in usable:
        tips = {x.name for x in t.tips()}
        if args.mapping:
            gene_rows.append({"gene": gid, "n_taxa": len(tips), "RF": None, "max_RF": None, "nRF": None})
            continue
        shared = tips & alln
        if len(shared) < 4:
            continue
        g = prune(parse_newick(to_newick(t)), shared)
        s = prune(parse_newick(to_newick(sp)), shared)
        gs_, ss_ = set(splits(g)), set(splits(s))
        rf = len(gs_ ^ ss_)
        gene_rows.append({"gene": gid, "n_taxa": len(shared), "RF": rf, "max_RF": 2 * (len(shared) - 3),
                          "nRF": rf / (2 * (len(shared) - 3)) if len(shared) > 3 else None,
                          "resolved_branches": len(gs_)})

    fmtv = lambda v: "NA" if v is None else (f"{v:.4g}" if isinstance(v, float) else str(v))  # noqa: E731
    qcol = "q1_weighted" if args.method == "wastral" else "q1_main"
    cols = ["branch", "clade", "n_taxa", "localPP", "length_CU", qcol, "q1", "q2", "q3", "f1", "f2", "f3",
            "localPP_unweighted", "polytomy_p", "alt_p", "alt_q", "flag"]
    with open(out / "branch_support.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(cols)
        for r in rows:
            w.writerow([fmtv(r.get(c)) for c in cols])
    with open(out / "gene_discordance.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["gene", "n_taxa", "resolved_branches", "RF", "max_RF", "nRF"])
        for g in sorted(gene_rows, key=lambda g: -(g["nRF"] or 0)):
            w.writerow([g["gene"], g["n_taxa"], fmtv(g.get("resolved_branches")), fmtv(g["RF"]), fmtv(g["max_RF"]),
                        fmtv(g["nRF"])])
    with open(out / "skipped_gene_trees.tsv", "w") as fh:
        fh.write("gene\treason\n" + "".join(f"{g}\t{r}\n" for g, r in skipped))

    soft = [r for r in rows if r["polytomy_p"] is not None and r["polytomy_p"] > args.alpha]
    nrfs = sorted(g["nRF"] for g in gene_rows if g["nRF"] is not None)
    lines = [f"{method_label} species tree from {len(usable)} gene trees ({len(alln)} taxa); ASTER v{version}",
             (f"Weighting: {mode_note}" if mode_note else
              (f"Gene-tree branches with support < {args.collapse:g} contracted: {n_collapsed}"
               if args.collapse is not None else "Unweighted; gene trees used as given")),
             rooted_note,
             f"Internal branches: {len(rows)}; localPP >= 0.95: {sum((r['localPP'] or 0) >= 0.95 for r in rows)}; "
             f"polytomy not rejected (p > {args.alpha:g}): {len(soft)}"]
    if nrfs:
        lines.append(f"Gene tree vs species tree normalized RF: median {nrfs[len(nrfs) // 2]:.2f}, "
                     f"range {nrfs[0]:.2f}-{nrfs[-1]:.2f}")
    if skipped:
        lines.append(f"Skipped gene trees: {len(skipped)} (see skipped_gene_trees.tsv)")
    lines.append("")
    for r in sorted(rows, key=lambda r: (r["q1"] if r["q1"] is not None else 2)):
        f = lambda v, d=2: "NA" if v is None else f"{v:.{d}f}"  # noqa: E731
        cl = r["clade"].split()
        cl = ", ".join(cl) if len(cl) <= 4 else ", ".join(cl[:4]) + f" +{len(cl) - 4}"
        lines.append(f"  branch {r['branch']:>3} ({cl}): localPP {f(r['localPP'])}, quartets "
                     f"{f(r['q1'])}/{f(r['q2'])}/{f(r['q3'])}, CU {f(r['length_CU'])}"
                     + (f"  <- {r['flag']}" if r["flag"] else ""))
    summary = "\n".join(lines) + "\n"
    (out / "summary.txt").write_text(summary)
    print(summary)

    figure = not args.no_figure
    if figure:
        make_figure(disp, rows, node_of, gene_rows, out / "coalescent_species_tree", args.palette, args.alpha,
                    rooted_note, method_label)

    keys = ["aster"] + (["wastral"] if args.method == "wastral" else []) + ["localpp", "polytomy"]
    if args.collapse is not None:
        keys.append("astral3")
    keys += ["rf1981", "bh1995"]
    if figure:
        keys += ["ggpubfigs", "matplotlib"]
    (out / "citations.txt").write_text("Citations for this analysis (cite all that apply):\n\n"
                                       + "".join(f"- {REFS[k]}\n" for k in keys))
    if args.method == "wastral":
        how = (f"weighted ASTRAL (Zhang and Mirarab 2022) as implemented in ASTER v{version} (Zhang et al. 2025), "
               + ("which weights gene-tree quartets by branch support and branch length (hybrid weighting)"
                  if has_support else "which weights gene-tree quartets by branch length"))
    else:
        how = f"ASTRAL-IV as implemented in ASTER v{version} (Zhang et al. 2025)"
    parts = [f"A coalescent-based species tree was inferred from {len(usable)} gene trees using {how}."]
    if args.collapse is not None:
        parts.append(f"Gene-tree branches with support below {args.collapse:g} were contracted before analysis "
                     "(Zhang et al. 2018).")
    parts.append("Branch support was assessed using local posterior probabilities (Sayyari and Mirarab 2016).")
    parts.append("Quartet frequencies of the three resolutions of each branch were obtained by scoring the species "
                 "tree with unweighted ASTRAL-IV and were used to test the null hypothesis that each branch is a "
                 f"polytomy (Sayyari and Mirarab 2018; alpha = {args.alpha:g}) and to compare the frequencies of the "
                 "two alternative resolutions with chi-square tests, adjusted for multiple tests (Benjamini and "
                 "Hochberg 1995).")
    parts.append("Discordance between each gene tree and the species tree was measured as the normalized "
                 "Robinson-Foulds distance (Robinson and Foulds 1981) after pruning to shared taxa.")
    if figure:
        parts.append("Figures were generated using matplotlib (Hunter 2007) with colorblind-friendly color palettes "
                     "from pypubfigs, the Python implementation of ggpubfigs (Steenwyk and Rokas 2021).")
    (out / "methods_draft.txt").write_text(" ".join(parts) + "\n")
    bib = Path(__file__).resolve().parent.parent / "references.bib"
    if bib.exists():
        shutil.copy(bib, out / "references.bib")


if __name__ == "__main__":
    main()
