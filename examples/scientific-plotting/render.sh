#!/usr/bin/env bash
# Regenerate this gallery without running the phylogenomics examples.
# Optional first argument sets the output directory. SKIP_R=1 renders Python only.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
templates="$(cd "$here/../../scientific-plotting/templates" && pwd)"
mkdir -p "${1:-$here}"
out="$(cd "${1:-$here}" && pwd)"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

echo "== scientific-plotting"
render_plots() {
  local runner=$1 extension=$2 language=$3 script stem
  for script in plot_template evidence_template rows_template spores/plate; do
    case "$script" in
      plot_template) stem=figure ;;
      spores/plate) stem=spores ;;
      *) stem=${script%_template} ;;
    esac
    ( cd "$work"
      "$runner" "$templates/$script.$extension"
      mv "$stem.pdf" "$out/${stem}_$language.pdf"
      mv "$stem.png" "$out/${stem}_$language.png"
      if [[ "$stem" == spores && "$language" == python ]]; then
        mv spores.svg "$out/spores_python.svg"
      fi )
  done
}
render_plots python3 py python
if [[ "${SKIP_R:-0}" != "1" ]] && command -v Rscript >/dev/null && \
   Rscript -e 'quit(status = !all(sapply(c("ggplot2","ggpubfigs"), requireNamespace, quietly = TRUE)))' 2>/dev/null; then
  render_plots Rscript R r
else
  echo "   (R examples skipped: needs Rscript with ggplot2 and ggpubfigs)"
fi
