#!/usr/bin/env bash
# Run in a fresh, private directory. Author materials and reader sheets stay separate.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
scripts="$here/../../../scientific-plotting/scripts"
out="${1:?Choose a new directory for the two proofs, checks and reader sheets}"
mkdir "$out"
python3 "$here/plot.py" --out "$out"
python3 "$here/evidence.py" "$out" > "$out/checks.json"
cmp "$out/text.caption.txt" "$out/illustrated.caption.txt"
for name in text illustrated; do
  base="$out/$name"
  python3 "$scripts/preflight.py" "$base.pdf" --panels abc --caption "$base.caption.txt" \
    --alt "$base.alt.txt" --checks "$out/checks.json" --out "$out/review/$name"
done
python3 "$scripts/reader_test.py" "$out/text.pdf" "$out/illustrated.pdf" \
  --questions "$here/questions.txt" --caption "$out/text.caption.txt" --out "$out/readers"
