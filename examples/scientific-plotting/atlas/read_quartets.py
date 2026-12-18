"""Read rendered labels and geometry against source trees and partitions. No plotting imports."""

import collections
import csv
import math
import re
import sys
from pathlib import Path

import pymupdf as pdf

base = Path(sys.argv[1])
root = Path(__file__).resolve().parents[2]
input_dir = root.parent / "scientific-plotting/templates/plates/inputs"


# For each quartet compute the three sums of within-pair path lengths
# from branch lengths. The two larger sums must agree.
def from_length(tree):
    tok = iter(re.findall(r"[(),;:]|[^(),;:\s]+", tree))
    leaves = {}

    def rec():
        token = next(tok)
        if token == "(":
            paths = []
            while True:
                part, t = rec()
                paths.extend(part)
                if t == ")":
                    break
                assert t == ","
            t = next(tok)
            if t not in ":,);":
                t = next(tok)
        else:
            paths = [token]
            leaves[token] = set()
            t = next(tok)
        if t == ":":
            length = float(next(tok))
            if paths:
                edge = (tuple(paths), length)
                for leaf in paths:
                    leaves[leaf].add(edge)
            t = next(tok)
        return paths, t

    lab, end = rec()
    assert end == ";" and len(lab) == 12

    def dist(a, b):
        return math.fsum(n for edge, n in leaves["Species_" + a] ^ leaves["Species_" + b])

    sums = {s: dist(s[0], s[1]) + dist(s[3], s[4]) for s in ["IJ|KL", "IK|JL", "IL|JK"]}
    a, b, c = sorted(sums.values())
    assert a < b - 1e-8 and abs(c - b) < 1e-7
    return min(sums, key=sums.get)


part = (root / "concatenation-phylogeny/output/partitions.nex").read_text()
source = {}
for name, frm, to in re.findall(r"charset gene(\d+) = (\d+)-(\d+)", part):
    f = root / f"phylogenomic-data/gene_trees/gene{name}.treefile"
    source[name] = (int(to) - int(frm) + 1, from_length(f.read_text()))
assert len(source) == 50 and sum(i for i, j in source.values()) == 12500
table = list(csv.DictReader((input_dir / "quartet.csv").open()))
assert len(table) == 50 and {r["id"][4:]: (int(r["sites"]), r["split"]) for r in table} == source
counts = collections.Counter(v[1] for v in source.values())
sizes = collections.Counter(v[0] for v in source.values())
for width in (89, 183):
    wide = width == 183
    with pdf.open(base / f"quartet-nature{width}" / "figure.pdf") as doc:
        pg = doc[0]
        assert abs(pg.rect.width * 25.4 / 72 - width) < 0.001

        def xy(rec):
            return ((rec[0] + rec[2]) / 2 * 25.4 / 72, (rec[1] + rec[3]) / 2 * 25.4 / 72)

        words = [(w[4], *xy(w)) for w in pg.get_text("words")]
        marks = [xy(p["rect"]) for p in pg.get_cdrawings() if p["type"] == "fs"]
        assert len(marks) == 50
        letters = [(t, x, y) for t, x, y in words if t in "IJKL" and len(t) == 1]
        assert len(letters) == 12
        labels = [(t, x, y) for t, x, y in words if t in ("wASTRAL", "Concatenation", "Neither")]
        assert len(labels) == 3
        letters.sort(key=lambda r: r[1 if wide else 2])
        centers = []
        for j in range(3):
            block = letters[4 * j : 4 * j + 4]
            coords = [min(n[1] for n in block), min(n[2] for n in block)]
            group = sorted(block, key=lambda t: t[1])
            split = "|".join(
                sorted("".join(sorted(t[0] for t in a)) for a in [group[:2], group[2:]])
            )
            assert split in counts
            centers.append((coords, split))
            assert ["wASTRAL", "Concatenation", "Neither"][
                ["IJ|KL", "IK|JL", "IL|JK"].index(split)
            ] == labels[j][0]
            x, y = labels[j][1:]
            near = " ".join(
                t
                for t, u, v in words
                if abs(x - u) < 14 and 3 < v - y < 7.7 and (t.isdigit() or t == "of" or "%" in t)
            )
            assert f"{counts[split]} of 50 ({counts[split] * 2}%)" in near, near
        scale = {int(t): (y if wide else x) for t, x, y in words if len(t) == 3 and t.isdigit()}
        assert scale.keys() == sizes.keys()
        for L, pos in scale.items():
            assert [
                t
                for t, x, y in words
                if (
                    abs(y - pos) < 0.4 and abs(x - 21) < 0.5
                    if wide
                    else abs(x - pos) < 0.4 and 8 < y < 10
                )
            ] == [str(sizes[L])]
        if not wide:
            rules = sorted(
                xy(d["rect"])[1]
                for d in pg.get_cdrawings()
                if d["type"] == "s" and d["rect"][2] - d["rect"][0] > 180
            )
            assert len(rules) == 4
        recovered = {}
        for x, y in marks:
            (name,) = [t for t, u, v in words if math.dist((x, y), (u, v)) < 0.5]
            (L,) = [k for k, p in scale.items() if abs(p - (y if wide else x)) < 0.45]
            if wide:
                key = max((a[0], z) for a, z in centers if a[0] - 1 <= x)[1]
            else:
                (j,) = [i for i in range(3) if rules[i] < y < rules[i + 1]]
                key = centers[j][1]
            recovered[name] = (L, key)
        assert recovered == source, [
            (g, v, recovered.get(g)) for g, v in source.items() if recovered.get(g) != v
        ]
        print(
            width,
            "mm. 50 IDs, lengths, four-taxon splits, all group sizes and method names verified.",
        )
