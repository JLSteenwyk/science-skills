# How much of a leaf’s convex hull does it fill?

Imagine stretching a rubber band around a leaf. The blue area is the recorded leaf mask. Gold fills the spaces between that outline and the taut band. The fraction of the enclosed area occupied by the leaf is called **solidity**.

[Six cases](proof/cases/figure.pdf) · [Companion figure](proof/companion/figure.pdf) · [All 70 measurements](proof/measurements.csv) · [Drawing code](../../../scientific-plotting/templates/leaf-series/plate.py) · [Run the example](#rebuild-the-pair)

## Six species, one measurement

![Six species with two leaf silhouettes each, the convex area surrounding the leaves, and 70 points. The least filled maple sits below 49 percent. Both illustrated hazels fill more than 98 percent.](proof/cases/figure.png)

**Find leaf 06-08.** It has the highest mask-based solidity among the eight *Crataegus monogyna* leaves. The solid diamond repeats its position in the distribution. Each dark segment on a 0–100% ruler expands into the local axis below it.

Use these panels to inspect variation **within** a species. For comparisons **between** species, use panel **b** below. The ranges for holly and hazel look similar on the local axes. On the same scale, the holly range spans 20.40 percentage points and the hazel range only 0.51. Spans use unrounded values.

[Editable SVG](proof/cases/figure.svg) · [Caption](proof/cases/figure.caption.txt) · [Alt text](proof/cases/figure.alt.txt) · [Plotted coordinates](proof/cases/marks.json)

## What changes when the measurement changes?

![A worked calculation for 06-08 and six common-scale ranges. Seventy miniature leaves align with their differences from the published table. Ten leaves move one rank, in oak, oleander and hazel.](proof/companion/figure.png)

- **a** follows the largest absolute discrepancy. Leaf 06-08 occupies 19,076 square pixels inside a hull of 23,509 square pixels. That gives 81.14%. The published table gives 81.65%.
- **b–c** put the six groups on a common scale and show the table percentage minus the independently measured percentage. Read row 06, column 08 to recover the same specimen. Blank spaces have no source record.
- **d–i** show that the lowest and highest specimens agree in every group. Ten of 70 leaves move one position. In panel **i**, 13-09 and 13-05 differ by less than 0.001 percentage points in the mask calculation. Use the [unrounded table](proof/measurements.csv) to check the order.

[Editable SVG](proof/companion/figure.svg) · [Caption](proof/companion/figure.caption.txt) · [Alt text](proof/companion/figure.alt.txt) · [Plotted coordinates](proof/companion/marks.json)

Download the SVGs and open them in a browser. Hover over an observation or silhouette to see its ID, species, measurements and ranks. In a vector editor, the `svg_id` in each coordinate file identifies its object.

## Design and evidence

The six-case page uses the organization of [Figure 5 in Yoon et al., bioRxiv v1](https://www.biorxiv.org/content/10.64898/2026.12.17.774882v1.full.pdf#page=18). The companion combines a worked schematic, a shared scale, an indexed matrix and direct labels as in [Figure 4](https://www.biorxiv.org/content/10.64898/2026.12.17.774882v1.full.pdf#page=13) and [Supplementary Figures 9–10](https://www.biorxiv.org/content/10.64898/2026.12.17.774882v1.full.pdf#page=51). All outlines here come from the leaf data. The [skill guide](../../../scientific-plotting/references/illustrated-series.md) explains when to use these arrangements.

A single common axis makes the narrowest distribution unreadable. Separate axes alone disguise the difference in spread. Linking each local view to a common ruler and repeating the comparison in the companion preserves both readings. Individual leaf drawings preserve aspect ratio and orientation. Each is fitted to its own space. Printed sizes carry no physical scale.

[Silva and Marçal (2013), *Leaf*](https://doi.org/10.24432/C53C78), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We selected six classes for contrasting forms and included every available specimen in those classes. [Original binary masks](../../../scientific-plotting/templates/leaf-series/input/masks.zip) have shorter filenames. The [input table](../../../scientific-plotting/templates/leaf-series/input/specimens.csv) preserves the published solidity values and adds labels and file checksums. The class names follow Table 1 in the archive’s `ReadMe.pdf`, including *Acer palmatum* for class 11.

The [independent calculation](../../../scientific-plotting/templates/leaf-series/measure.py) counts all foreground pixels as unit squares and takes the convex hull of their corners. The numerical differences describe these records. They do not identify the method behind the published values or establish an error. No independence of specimens or population inference is assumed.

## Rebuild the pair

From a checkout with Python 3.12 or later, preferably in a fresh virtual environment, run

```sh
python -m pip install -r scientific-plotting/requirements.txt
L=scientific-plotting/templates/leaf-series
python "$L/plate.py" --out leaf-figures
python "$L/verify.py" leaf-figures
```

The [checker](../../../scientific-plotting/templates/leaf-series/verify.py) independently triangulates the hull, measures exported SVG paths including holes, reads the plotted positions from the PDF axes, and checks the printed matrix and rank lines. To check the committed figures, run `python "$L/verify.py" examples/scientific-plotting/leaves/proof`. The [source selection script](prepare.py) can reproduce the inputs from [the UCI archive](https://archive.ics.uci.edu/static/public/288/leaf.zip) with `python examples/scientific-plotting/leaves/prepare.py /path/to/leaf.zip leaf-input`.

The 183 mm figures use the existing `contrast_three` palette, Python 3.12.9, Matplotlib 3.11.2 and pypubfigs 1.2.0. See [software and data citations](../../../scientific-plotting/references.bib). OpenAI Codex assisted with code, layout and review. The checks cover the supplied files. Human reader testing and physical print review remain open.

[Browse all plotting examples](../)
