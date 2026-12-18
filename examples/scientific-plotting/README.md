# Scientific plotting

These examples use simulated data. The R and Python templates each generate a vector PDF and a 300 dpi PNG. Choose the smallest layout that explains the measurement.

## A mechanism and two views of the evidence

> /scientific-plotting Show how exon 2 inclusion is measured, compare root and leaf RNA, and keep the six plants visible. Protein products have not been measured.

![Two RNA forms and possible proteins above a pooled read comparison and six paired observations. Plant P6 reverses the overall trend.](evidence_python.png)

**Exon 2 inclusion in simulated plant RNA.** (a) Arcs connect joined exons. Solid blocks represent RNA forms. Dashed arrows and outlines indicate possible translation products, assuming an in-frame coding exon. Segment lengths are schematic. (b) Each informative read spans the flanking exons and counts once. Segment widths show percentages and numbers give read counts. Exon 2 occurs in 90 of 280 root reads (32%) and 187 of 270 leaf reads (69%). (c) Lines connect root (open circle) and leaf (square) samples from each plant. Five of six plants have higher inclusion in leaves. P6 has 60% in roots and 45% in leaves. Both plots summarize the same reads. Pooling gives more weight to samples with more reads.

The exon symbols double as a key to the bars. The `contrast_three` palette identifies included and skipped forms throughout. The two tissue markers in panel c distinguish samples even in grayscale.

| Language | Source | Output |
|---|---|---|
| R | [evidence_template.R](../../scientific-plotting/templates/evidence_template.R) | [PDF](evidence_r.pdf) · [PNG](evidence_r.png) |
| Python | [evidence_template.py](../../scientific-plotting/templates/evidence_template.py) | [PDF](evidence_python.pdf) · [PNG](evidence_python.png) |

## A sketch beside each observation group

> /scientific-plotting Fit the coating sketches and the fraction of worn specimens into a single column.

<img src="rows_r.png" width="470" alt="Cross-sections of continuous and broken coatings aligned with 11% and 58% visible wear.">

**Visible wear by coating group.** Wear was visible in 2 of 18 specimens with a continuous coating and 7 of 12 with a broken coating. The sketches illustrate coating continuity. Gap width and layer thickness are arbitrary. The observational comparison cannot establish whether breaks caused wear.

| Language | Source | Output |
|---|---|---|
| R | [rows_template.R](../../scientific-plotting/templates/rows_template.R) | [PDF](rows_r.pdf) · [PNG](rows_r.png) |
| Python | [rows_template.py](../../scientific-plotting/templates/rows_template.py) | [PDF](rows_python.pdf) · [PNG](rows_python.png) |

## A distribution without a cartoon

> /scientific-plotting Plot growth rate by treatment and show the observations.

| R | Python |
|---|---|
| ![R growth rates by treatment](figure_r.png) | ![Python growth rates by treatment](figure_python.png) |
| [plot_template.R](../../scientific-plotting/templates/plot_template.R) · [PDF](figure_r.pdf) | [plot_template.py](../../scientific-plotting/templates/plot_template.py) · [PDF](figure_python.pdf) |

**Simulated growth rates.** Points show 20 observations per group, jittered horizontally. Boxes span the first and third quartiles with the median marked inside. Whiskers extend to the most extreme observations within 1.5 interquartile ranges of the box. Both versions use `ito_seven`. The random draws differ between languages.

## Reproduce one example

From a scratch directory, run `Rscript /path/to/scientific-plotting/templates/evidence_template.R` or `python /path/to/scientific-plotting/templates/evidence_template.py`. The examples write to the current directory. Use separate directories for the two languages to keep both sets of files. The [gallery script](../make_examples.sh) regenerates all repository examples and adds language suffixes automatically.

The R templates use ggplot2 and ggpubfigs. The Python templates use matplotlib and pypubfigs, with seaborn for the distribution. Cite [Steenwyk and Rokas (2021)](https://doi.org/10.1128/MRA.00871-21) for the palettes and themes in either language. See the [software references](../../scientific-plotting/references.bib).
