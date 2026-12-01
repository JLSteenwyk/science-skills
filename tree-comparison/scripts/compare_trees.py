#!/usr/bin/env python3
"""Compare two phylogenies branch by branch and report where, and how strongly, they differ.

Both trees are pruned to their shared taxa. Every bipartition (branch) is classified as
  shared                 present in both trees
  conflict               absent from the other tree and incompatible with at least one of its branches
  unresolved_in_other    absent from the other tree but compatible with it (the other tree has a polytomy)
A conflict is 'strong' when the branch and the best-supported conflicting branch both have support at or
above the threshold of their tree (default 95 for percentages, 0.95 for probabilities). For each
conflict, the script names the smallest set of taxa (up to --max-movers) whose removal resolves it.

Robinson-Foulds and Kuhner-Felsenstein distances come from PhyKIT.

Usage:
  compare_trees.py TREE1 TREE2 [--names concatenation ASTRAL] [--outgroup taxa] [-o OUTDIR]

Cite PhyKIT: Steenwyk JL et al. 2021. Bioinformatics 37(16):2325-2331. doi:10.1093/bioinformatics/btab096
Cite ggpubfigs (pypubfigs palettes): Steenwyk JL, Rokas A. 2021.
Microbiol Resour Announc 10(44):e00871-21. doi:10.1128/MRA.00871-21
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PALETTES = ["contrast_three", "zesty_four", "retro_four", "ibm_five", "nickel_five", "bright_seven",
            "vibrant_seven", "ito_seven", "wong_eight", "tol_eight", "viridis_eight", "cividis_eight",
            "muted_nine", "tableau_ten", "glasbey_twelve"]

# ---- citations (all verified against DOI or PubMed records) ---------------------
REFS = {
    "phykit": ("Steenwyk JL, Buida TJ, Labella AL, Li Y, Shen X-X, Rokas A. 2021. PhyKIT: a broadly applicable "
               "UNIX shell toolkit for processing and analyzing phylogenomic data. Bioinformatics 37(16):2325-2331. "
               "https://doi.org/10.1093/bioinformatics/btab096"),
    "rf1981": ("Robinson DF, Foulds LR. 1981. Comparison of phylogenetic trees. Mathematical Biosciences "
               "53(1-2):131-147. https://doi.org/10.1016/0025-5564(81)90043-2"),
    "kf1994": ("Kuhner MK, Felsenstein J. 1994. A simulation comparison of phylogeny algorithms under equal and "
               "unequal evolutionary rates. Molecular Biology and Evolution 11(3):459-468. "
               "https://doi.org/10.1093/oxfordjournals.molbev.a040126"),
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


# ---- support values -------------------------------------------------------------
def support_of(label: str, field):
    """Branch support from an internal label.
    Plain numbers ('97', '0.98'); IQ-TREE 'a/b[/c]' (default: the last value, or 1-based `field`);
    ASTRAL-style '[...;localPP=0.99;...]' (localPP, then pp1)."""
    if not label:
        return None
    lab = label.strip()
    if "=" in lab:
        kv = dict(x.split("=", 1) for x in lab.strip("[]").split(";") if "=" in x)
        for k in ("localPP", "pp1"):
            if k in kv:
                try:
                    return float(kv[k])
                except ValueError:
                    return None
        return None
    parts = lab.split("/")
    try:
        return float(parts[-1] if field is None else parts[field - 1])
    except (ValueError, IndexError):
        return None


def scale_of(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    return 100.0 if max(vals) > 1.0 else 1.0


# ---- comparison -----------------------------------------------------------------
def _resolved(a, others, alln, drop):
    """True if split `a` is trivial or compatible with every split in `others` after removing `drop`."""
    n2 = alln - drop
    a2 = a - drop
    if len(a2) < 2 or len(n2 - a2) < 2:
        return True
    for t in others:
        t2 = t - drop
        if len(t2) < 2 or len(n2 - t2) < 2:
            continue
        if not compatible(a2, t2, n2):
            return False
    return True


def minimal_drops(test, cand, max_k, limit=8):
    """All smallest taxon sets (size <= max_k) from `cand` for which test(set) is True."""
    from itertools import combinations
    for k in range(1, max_k + 1):
        hits = [d for d in combinations(sorted(cand), k) if test(set(d))]
        if hits:
            return hits[:limit]
    return None


def explain(split, other_splits, alln, max_k):
    """Smallest taxon sets whose removal dissolves the conflict between `split` and the other tree:
    afterwards the split is trivial or compatible with every split of the other tree, and every
    conflicting split of the other tree is trivial or compatible with `split`."""
    conflicts = [t for t in other_splits if not compatible(split, t, alln)]
    if not conflicts:
        return ()
    cand = set()
    for t in conflicts:
        for part in (split & t, split - t, t - split, alln - split - t):
            if len(part) <= max_k:
                cand |= part
    if not cand:
        return None
    return minimal_drops(lambda d: _resolved(split, other_splits, alln, d)
                         and all(_resolved(t, [split], alln, d) for t in conflicts), cand, max_k)


def agreement_drops(s1, s2, alln, max_k, conflict_rows):
    """Smallest taxon sets whose removal leaves no conflict between the two trees."""
    cand = set()
    for r in conflict_rows:
        side = r["_split"]
        small = side if len(side) <= len(alln) / 2 else alln - side
        cand |= small
    if not cand:
        return ()
    if len(cand) > 40:  # keep the search fast; large conflicts are not explained by a few taxa
        return None
    l1, l2 = list(s1), list(s2)
    return minimal_drops(lambda d: all(_resolved(a, l2, alln, d) for a in l1), cand, max_k)


def clade_name(side, alln, outgroup, root_sides):
    """Describe a bipartition as a clade: the side without the outgroup when one is given,
    otherwise the smaller side."""
    other = alln - side
    if outgroup:
        og = set(outgroup) & alln
        if og <= side:
            side = other
        elif not og <= other:
            pass
    elif len(other) < len(side):
        side = other
    return side


def short(names, n=4):
    names = sorted(names)
    return ", ".join(names) if len(names) <= n else ", ".join(names[:n]) + f" +{len(names) - n}"


def compare(t1, t2, args):
    s1, s2 = splits(t1), splits(t2)
    alln = frozenset(t.name for t in t1.tips())
    sup1 = {k: support_of(v.label, args.support_field) for k, v in s1.items()}
    sup2 = {k: support_of(v.label, args.support_field) for k, v in s2.items()}
    sc1, sc2 = scale_of(sup1.values()), scale_of(sup2.values())
    th1 = args.strong1 if args.strong1 is not None else (None if sc1 is None else 0.95 * sc1)
    th2 = args.strong2 if args.strong2 is not None else (None if sc2 is None else 0.95 * sc2)
    rows = []
    for which, mine, other, msup, osup, mth, oth in (
            (1, s1, s2, sup1, sup2, th1, th2), (2, s2, s1, sup2, sup1, th2, th1)):
        for sp in mine:
            in_other = sp in other
            if which == 2 and in_other:
                continue  # shared splits are reported once
            conflicts = [t for t in other if not compatible(sp, t, alln)]
            # a tree without any support values (e.g., a published reference topology) counts as fixed
            strong_self = mth is None or (msup[sp] is not None and msup[sp] >= mth)
            strong_conf = [t for t in conflicts if oth is None or (osup[t] is not None and osup[t] >= oth)]
            if in_other:
                status = "shared"
            elif conflicts:
                status = "conflict"
            else:
                status = "unresolved_in_other"
            movers = explain(sp, list(other), alln, args.max_movers) if status == "conflict" else ()
            clade = clade_name(sp, alln, args.outgroup, None)
            best_conf = max(conflicts, key=lambda t: (osup[t] if osup[t] is not None else -1), default=None)
            rows.append({
                "branch_in": "both" if in_other else args.names[which - 1],
                "status": status,
                "clade": " ".join(sorted(clade)),
                "n_taxa": len(clade),
                f"support_{args.names[0]}": (msup[sp] if which == 1 else osup.get(sp)) if (which == 1 or in_other) else None,
                f"support_{args.names[1]}": (sup2.get(sp) if which == 1 else msup[sp]),
                "strong_conflict": bool(status == "conflict" and strong_self and strong_conf),
                "n_conflicting_branches": len(conflicts),
                "max_conflicting_support": (osup[best_conf] if best_conf is not None else None),
                "conflicting_clade": (" ".join(sorted(clade_name(best_conf, alln, args.outgroup, None)))
                                      if best_conf is not None else ""),
                "moving_taxa": ("" if not movers else " | ".join(" ".join(m) for m in movers))
                               if status == "conflict" else "",
                "_split": sp, "_tree": which,
            })
    return rows, (sc1, sc2, th1, th2), s1, s2


# ---- figure ---------------------------------------------------------------------
def layout(root, order=None):
    """Cladogram coordinates: tips on y = 0..n-1 (top to bottom), x = depth with aligned tips."""
    pos = {}
    tips = root.tips()
    for i, t in enumerate(tips):
        pos[id(t)] = [None, i]

    def height(nd):
        return 0 if nd.is_tip() else 1 + max(height(c) for c in nd.children)

    H = height(root)

    def place(nd, depth):
        for c in nd.children:
            place(c, depth + 1)
        if nd.is_tip():
            pos[id(nd)][0] = H
        else:
            ys = [pos[id(c)][1] for c in nd.children]
            pos[id(nd)] = [min(pos[id(c)][0] for c in nd.children) - 1, (min(ys) + max(ys)) / 2]

    place(root, 0)
    return pos, H


def rotate_to_match(root, target_y):
    """Order children of each node by the mean y of their tips in the other tree."""
    def key(nd):
        ys = [target_y[t.name] for t in nd.tips() if t.name in target_y]
        return sum(ys) / len(ys) if ys else 0
    for nd in root.nodes():
        nd.children.sort(key=key)


def draw_tree(ax, root, pos, H, colors, widths, mirror=False, offset=0.0, labels=None):
    X = (lambda x: -x) if mirror else (lambda x: x)  # noqa: E731
    for nd in root.nodes():
        x, y = pos[id(nd)]
        if nd.parent is not None:
            px = pos[id(nd.parent)][0]
            ax.plot([X(px), X(x)], [y, y], color=colors.get(id(nd), "0.35"), lw=widths.get(id(nd), 0.8),
                    solid_capstyle="butt", zorder=2 if id(nd) in colors else 1)
            if labels and id(nd) in labels:
                ax.text(X((px + x) / 2), y - 0.12, labels[id(nd)], fontsize=5, ha="center", va="bottom",
                        color=colors.get(id(nd), "0.3"), zorder=3)
        if nd.children:
            ys = [pos[id(c)][1] for c in nd.children]
            ax.plot([X(x), X(x)], [min(ys), max(ys)], color="0.35", lw=0.8, zorder=1)


def make_figure(t1, t2, rows, args, out_base, scales):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    try:
        from pypubfigs import friendly_pal, theme_simple
        theme_simple(base_size=7)
        pal = friendly_pal(args.palette)
    except ImportError:
        sys.stderr.write("Warning: pypubfigs not installed; using the ggpubfigs ito_seven hex codes.\n"
                         "Install with: pip install pypubfigs\n")
        pal = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#56B4E9", "#E69F00", "#F0E442"]
    if len(pal) < 3:
        sys.exit("Error: --palette needs at least three colors, e.g. ito_seven")
    plt.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "none", "font.size": 7})
    strong_c, weak_c, unres_c = pal[1], pal[0], pal[2]

    ladderize(t1)
    pos1, H1 = layout(t1)
    y1 = {t.name: pos1[id(t)][1] for t in t1.tips()}
    rotate_to_match(t2, y1)
    pos2, H2 = layout(t2)

    by_split = {(r["_tree"], r["_split"]): r for r in rows}
    by_split.update({(2, r["_split"]): r for r in rows if r["status"] == "shared"})
    alln = frozenset(y1)

    def styles(tree, which):
        cols, wid, labs = {}, {}, {}
        ref = sorted(alln)[0]
        for nd in tree.nodes():
            if nd.parent is None or nd.is_tip():
                continue
            side = frozenset(t.name for t in nd.tips())
            if len(side) < 2 or len(alln) - len(side) < 2:
                continue
            canon = alln - side if ref in side else side
            r = by_split.get((which, canon))
            if r is None:
                continue
            sup = support_of(nd.label, args.support_field)
            if r["status"] == "shared":
                if sup is not None:
                    labs[id(nd)] = f"{sup:.2f}".rstrip("0").rstrip(".") if scales[which - 1] == 1.0 else f"{sup:.0f}"
                continue
            cols[id(nd)] = strong_c if r["strong_conflict"] else (weak_c if r["status"] == "conflict" else unres_c)
            wid[id(nd)] = 2.2
            if sup is not None:
                labs[id(nd)] = f"{sup:.2f}".rstrip("0").rstrip(".") if scales[which - 1] == 1.0 else f"{sup:.0f}"
        return cols, wid, labs

    c1, w1, l1 = styles(t1, 1)
    c2, w2, l2 = styles(t2, 2)
    for t, labs in ((t1, l1), (t2, l2)):  # the two root branches are one unrooted branch: label it once
        if len(t.children) == 2:
            small = min(t.children, key=lambda c: len(c.tips()))
            labs.pop(id(small), None)
    agree = getattr(args, "_agree", None)
    movers = set(agree[0]) if agree and len(agree) == 1 else set()  # highlight only an unambiguous answer

    n = len(alln)
    longest = max(len(x) for x in alln)
    mm = 1 / 25.4
    fig = plt.figure(figsize=(180 * mm, max(60, 5.5 * n + 28) * mm))
    lab_mm = 1.45 * longest + 3  # 6-pt labels are about 1.2 mm per character
    tree_mm = max(25.0, (180 - 2 * lab_mm - 14) / 2)
    gs = fig.add_gridspec(1, 5, width_ratios=[tree_mm, lab_mm, 14, lab_mm, tree_mm], wspace=0)
    ax1, axl1, axm, axl2, ax2 = (fig.add_subplot(gs[0, i]) for i in range(5))
    draw_tree(ax1, t1, pos1, H1, c1, w1, labels=l1)
    draw_tree(ax2, t2, pos2, H2, c2, w2, mirror=True, labels=l2)
    y2 = {t.name: pos2[id(t)][1] for t in t2.tips()}
    texts = {}
    for name in alln:
        mv = name in movers
        kw = dict(va="center", fontsize=6, color=strong_c if mv else "0.1", fontweight="bold" if mv else "normal")
        texts[name] = (axl1.text(0.03, y1[name], name, ha="left", **kw),
                       axl2.text(0.97, y2[name], name, ha="right", **kw))
    for a in (ax1, axl1, axm, axl2, ax2):
        a.set_ylim(n - 0.5, -0.8)
        a.set_axis_off()
    for a in (axl1, axm, axl2):
        a.set_xlim(0, 1)
    # connectors run from the end of each left label to the start of the matching right label
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    inv = axm.transData.inverted()
    x_left = max(inv.transform(ta.get_window_extent(rend))[1][0] for ta, _ in texts.values())
    x_right = min(inv.transform(tb.get_window_extent(rend))[0][0] for _, tb in texts.values())
    pad = 0.1 * (x_right - x_left)
    for name in alln:
        mv = name in movers
        axm.plot([x_left + pad, x_right - pad], [y1[name], y2[name]], color=strong_c if mv else "0.7",
                 lw=0.9 if mv else 0.5, clip_on=False)
    ax1.set_xlim(-0.3, H1 + 0.1)
    ax2.set_xlim(-H2 - 0.1, 0.3)
    ax1.set_title(args.names[0], fontsize=8, fontweight="bold", loc="left")
    ax2.set_title(args.names[1], fontsize=8, fontweight="bold", loc="right")
    handles = [Line2D([], [], color="0.35", lw=0.8, label="Branch in both trees"),
               Line2D([], [], color=strong_c, lw=2.2, label="Conflict, well supported in both trees"),
               Line2D([], [], color=weak_c, lw=2.2, label="Conflict, weakly supported in at least one tree"),
               Line2D([], [], color=unres_c, lw=2.2, label="Unresolved (polytomy) in the other tree")]
    fig.legend(handles=handles, fontsize=5.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 0.06),
               ncol=2, handlelength=1.6)
    if agree:
        txt = ("Removing " + " or ".join("{" + ", ".join(d) + "}" for d in agree)
               + " makes the two topologies agree")
        fig.text(0.5, 0.075, txt, ha="center", fontsize=6, color=strong_c if movers else "0.25")
    fig.savefig(out_base.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
    fig.savefig(out_base.with_suffix(".png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---- PhyKIT ---------------------------------------------------------------------
def pk(phykit, *args):
    res = subprocess.run([phykit, *map(str, args), "--json"], capture_output=True, text=True)
    if res.returncode != 0:
        msg = (res.stderr.strip() or res.stdout.strip()).splitlines()
        raise RuntimeError(msg[-1] if msg else f"exit {res.returncode}")
    out = res.stdout
    return json.loads(out[out.find("{"):])


def phykit_version(phykit):
    try:
        out = subprocess.run([phykit, "--version"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        sys.exit(f"Error: PhyKIT not found ('{phykit}'). Install with: pip install -U phykit (Python >= 3.12)")
    for line in out.splitlines():
        if line.strip().lower().startswith("version"):
            return line.split(":", 1)[1].strip()
    return "unknown"


def parse_taxa(value):
    if not value:
        return []
    p = Path(value)
    if p.is_file():
        return p.read_text().split()
    return [x for x in value.replace(",", " ").split() if x]


def fmt(v):
    if v is None:
        return "NA"
    return f"{v:g}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree1")
    ap.add_argument("tree2")
    ap.add_argument("--names", nargs=2, default=["tree1", "tree2"], metavar=("NAME1", "NAME2"),
                    help="short names for the two trees, used in tables and the figure")
    ap.add_argument("--outgroup", help="outgroup taxa (comma- or space-separated, or a file) used to root both trees "
                    "for the figure and to name clades")
    ap.add_argument("--support-field", type=int, default=None,
                    help="for labels such as 'SH-aLRT/UFBoot' or 'UFBoot/gCF/sCF', the 1-based field to use "
                         "(default: the last field)")
    ap.add_argument("--strong1", type=float, help="support threshold for tree 1 (default 95, or 0.95 for 0-1 support)")
    ap.add_argument("--strong2", type=float, help="support threshold for tree 2 (default 95, or 0.95 for 0-1 support)")
    ap.add_argument("--max-movers", type=int, default=2, help="largest set of moving taxa to search for (default 2)")
    ap.add_argument("-o", "--outdir", default="tree_comparison")
    ap.add_argument("--phykit", default="phykit", help="path to phykit (default: phykit on PATH)")
    ap.add_argument("--palette", default="ito_seven", help="pypubfigs palette with >= 3 colors (default ito_seven)")
    ap.add_argument("--no-figure", action="store_true")
    args = ap.parse_args()
    if args.palette not in PALETTES:
        sys.exit(f"Error: --palette must be a ggpubfigs/pypubfigs palette: {', '.join(PALETTES)}")
    if args.names[0] == args.names[1]:
        sys.exit("Error: --names must differ")
    args.outgroup = parse_taxa(args.outgroup)

    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    version = phykit_version(args.phykit)

    trees = []
    for path in (args.tree1, args.tree2):
        try:
            ts = read_trees(path)
        except (OSError, ValueError) as e:
            sys.exit(f"Error: cannot read tree '{path}': {e}")
        if not ts:
            sys.exit(f"Error: no tree in '{path}'")
        if len(ts) > 1:
            sys.stderr.write(f"Warning: '{path}' holds {len(ts)} trees; using the first\n")
        names = [t.name for t in ts[0].tips()]
        dup = sorted({x for x in names if names.count(x) > 1})
        if dup:
            sys.exit(f"Error: '{path}' has duplicate tip names: {', '.join(dup[:5])}")
        trees.append(ts[0])
    tips1 = {t.name for t in trees[0].tips()}
    tips2 = {t.name for t in trees[1].tips()}
    shared = tips1 & tips2
    if len(shared) < 4:
        sys.exit(f"Error: the trees share {len(shared)} taxa; at least 4 are needed")
    t1, t2 = prune(trees[0], shared), prune(trees[1], shared)

    # root both trees the same way (affects the figure and clade names only, not the comparison)
    notes = []
    og = [x for x in args.outgroup if x in shared]
    if args.outgroup and not og:
        sys.exit("Error: no outgroup taxon is shared by both trees")
    rooted_on = ""
    if og:
        for i, t in enumerate((t1, t2)):
            try:
                new = reroot(t, set(og))
                if i == 0:
                    t1 = new
                else:
                    t2 = new
            except ValueError as e:  # fall back to the first outgroup taxon, which is always a valid root
                new = reroot(t, {og[0]})
                if i == 0:
                    t1 = new
                else:
                    t2 = new
                notes.append(f"{args.names[i]}: {e}; drawn rooted on {og[0]}")
        rooted_on = "outgroup " + ", ".join(og)
    else:
        t1 = midpoint_root(t1)
        side = min((frozenset(t.name for t in c.tips()) for c in t1.children), key=len)
        try:
            t2 = reroot(t2, set(side))
            rooted_on = f"{args.names[0]} midpoint root (or as given), matched in {args.names[1]}"
        except ValueError:
            rooted_on = f"{args.names[0]} midpoint root (or as given); {args.names[1]} as given"

    rows, (sc1, sc2, th1, th2), s1, s2 = compare(t1, t2, args)
    import csv
    cols = ["branch_in", "status", "strong_conflict", "clade", "n_taxa", f"support_{args.names[0]}",
            f"support_{args.names[1]}", "n_conflicting_branches", "max_conflicting_support", "conflicting_clade",
            "moving_taxa"]
    order = {"conflict": 0, "unresolved_in_other": 1, "shared": 2}
    rows.sort(key=lambda r: (order[r["status"]], not r["strong_conflict"], r["branch_in"], r["n_taxa"], r["clade"]))
    with open(out / "branch_comparison.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(cols)
        for r in rows:
            w.writerow([fmt(r[c]) if isinstance(r[c], float) or r[c] is None else r[c] for c in cols])
    diffs = [r for r in rows if r["status"] != "shared"]
    with open(out / "differences.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(cols)
        for r in diffs:
            w.writerow([fmt(r[c]) if isinstance(r[c], float) or r[c] is None else r[c] for c in cols])

    # distances from PhyKIT on the pruned trees
    with tempfile.TemporaryDirectory() as tmp:
        p1, p2 = Path(tmp) / "tree1.tre", Path(tmp) / "tree2.tre"
        p1.write_text(to_newick(t1, labels=False) + "\n")
        p2.write_text(to_newick(t2, labels=False) + "\n")
        try:
            rf = pk(args.phykit, "robinson_foulds_distance", p1, p2)
        except Exception as e:  # noqa: BLE001
            rf = None
            notes.append(f"PhyKIT robinson_foulds_distance failed: {e}")
        has_len = all(nd.length is not None for t in (t1, t2) for nd in t.nodes() if nd.parent is not None)
        kf = None
        if has_len:
            try:
                kf = pk(args.phykit, "kuhner_felsenstein_distance", p1, p2)
            except Exception as e:  # noqa: BLE001
                notes.append(f"PhyKIT kuhner_felsenstein_distance failed: {e}")
    (out / f"{args.names[0]}.pruned.tre").write_text(to_newick(t1) + "\n")
    (out / f"{args.names[1]}.pruned.tre").write_text(to_newick(t2) + "\n")

    conflict_rows = [r for r in rows if r["status"] == "conflict"]
    agree = agreement_drops(set(s1), set(s2), frozenset(shared), args.max_movers, conflict_rows)
    args._agree = agree
    n = len(shared)
    u1 = [r for r in rows if r["branch_in"] == args.names[0]]
    u2 = [r for r in rows if r["branch_in"] == args.names[1]]
    n_shared = sum(r["status"] == "shared" for r in rows)
    own_rf = len(u1) + len(u2)
    if rf is not None and int(rf["plain_rf"]) != own_rf:
        notes.append(f"PhyKIT RF ({rf['plain_rf']}) differs from the split count ({own_rf}); check for polytomies")
    strong = [r for r in rows if r["strong_conflict"]]

    lines = [f"Tree comparison: {args.names[0]} ({args.tree1}) vs {args.names[1]} ({args.tree2})", "",
             f"Taxa: {len(tips1)} in {args.names[0]}, {len(tips2)} in {args.names[1]}, {n} shared"]
    if tips1 - shared:
        lines.append(f"  only in {args.names[0]} (pruned): {', '.join(sorted(tips1 - shared))}")
    if tips2 - shared:
        lines.append(f"  only in {args.names[1]} (pruned): {', '.join(sorted(tips2 - shared))}")
    lines += [f"Internal branches: {len(s1)} in {args.names[0]}, {len(s2)} in {args.names[1]} "
              f"(a fully resolved tree has {n - 3}); {n_shared} shared",
              f"Branches only in {args.names[0]}: {len(u1)} "
              f"({sum(r['status'] == 'conflict' for r in u1)} conflicting, "
              f"{sum(r['status'] == 'unresolved_in_other' for r in u1)} unresolved in {args.names[1]})",
              f"Branches only in {args.names[1]}: {len(u2)} "
              f"({sum(r['status'] == 'conflict' for r in u2)} conflicting, "
              f"{sum(r['status'] == 'unresolved_in_other' for r in u2)} unresolved in {args.names[0]})"]
    if rf is not None:
        lines.append(f"Robinson-Foulds distance (PhyKIT): {rf['plain_rf']} (normalized {rf['normalized_rf']})")
    if kf is not None:
        lines.append(f"Kuhner-Felsenstein distance (PhyKIT): {kf['plain_kf']} (normalized {kf['normalized_kf']}); "
                     "meaningful only if both trees have branch lengths in the same units")
    thr = lambda th, sc: "none (no support values; every branch treated as supported)" if th is None else f"{th:g}"  # noqa: E731
    lines += [f"Support thresholds for a strong conflict: {args.names[0]} {thr(th1, sc1)}, "
              f"{args.names[1]} {thr(th2, sc2)}",
              f"Strongly supported conflicts: {len(strong)}",
              ("Taxa whose removal makes the topologies agree: "
               + ("none needed" if agree == () else
                  "no set of up to %d taxa" % args.max_movers if agree is None else
                  " or ".join("{" + ", ".join(d) + "}" for d in agree))),
              f"Rooting for the figure and clade names: {rooted_on}", ""]
    if diffs:
        lines.append("Differences (clade: support here / best conflicting support in the other tree; moving taxa):")
        for r in diffs:
            here = r[f"support_{r['branch_in']}"]
            tag = "STRONG " if r["strong_conflict"] else ""
            what = ("conflicts with " + (r["conflicting_clade"] or "?") + f" (support {fmt(r['max_conflicting_support'])})"
                    if r["status"] == "conflict" else "unresolved in the other tree")
            mv = f"; moving: {r['moving_taxa']}" if r["moving_taxa"] else ""
            lines.append(f"  {tag}[{r['branch_in']}] ({short(r['clade'].split())}) support {fmt(here)}, {what}{mv}")
    else:
        lines.append("The two trees have the same topology on the shared taxa.")
    if notes:
        lines += ["", "Notes:"] + [f"  {x}" for x in notes]
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    figure = not args.no_figure
    if figure:
        make_figure(t1, t2, rows, args, out / "tree_comparison", (sc1, sc2))

    keys = ["phykit", "rf1981"] + (["kf1994"] if kf is not None else []) + (["ggpubfigs", "matplotlib"] if figure else [])
    (out / "citations.txt").write_text("Citations for this analysis (cite all that apply):\n\n"
                                       + "".join(f"- {REFS[k]}\n" for k in keys))
    parts = [f"Topologies were compared after pruning both trees to the {n} taxa they share. "
             f"Robinson-Foulds distances (Robinson and Foulds 1981)"
             + (" and Kuhner-Felsenstein branch-score distances (Kuhner and Felsenstein 1994)" if kf is not None else "")
             + f" were calculated using PhyKIT v{version} (Steenwyk et al. 2021)."]
    if th1 is not None or th2 is not None:
        parts.append("Each bipartition present in only one tree was classified as conflicting when it was incompatible "
                     "with at least one bipartition of the other tree, or as unresolved otherwise, and conflicts were "
                     f"considered well supported when both conflicting bipartitions had support of at least "
                     f"{thr(th1, sc1)} ({args.names[0]}) and {thr(th2, sc2)} ({args.names[1]}).")
    parts.append(f"The trees differed at {own_rf} bipartitions (normalized Robinson-Foulds distance "
                 f"{rf['normalized_rf'] if rf else 'NA'}), {len(strong)} of which were well-supported conflicts.")
    if figure:
        parts.append("Figures were generated using matplotlib (Hunter 2007) with colorblind-friendly color palettes "
                     "from pypubfigs, the Python implementation of ggpubfigs (Steenwyk and Rokas 2021).")
    (out / "methods_draft.txt").write_text(" ".join(parts) + "\n")
    bib = Path(__file__).resolve().parent.parent / "references.bib"
    if bib.exists():
        shutil.copy(bib, out / "references.bib")


if __name__ == "__main__":
    main()
