#!/usr/bin/env bash
# Single-gene phylogeny: MAFFT (--auto) -> ClipKIT (default mode) -> IQ-TREE (ModelFinder + 1000 UFBoot)
#
# Usage: single_gene_phylogeny.sh <unaligned.fasta> [output_dir] [threads]
#   threads defaults to AUTO for IQ-TREE and 1 for MAFFT/ClipKIT when AUTO
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $(basename "$0") <unaligned.fasta> [output_dir] [threads]" >&2
  exit 1
fi

INPUT=$1
OUTDIR=${2:-phylogeny_out}
THREADS=${3:-AUTO}

[[ -s "$INPUT" ]] || { echo "Error: input '$INPUT' missing or empty" >&2; exit 1; }

# Locate IQ-TREE (v3, v2, or v1 binary names)
IQTREE=""
for bin in iqtree3 iqtree2 iqtree; do
  if command -v "$bin" >/dev/null 2>&1; then IQTREE=$bin; break; fi
done
for bin in mafft clipkit; do
  command -v "$bin" >/dev/null 2>&1 || { echo "Error: $bin not found in PATH" >&2; exit 1; }
done
[[ -n "$IQTREE" ]] || { echo "Error: IQ-TREE (iqtree3/iqtree2/iqtree) not found in PATH" >&2; exit 1; }

NSEQ=$(grep -c '^>' "$INPUT")
if (( NSEQ < 4 )); then
  echo "Error: $NSEQ sequences found; at least 4 are required for an unrooted tree with support values" >&2
  exit 1
fi
DUPS=$(grep '^>' "$INPUT" | awk '{print $1}' | sort | uniq -d)
[[ -z "$DUPS" ]] || { echo "Error: duplicate sequence IDs: $DUPS" >&2; exit 1; }

mkdir -p "$OUTDIR"
BASE=$(basename "${INPUT%.*}")
ALN="$OUTDIR/$BASE.mafft"
TRIM="$OUTDIR/$BASE.mafft.clipkit"
PREFIX="$OUTDIR/$BASE"
LOG="$OUTDIR/$BASE.versions.txt"

CPU=$THREADS
[[ "$THREADS" == "AUTO" ]] && CPU=1

# IQ-TREE 1.x uses -bb / -nt; 2.x and 3.x use -B / -T
IQ_MAJOR=$("$IQTREE" --version 2>&1 | grep -oE 'version [0-9]+' | head -1 | awk '{print $2}')
if [[ "${IQ_MAJOR:-2}" == "1" ]]; then BOOT_FLAG="-bb"; THREAD_FLAG="-nt"; else BOOT_FLAG="-B"; THREAD_FLAG="-T"; fi

{
  echo "MAFFT:   $(mafft --version 2>&1 | head -1)"
  echo "ClipKIT: $(clipkit --version 2>&1 | head -1)"
  echo "IQ-TREE: $("$IQTREE" --version 2>&1 | grep -m1 'version')"
  echo "Input:   $INPUT ($NSEQ sequences)"
} > "$LOG"

echo "[1/3] Aligning with MAFFT (--auto)"
mafft --auto --thread "$CPU" "$INPUT" > "$ALN" 2> "$OUTDIR/$BASE.mafft.log"

echo "[2/3] Trimming with ClipKIT (default mode)"
clipkit "$ALN" -o "$TRIM" -l > "$OUTDIR/$BASE.clipkit.log" 2>&1

TRIM_LEN=$(awk '/^>/{if(seq) exit} !/^>/{seq=seq $0} END{print length(seq)}' "$TRIM")
if (( TRIM_LEN == 0 )); then
  echo "Error: trimmed alignment is empty; see $OUTDIR/$BASE.clipkit.log" >&2
  exit 1
fi

echo "[3/3] Inferring tree with IQ-TREE (ModelFinder, 1000 ultrafast bootstraps)"
"$IQTREE" -s "$TRIM" -m MFP "$BOOT_FLAG" 1000 "$THREAD_FLAG" "$THREADS" --prefix "$PREFIX" -redo > "$OUTDIR/$BASE.iqtree.stdout" 2>&1 \
  || { echo "Error: IQ-TREE failed; see $OUTDIR/$BASE.iqtree.stdout and $PREFIX.log" >&2; exit 1; }

MODEL=$(grep -m1 'Best-fit model' "$PREFIX.iqtree" | sed 's/.*: //; s/ chosen.*//')
{
  echo "ClipKIT mode: $(grep -im1 'mode' "$OUTDIR/$BASE.clipkit.log" | sed 's/^ *//')"
  echo "Untrimmed alignment length: $(awk '/^>/{if(seq) exit} !/^>/{seq=seq $0} END{print length(seq)}' "$ALN")"
  echo "Trimmed alignment length:   $TRIM_LEN"
  echo "Best-fit model (BIC):       $MODEL"
} >> "$LOG"

echo "Done."
cat "$LOG"
echo "Tree with UFBoot support: $PREFIX.contree (ML tree: $PREFIX.treefile)"
