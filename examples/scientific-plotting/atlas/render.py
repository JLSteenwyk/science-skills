#!/usr/bin/env python3
"""Build the complete example set and verify serialized outputs. Choose a new folder."""

import argparse
import subprocess
import sys
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scientific-plotting/scripts"))
import figures as fg
import gallery

ORDER = ("library", "quartet", "traits", "genome", "paired", "spatial", "time", "distribution")
LAYOUTS = [(f, None) for f in ORDER] + [("mechanism", design) for design in fg.DESIGNS]
PLACEMENTS = [
    ("nature", 89),
    ("nature", 183),
    ("general", 178),
    ("general", 89),
    ("science", 121),
    ("science", 184),
    ("science-art", 90),
    ("science-art", 183),
    ("cell", 85),
    ("cell", 114),
    ("cell", 174),
]


def render(root, all_profiles=False, font=None):
    inputs = HERE.parents[1]
    partitions = inputs / "concatenation-phylogeny/output/partitions.nex"
    trees = inputs / "phylogenomic-data/gene_trees"
    if not partitions.is_file() or len(list(trees.glob("gene*.treefile"))) < 50:
        raise ValueError(
            "The atlas checks gene trees against two other example folders. "
            "Keep examples/concatenation-phylogeny/output/partitions.nex and "
            "examples/phylogenomic-data/gene_trees from the checkout alongside this example. "
            "To draw a single example without these checks, use scientific-plotting/scripts/figures.py."
        )
    cards = {}
    count = 0
    for journal, width in PLACEMENTS if all_profiles else PLACEMENTS[:2]:
        for family, design in LAYOUTS:
            k = "-".join(filter(None, (family, design, journal + str(width))))
            folder = root / k
            result = fg.render(
                folder,
                family,
                journal=journal,
                width=width,
                design=design,
                style={"font": font} if font else {},
            )
            flags = result["fixes"] + [
                note for note in result["review"] if "overlap near" in note or "appears" in note
            ]
            if flags:
                raise ValueError(f"{k} — {flags}")
            manifest = fg.json_file(folder / "manifest.json")
            if abs(result["placed_mm"][0] - width) > 0.01:
                raise ValueError(f"{k} changed width")
            with pymupdf.open(folder / "figure.pdf") as doc:
                if len(doc) != 1 or not doc[0].get_text().strip():
                    raise ValueError(f"{k} lost text")
            if journal == "nature":
                cards[k] = manifest
            print(k, "ok", flush=True)
            count += 1
    gallery.write(root, "Scientific plotting examples", cards, "examples")
    for tool in ("read_quartets.py", "read_proofs.py"):
        subprocess.run([sys.executable, str(HERE / tool), str(root)], check=True)
    print(count, "proofs reviewed. Check the figures visually too.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--all-profiles", action="store_true")
    cli.add_argument("--font")
    a = cli.parse_args()
    fg.transaction(a.output, lambda root: render(root, a.all_profiles, a.font))
