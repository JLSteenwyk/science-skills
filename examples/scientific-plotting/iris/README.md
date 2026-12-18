# Two flowers at one point

**[Open the PDF](proof/figure.pdf)** · [Interactive SVG](proof/figure.svg) · [150 records](iris.csv) · [Caption](proof/figure.caption.txt) · [Alt text](proof/figure.alt.txt)

![An original iris drawing beside a scatterplot with split symbols. Flowers 073 and 124 share petal and sepal lengths, but 124 has a wider petal and sepal.](proof/figure.png)

Find the ring in **b**. A conventional scatterplot would put two species at exactly that point. The left half of the diamond belongs to 073 and the right half of the square belongs to 124. They are the only two records from different species with identical lengths in this table.

| Flower | Species | Petal length × width | Sepal length × width |
|---|---|---:|---:|
| 073 | *Iris versicolor* | 4.9 × 1.5 cm | 6.3 × 2.5 cm |
| 124 | *Iris virginica* | 4.9 × 1.8 cm | 6.3 × 2.7 cm |

**Explore the measurements.** Download the SVG and open it directly in a browser. Hover over a symbol or use **Tab** and **Shift+Tab** to read each flower's length × width in centimetres. Try the three *I. setosa* flowers at petal length 1.5 and sepal length 5.1. Their IDs are 020, 022 and 040. GitHub's image preview is static.

## How the figure works

- The [botanical drawing](flower.py) is a schematic of a typical iris. The petal and sepal labels land on named parts of the vector drawing. Form, pose, veins and colour are illustrative.
- The scatterplot shows 99 singletons, 21 pairs and three triples at 123 distinct positions. One piece represents one flower. The enclosing symbol stays at the measured coordinates. Splits record counts, not proportions of a flower.
- Panel **c** uses 5 mm on the page for 1 cm in the table, in both directions, at the native 183 mm width. Only the length and maximum width are measured. The contours are illustrative. The width guides end on the measured limits.
- The two widths help distinguish this pair. The figure does not test how well widths identify species in new data.

## Rebuild and check

Use Python 3.12 or later from the repository root. A fresh virtual environment is recommended. The input table is included.

```sh
python -m pip install -r scientific-plotting/requirements.txt
I=examples/scientific-plotting/iris
python "$I/figure.py" --out iris-rebuilt
python "$I/verify.py" iris-rebuilt
```

The [reader](verify.py) uses the printed axis ticks to recover the length pairs, checks the coloured interiors and gaps in the PDF, measures the four outlines and width guides, and compares every SVG readout with the original rows. Run `python "$I/verify.py"` to check the files committed here. Use a new output name for each rebuild. The [figure code](figure.py) uses the [skill's physical canvas](../../../scientific-plotting/templates/plates/canvas.py) and its SVG grouping tools.

## Sources and limits

Fisher, R. (1936). [*Iris*](https://doi.org/10.24432/C56C76). UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [archive](https://archive.ics.uci.edu/static/public/53/iris.zip) includes two versions. We used `bezdekIris.data`, which incorporates the corrections to rows 35 and 38 documented by [UCI](https://archive.ics.uci.edu/dataset/53/iris). IDs are one-based row numbers, padded for display. We added column names and replaced the species hyphen with a space. To check the transcription, run `python "$I/prepare.py" /path/to/iris.zip > iris-check.csv` and `cmp iris-check.csv "$I/iris.csv"`. The [transcriber](prepare.py) verifies the source member's SHA-256.

The original path drawing follows anatomical descriptions in the [Flora of the Pacific Northwest](https://www.pnwherbaria.org/florapnw/treatmentpdfs/Iris_FloraPNW_Revised.pdf) and [Native Plant Trust's iris key](https://gobotany.nativeplanttrust.org/dkey/iris/). The three species use `contrast_three` from [pypubfigs](https://doi.org/10.1128/MRA.00871-21). The schematic also uses `muted_nine`. These examples were prepared with OpenAI Codex assistance, Python 3.12.9, Matplotlib 3.11.2 and pypubfigs 1.2.0. See the [software citations](../../../scientific-plotting/references.bib) and check [artwork policies](../../../scientific-plotting/references/journals.md) before reuse.

[Browse all plotting examples](../)
