# Scientific plotting and illustration

Browse the finished figures here. Open a study for the inputs, editable artwork and commands to rebuild it. [Use the skill](../../scientific-plotting/SKILL.md) · [Browse the illustrated atlas](atlas/) · [Download 22 practice projects](https://github.com/JLSteenwyk/science-skills/raw/refs/heads/main/examples/scientific-plotting/atlas/editable-projects.zip)

For more worked examples, open the [Scientific Visualization Skills gallery](https://jlsteenwyk.com/scientific-visualization-skills/). Compare a [penguin graphical abstract](https://jlsteenwyk.com/scientific-visualization-skills/graphical-abstract.html), a [Venus infographic](https://jlsteenwyk.com/scientific-visualization-skills/infographic.html) and a [figure audit](https://jlsteenwyk.com/scientific-visualization-skills/review-figure.html). All examples below still run from this checkout.

## Three studies on one page

[![Iris flowers with identical lengths, two maize seedlings sharing a pot and two oak leaves that change rank. Each case combines a measurement drawing and a different view of the whole group.](three-studies/proof/figure.png)](three-studies/)

Read down a column, then check the original observations. Follow [flowers 073 and 124](iris/), [pot I, pair 02](benchmark/botany/) or [leaves 05-03 and 05-05](leaves/). [Open the comparison](three-studies/) · [PDF](three-studies/proof/figure.pdf) · [Editable SVG](three-studies/proof/figure.svg) · [Data](three-studies/proof/records.csv) · [Code](three-studies/compose.py)

## Follow one observation across two figures

[![Six species with actual specimen outlines, gold convex hulls and points for 70 leaves.](leaves/proof/cases/figure.png)](leaves/)

**Find 06-08 in panel b.** Its blue area fills 81.14% of its convex hull. The [companion figure](leaves/proof/companion/figure.pdf) compares that result with the source table, shows each leaf in a matrix and labels the ten leaves that change rank. [Open the study](leaves/) · [Main PDF](leaves/proof/cases/figure.pdf) · [Data](leaves/proof/measurements.csv) · [Code](../../scientific-plotting/templates/leaf-series/plate.py)

## See two flowers at the same point

[![A schematic iris, a scatterplot with split markers and two pairs of scaled outlines. The highlighted flowers have the same lengths but different widths.](iris/proof/figure.png)](iris/)

Two flowers from different species share both lengths. Download the [interactive SVG](iris/proof/figure.svg) and open it in a browser. Hover or press **Tab** to read all four measurements for each flower, including the ones sharing a position. [Open the study](iris/) · [PDF](iris/proof/figure.pdf) · [Data](iris/iris.csv) · [Code](iris/figure.py)

## Connect a biological drawing to a test

| [Which model fits the control?](atlas/#which-model-fits-the-control) | [Where does signal peak?](atlas/#one-locus-two-coordinate-systems) |
|---|---|
| [![Three hypothetical receptor states align with observed responses and rival model predictions.](atlas/proofs/mechanism-integrated-183.png)](atlas/proofs/mechanism-integrated-183.pdf) | [![Two exon structures and measured signal share a base-pair axis. Two proteins use a separate amino-acid scale.](atlas/proofs/protein-183.png)](atlas/proofs/protein-183.pdf) |
| Seven of eight outcomes are present for the capped site. The predictions differ by 70 percentage points. [PDF](atlas/proofs/mechanism-integrated-183.pdf) · [SVG](atlas/proofs/mechanism-integrated-183.svg) | Exon 2 overlaps the maximum signal. The missing observation is marked separately. [PDF](atlas/proofs/protein-183.pdf) · [SVG](atlas/proofs/protein-183.svg) |

Both examples in the table are **simulated**. For the commands and source files, follow the question above each figure. For a different dataset, see the [guide to illustrated figures and supplements](../../scientific-plotting/references/illustrated-series.md).

## More examples and tools

[Rebuild the four simulated R and Python layouts](#reproduce-the-examples) for spores, tissue samples, aligned drawings or a distribution.

**[Open the illustrated figure atlas →](atlas/)** Choose among six scientific figure families, adapt the editable drawings, compare three designs and trace individual marks across print widths. Start from a table in Python or R, or build a coordinated set of manuscript figures.

**[Follow a real plant measurement →](benchmark/botany/)** A young maize pair in a shared pot illustrates the exception that changes the mean. Compare [illustrated](benchmark/botany/placement/maize.pdf) and [measurement-only](benchmark/botany/placement/measurements.pdf) proofs or run the [four evaluation cases](benchmark/).

**[Explore the real-data journal example →](journals/)** Follow 342 penguin measurements from bill landmarks to individual points, a reversal in the pooled association and checks by breeding season. Compare full-width and single-column PDFs and verify the marks in the exported file.

**[Does the illustration help? →](reader-study/)** Compare two matched proofs of the same simulated fish measurements. Prepare independent reader sheets, check signed differences and see how to detect an observation covered in the final PDF.

## From a leaf tip to a signed difference

![Maize pair I–02 beside 15 height comparisons and their pot means. The crossed plant is shorter in only two pairs.](benchmark/botany/proof/figure.png)

This [historical case](benchmark/botany/) uses the height of an actual pair for the two tip guides. Find the two negative differences. In which pot does the negative difference reverse the group mean? Compare the [measurement-only figure](benchmark/botany/placement/measurements.pdf) and check the [exact values](benchmark/botany/proof/differences.csv).

## From mushroom anatomy to individual spores

> /scientific-plotting Illustrate the two cap surfaces, show how the spore measurements are defined and let me compare every spore within and across fruiting bodies.

![Two schematic mushroom undersides with gills or pores above a matrix of spore shapes and numbered dots. Ratios overlap between groups. The highlighted G3 spore 2 measures 9.6 by 4.8 µm and has a ratio of 2.00.](spores_python.png)

**Follow one observation.** Find the gold ring around G3, column 2. Its two axes come from the same record as the enlarged drawing in b and point 2 in d. Download the [editable SVG](spores_python.svg) and open it directly in a current browser. Hover over a shape or point, or press Tab, to highlight both and read the exact dimensions in the footer. The static versions use the same IDs.

**Spore dimensions in eight simulated fruiting bodies.** (a) A view from below and two schematic enlargements show the blades of gills and the openings of pores. The [Australian National Botanic Gardens overview of fungal structures](https://www.anbg.gov.au/fungi/ascomycetes-basidiomycetes.html) describes these surfaces. (b) Length divided by width gives a dimensionless ratio. (c) Each row holds five records. The 5 µm scale applies only to the ellipses in c. Their axes represent measured dimensions. The contours are schematic. P3 spore 4 has a length of 10.5 µm and no recorded width. (d) The 39 complete records contribute one numbered point each. Horizontal lines span the observed ranges, and the final column gives within-body medians. Vertical offsets separate close values. Spores from one fruiting body are subsamples. These simulated groups illustrate an overlapping range without establishing a biological association.

| Language | Source | Output |
|---|---|---|
| R | [plate.R](../../scientific-plotting/templates/spores/plate.R) · [mushrooms.R](../../scientific-plotting/templates/spores/mushrooms.R) | [PDF](spores_r.pdf) · [PNG](spores_r.png) |
| Python | [plate.py](../../scientific-plotting/templates/spores/plate.py) · [mushrooms.py](../../scientific-plotting/templates/spores/mushrooms.py) | [PDF](spores_python.pdf) · [PNG](spores_python.png) · [SVG](spores_python.svg) |

Both versions read [simulated.csv](../../scientific-plotting/templates/spores/simulated.csv). Keep the plate script, the drawing helper in the same language and the CSV together. For another study, adapt the body IDs, group labels, column count, measurement limits and highlighted record together.

**Read the dimensions back from the drawings.** Run `python ../../scientific-plotting/templates/spores/check_plate.py spores_r.pdf spores_python.pdf` here with PyMuPDF installed. The [reader](../../scientific-plotting/templates/spores/check_plate.py) measures each ellipse against the printed scale and matches each point to the source. [Seven deliberate edits](test_plate.py) test the scale, an individual shape, the inset, a highlight, a ratio, a median and the handling of a missing width.

## From a tissue sample to a proposed protein

> /scientific-plotting Show where root and leaf samples came from, explain exon 2 inclusion, and keep the individual plants and their read counts visible. Protein products have not been measured.

![A plant with two marked tissues alongside the RNA forms and possible protein products. The pooled counts and six pairs show greater inclusion in leaves in five plants. P6 reverses the trend.](evidence_python.png)

**Exon 2 inclusion in simulated plant RNA.** (a) A schematic plant identifies two tissues sampled on each of six plants. The open circle marks root and the square marks leaf. (b) Arcs indicate splice junctions. Solid blocks show RNA forms. Dashed outlines indicate hypothetical proteins, assuming an in-frame coding exon. Segment lengths are schematic. (c) Each informative read spans both flanking exons and counts once. The bar widths give percentages and the numbers give counts. Inclusion occurs in 90 of 280 root reads (32%) and 187 of 270 leaf reads (69%). (d) Paired symbols reuse the tissue key. The columns show included reads over total informative reads. P6 has 24/40 (60%) in root and 18/40 (45%) in leaf. The pooled result gives more weight to samples with more reads. Both panels use the same records.

The plant drawing uses the basic root and shoot organization described in [OpenStax Biology 2e](https://openstax.org/books/biology-2e/pages/30-1-the-plant-body). The sample markers are attached to the geometry of the leaf blade and a lateral root. Exon symbols double as the key above the pooled counts. The `contrast_three` palette identifies RNA forms, and the plant uses green from `muted_nine`.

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

These previews use the general defaults. For a journal-sized distribution, run either script with `--journal nature`, `--journal science`, `--journal science-art` or `--journal cell`. See [profile choices and PDF checks](../../scientific-plotting/references/journals.md). The Cell profile is provisional.

| R | Python |
|---|---|
| ![R growth rates by treatment](figure_r.png) | ![Python growth rates by treatment](figure_python.png) |
| [plot_template.R](../../scientific-plotting/templates/plot_template.R) · [PDF](figure_r.pdf) | [plot_template.py](../../scientific-plotting/templates/plot_template.py) · [PDF](figure_python.pdf) |

**Simulated growth rates.** Each group has 20 individual observations. Close points stack beside the box, retaining their measured vertical positions. Boxes span the first and third quartiles with the median marked inside. Whiskers extend to the most extreme observations within 1.5 interquartile ranges of the box. Both versions use `ito_seven`. The random draws differ between languages. The native R PDF device rounds the page to a whole point. Use the reported intended width in the final document.

## Reproduce the examples

To generate a single example, run one of these commands from a scratch directory. The two languages use the same output filenames, so use different directories to keep both.

```bash
python /path/to/scientific-plotting/templates/spores/plate.py
Rscript /path/to/scientific-plotting/templates/evidence_template.R
```

Run [render.sh](render.sh) from the repository root to generate the four simulated layouts. A destination argument keeps the results separate. Without a destination it updates the gallery in place. Set `SKIP_R=1` to render only the Python versions.

```bash
bash examples/scientific-plotting/render.sh /path/to/output
```

For all R examples use ggplot2, ggpubfigs and base R's grid graphics. The spore insets need a device with clipping paths, such as a current Cairo device. For the Python examples use the [renderer dependencies](../../scientific-plotting/requirements.txt), including PyMuPDF for print checks. See [installation and palette choices](../../scientific-plotting/references/style.md). Cite [Steenwyk and Rokas (2021)](https://doi.org/10.1128/MRA.00871-21) for the palettes and themes in either language and the [plotting libraries](../../scientific-plotting/references.bib) used.
