#!/usr/bin/env bash
# Regenerate the curated gallery. Checks and intermediate previews stay in scratch.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
skill="$(cd "$here/../../../scientific-plotting" && pwd)"
mkdir -p "${1:-$here}"
out="$(cd "${1:-$here}" && pwd)"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

for layout in nature nature_compact science cell; do
  journal=${layout%_compact}
  base="$work/bills_$layout"
  if [[ "$layout" == *_compact ]]; then
    python3 "$skill/templates/bills/figure.py" --out "$work" --journal "$journal" --compact
  elif [[ "$layout" == nature ]]; then
    python3 "$skill/templates/bills/figure.py" --out "$work" --journal nature --detail
  else
    python3 "$skill/templates/bills/figure.py" --out "$work" --journal "$journal"
  fi
  python3 "$skill/scripts/preflight.py" "$base.pdf" --journal "$journal" --panels abc \
    --caption "$base.caption.txt" --alt "$base.alt.txt" --out "$work/review/$layout"
done

python3 "$skill/scripts/preflight.py" "$work/detail.pdf" --journal nature \
  --caption "$work/detail.caption.txt" --alt "$work/detail.alt.txt" --out "$work/review/detail"
python3 "$here/verify.py" "$work"/bills_*.pdf --detail "$work/detail.pdf"
if command -v Rscript >/dev/null && [[ "${SKIP_R:-0}" != 1 ]]; then
  Rscript --vanilla "$here/verify.R" "$skill/templates/bills/measurements.csv" "$work"
else
  echo "Independent R check skipped"
fi
cp "$work"/*.pdf "$work"/*.svg "$work"/*.csv "$out"
cp "$work"/bills_{nature,science}.png "$work"/detail.png "$work"/*.{alt,caption}.txt "$out"
