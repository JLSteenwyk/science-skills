#!/usr/bin/env bash
# Regenerate every example in examples/ from simulated data (fixed seeds).
# Doubles as an installation check: if this script finishes, the skills work on your machine.
#
# Usage (from the repository root or anywhere):
#   examples/make_examples.sh
#
# Optional environment variables:
#   PHYKIT   path to phykit >= 2.9.3        (default: phykit on PATH)
#   THREADS  threads for IQ-TREE/diagnostics (default: 4)
#   SKIP_R=1 skip the R plotting example
set -euo pipefail

EX="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$EX")"
PHYKIT=${PHYKIT:-phykit}
THREADS=${THREADS:-4}
IQTREE=$(command -v iqtree3 || command -v iqtree2 || command -v iqtree || true)

need() { command -v "$1" >/dev/null 2>&1 || { echo "Missing: $1" >&2; exit 1; }; }
need mafft; need clipkit; need python3; need "$PHYKIT"
[[ -n "$IQTREE" ]] || { echo "Missing: IQ-TREE (iqtree3/iqtree2/iqtree)" >&2; exit 1; }
"$IQTREE" --help 2>&1 | grep -q -- "--alisim" || { echo "IQ-TREE >= 2.2 with AliSim is required to simulate data" >&2; exit 1; }

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# Species tree shared by all simulations (12 taxa, three clades)
SPECIES_TREE="(((Species_A:0.10,Species_B:0.12):0.08,(Species_C:0.11,Species_D:0.10):0.06):0.05,((Species_E:0.09,Species_F:0.13):0.07,(Species_G:0.10,Species_H:0.10):0.05):0.06,((Species_I:0.12,Species_J:0.10):0.09,(Species_K:0.10,Species_L:0.11):0.04):0.05);"

###############################################################################
echo "== single-gene-phylogeny"
SG="$EX/single-gene-phylogeny"
rm -rf "$SG/input" "$SG/output"; mkdir -p "$SG/input"
echo "$SPECIES_TREE" > "$TMP/sg.tre"
"$IQTREE" --alisim "$TMP/sg" -t "$TMP/sg.tre" -m LG+G4 --length 420 --indel 0.03,0.05 \
    -af fasta --seed 42 > /dev/null 2>&1
# remove alignment gaps to make an unaligned input file
python3 -I - "$TMP/sg.fa" "$SG/input/example_gene.fa" <<'PY'
import sys
name, out = None, open(sys.argv[2], "w")
for line in open(sys.argv[1]):
    line = line.strip()
    if line.startswith(">"):
        out.write(line + "\n")
    elif line:
        seq = line.replace("-", "")
        out.write("\n".join(seq[i:i + 60] for i in range(0, len(seq), 60)) + "\n")
PY
# run from inside the example folder so outputs record relative paths only
( cd "$SG" && "$ROOT/single-gene-phylogeny/scripts/single_gene_phylogeny.sh" input/example_gene.fa output "$THREADS" )
# keep the informative outputs, drop IQ-TREE scratch files
( cd "$SG/output" && rm -f ./*.ckp.gz ./*.bionj ./*.mldist ./*.uniqueseq.phy ./*.splits.nex ./*.model.gz ./*.iqtree.stdout ./*.log )
"$PHYKIT" print_tree "$SG/output/example_gene.contree" > "$SG/output/example_gene.contree.ascii.txt" 2>/dev/null || true

###############################################################################
echo "== genewise-diagnostics"
GW="$EX/genewise-diagnostics"
rm -rf "$GW/input" "$GW/output"; mkdir -p "$GW/input/alignments" "$GW/input/gene_trees" "$TMP/gw"
echo "$SPECIES_TREE" > "$GW/input/species_tree.tre"
# 20 genes with varied lengths and rates; two planted problems:
#   gene07: one very long terminal branch (Species_C)  -> long-branch / spurious-sequence flags
#   gene13: 12x rate (saturated)                         -> rate / saturation / identity flags
python3 -I - "$GW/input/species_tree.tre" "$TMP/gw" <<'PY'
import random, re, sys
random.seed(3)
sp = open(sys.argv[1]).read().strip()
scale_tree = lambda t, f: re.sub(r":([0-9.]+)", lambda m: ":%.4f" % (float(m.group(1)) * f), t)
for i in range(1, 21):
    t = scale_tree(sp, random.choice([0.3, 0.6, 1, 1.5, 2.5]))
    if i == 7:
        t = re.sub(r"Species_C:[0-9.]+", "Species_C:2.5", t)
    if i == 13:
        t = scale_tree(sp, 12)
    open(f"{sys.argv[2]}/gene{i:02d}.tre", "w").write(t + "\n")
    open(f"{sys.argv[2]}/gene{i:02d}.len", "w").write(str(random.choice([150, 250, 400, 600, 900])))
PY
for n in $(seq 1 20); do
  i=$(printf %02d "$n")
  "$IQTREE" --alisim "$TMP/gw/gene$i" -t "$TMP/gw/gene$i.tre" -m LG+G4 --length "$(cat "$TMP/gw/gene$i.len")" \
      -af fasta --seed "$n" > /dev/null 2>&1
  cp "$TMP/gw/gene$i.fa" "$GW/input/alignments/gene$i.fa"
  "$IQTREE" -s "$GW/input/alignments/gene$i.fa" -m MFP -B 1000 -T 1 --prefix "$TMP/gw/gene$i" -quiet -redo \
      > /dev/null 2>&1 &
  if (( n % THREADS == 0 )); then wait; fi
done
wait
for n in $(seq 1 20); do i=$(printf %02d "$n"); cp "$TMP/gw/gene$i.treefile" "$GW/input/gene_trees/gene$i.treefile"; done
( cd "$GW" && python3 "$ROOT/genewise-diagnostics/scripts/genewise_diagnostics.py" \
    -a input/alignments -t input/gene_trees -s input/species_tree.tre \
    -o output -p "$THREADS" --phykit "$PHYKIT" )

###############################################################################
echo "== ortholog-screening"
OS="$EX/ortholog-screening"
rm -rf "$OS/input" "$OS/output"; mkdir -p "$OS/input/alignments" "$OS/input/gene_trees" "$TMP/os"
printf "Species_A Species_B Species_C Species_D\nSpecies_E Species_F Species_G Species_H\nSpecies_I Species_J Species_K Species_L\n" \
    > "$OS/input/expected_clades.txt"
# 30 genes; planted problems with a known answer:
#   gene04  Species_B is a hidden paralog (placed sister to the E-H clade)
#   gene09, gene16, gene22  Species_D is a contaminant from a distant lineage
#   gene12  Species_F is a fragment (70% of residues missing)
#   gene19  Species_K carries a 40-residue non-homologous segment
#   gene27  Species_H is present twice (an extra paralogous copy)
python3 -I - "$SPECIES_TREE" "$TMP/os" <<'PY'
import random, re, sys
random.seed(11)
sp, out = sys.argv[1], sys.argv[2]
scale = lambda t, f: re.sub(r":([0-9.]+)", lambda m: ":%.4f" % (float(m.group(1)) * f), t)
for i in range(1, 31):
    f = random.choice([0.5, 0.8, 1, 1.3, 1.8])
    t = scale(sp, f)
    if i == 4:    # B moves next to the E-H clade
        t = t.replace("(Species_A:%.4f,Species_B:%.4f):%.4f" % (0.10 * f, 0.12 * f, 0.08 * f), "Species_A:%.4f" % (0.18 * f))
        t = t.replace("((Species_E", "(Species_B:%.4f,((Species_E" % (0.35 * f), 1)
        t = t.replace("Species_H:%.4f):%.4f):%.4f" % (0.10 * f, 0.05 * f, 0.06 * f),
                      "Species_H:%.4f):%.4f):%.4f):0.1500" % (0.10 * f, 0.05 * f, 0.06 * f), 1)
    if i in (9, 16, 22):  # D from a distant lineage: pulled to the root on a long branch
        t = t.replace(",(Species_C:%.4f,Species_D:%.4f):%.4f)" % (0.11 * f, 0.10 * f, 0.06 * f),
                      ",Species_C:%.4f)" % (0.17 * f))
        t = t[:-2] + ",Species_D:4.0000);"
    if i == 27:   # an extra copy of H
        t = t.replace("Species_H:%.4f" % (0.10 * f), "(Species_H:%.4f,Species_H2:%.4f):0.2500" % (0.10 * f, 0.10 * f))
    assert t.count("Species_") >= 12, (i, t)
    open(f"{out}/gene{i:02d}.tre", "w").write(t + "\n")
    open(f"{out}/gene{i:02d}.len", "w").write(str(random.choice([250, 350, 450, 600])))
PY
for n in $(seq 1 30); do
  i=$(printf %02d "$n")
  "$IQTREE" --alisim "$TMP/os/gene$i" -t "$TMP/os/gene$i.tre" -m LG+G4 --length "$(cat "$TMP/os/gene$i.len")" \
      -af fasta --seed "$((n + 100))" > /dev/null 2>&1
done
python3 -I - "$TMP/os" "$OS/input/alignments" <<'PY'
import random, sys
random.seed(5)
src, dst = sys.argv[1], sys.argv[2]
def read(p):
    recs, name = {}, None
    for line in open(p):
        line = line.strip()
        if line.startswith(">"):
            name = line[1:]; recs[name] = ""
        elif line:
            recs[name] += line
    return recs
for i in range(1, 31):
    recs = read(f"{src}/gene{i:02d}.fa")
    if i == 12:   # keep a contiguous 30% block of Species_F
        s = recs["Species_F"]; L = len(s); a = int(L * 0.35); b = a + int(L * 0.30)
        recs["Species_F"] = "-" * a + s[a:b] + "-" * (L - b)
    if i == 19:   # replace 40 residues of Species_K with random sequence
        s = list(recs["Species_K"]); a = len(s) // 2
        s[a:a + 40] = random.choices("ACDEFGHIKLMNPQRSTVWY", k=40)
        recs["Species_K"] = "".join(s)
    order = sorted(recs)
    with open(f"{dst}/gene{i:02d}.fa", "w") as fh:
        for k in order:
            name = "Species_H" if k == "Species_H2" else k
            fh.write(f">{name}\n" + "\n".join(recs[k][j:j + 60] for j in range(0, len(recs[k]), 60)) + "\n")
PY
# gene trees (gene27 has a duplicated taxon name, so, as in a real data set, no tree is inferred for it)
for n in $(seq 1 30); do
  i=$(printf %02d "$n"); [[ "$i" == 27 ]] && continue
  "$IQTREE" -s "$OS/input/alignments/gene$i.fa" -m MFP -B 1000 -T 1 --prefix "$TMP/os/iq$i" -quiet -redo \
      > /dev/null 2>&1 &
  if (( n % THREADS == 0 )); then wait; fi
done
wait
for n in $(seq 1 30); do
  i=$(printf %02d "$n"); [[ "$i" == 27 ]] && continue
  cp "$TMP/os/iq$i.treefile" "$OS/input/gene_trees/gene$i.treefile"
done
( cd "$OS" && python3 "$ROOT/ortholog-screening/scripts/ortholog_screening.py" \
    -a input/alignments -t input/gene_trees -c input/expected_clades.txt \
    -o output -p "$THREADS" --phykit "$PHYKIT" --write-cleaned --mask-regions )

###############################################################################
echo "== scientific-plotting"
SP="$EX/scientific-plotting"
mkdir -p "$SP"
( cd "$TMP" && python3 "$ROOT/scientific-plotting/templates/plot_template.py" \
    && mv figure.pdf "$SP/figure_python.pdf" && mv figure.png "$SP/figure_python.png" )
if [[ "${SKIP_R:-0}" != "1" ]] && command -v Rscript >/dev/null && \
   Rscript -e 'quit(status = !all(sapply(c("ggplot2","ggpubfigs"), requireNamespace, quietly = TRUE)))' 2>/dev/null; then
  ( cd "$TMP" && Rscript "$ROOT/scientific-plotting/templates/plot_template.R" \
      && mv figure.pdf "$SP/figure_r.pdf" && mv figure.png "$SP/figure_r.png" )
else
  echo "   (R example skipped: needs Rscript with ggplot2 and ggpubfigs)"
fi

echo "All examples regenerated in $EX"
