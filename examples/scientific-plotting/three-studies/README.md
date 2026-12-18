# What does a summary leave out?

[Full PDF](proof/figure.pdf) · [Editable SVG](proof/figure.svg) · [Records](proof/records.csv) · [Caption](proof/figure.caption.txt) · [Alt text](proof/figure.alt.txt) · [Code](compose.py)

![Iris petal and sepal measurements above four counts of flowers with a match. A measured maize pair above 15 differences by pot. Two oak leaf masks above the ranks of all 12 leaves.](proof/figure.png)

Each column starts with an individual comparison and ends with the full group. The three studies have different units and sampling designs. Read down a column. The axes and the local keys apply only to that case.

## Follow the observations

| Case | What the drawing shows | Where to check it |
|---|---|---|
| **a · Iris** | The only cross-species match on both lengths is 073 and 124. The lengths agree, but the widths differ. | [Explore all 150 flowers](../iris/). Of the 51 records sharing both lengths with another record, just **102 and 143** still have a match on all four dimensions. Each bar counts flowers. The categories overlap. |
| **b · Maize** | I-02 has the most negative paired difference. The crossed seedling is 21.2725 cm shorter than its partner. | [Find the two heights and compare the pot means](../benchmark/botany/). Thirteen of 15 pairs have positive differences. I-02 and IV-04 are the exceptions. Close points in pots II and III are separated vertically to preserve each horizontal measurement. |
| **c · Oak** | The two leaves that exchange ranks are 05-03 and 05-05. Their mask percentages differ by about 0.022 percentage points. | [Compare the masks and the source table](../leaves/). In companion panel c, use row 05 and columns 03 and 05. Panel f shows the same two lines crossing. Ten other oaks keep their ranks. The difference does not establish a measurement error. |

At the native 183 mm width, the iris outlines use 3 mm per centimetre in both directions. The maize tip heights use 0.42 mm per centimetre from a common soil line. The contours of the flowers and seedlings are schematic. The leaves are actual binary outlines fitted separately to their spaces. Blue shows the leaf. Gold fills the rest of its convex hull. Header drawings identify subjects and have no physical scale.

## Rebuild the figure

Use a checkout of the repository with Python 3.12 or later. All source records and drawings are included.

```sh
python -m pip install -r scientific-plotting/requirements.txt
T=examples/scientific-plotting/three-studies
python "$T/compose.py" --out three-studies
python "$T/check.py" three-studies
```

Run `python "$T/check.py"` to check the files committed here. The [checker](check.py) recovers measurements from the saved PDF and SVG, compares the four counts with pairwise matches, checks the scaled flower and seedling drawings and traces the rank lines to the original leaf masks. It also samples pixels inside the bars and maize points.

The [record table](proof/records.csv) has one row per observation per comparison. A blank `svg_id` in panel a means the flower has no match on that combination and contributes zero to that bar. For b and c, each point or connection has its own key in [marks.json](proof/marks.json). Open the downloaded SVG in a browser and hover over bars, points or lines to see the contributing IDs.

## Use this arrangement for another question

The composition follows [Figure 5 of Yoon et al., bioRxiv v1](https://www.biorxiv.org/content/10.64898/2026.12.17.774882v1.full.pdf#page=18). Each of the three columns here corresponds to one case in a row. Use [`Box.split` and `case_header`](../../../scientific-plotting/templates/plates/series.py) to share alignment and typography while giving each question its own drawing and evidence. Keep one identifier and one measure in common with each detailed figure. See the [guide to illustrated series](../../../scientific-plotting/references/illustrated-series.md).

The [flowers](../iris/iris.csv) come from Fisher's [UCI Iris](https://doi.org/10.24432/C56C76) corrected table. The [maize records](../benchmark/botany/brief/maize.csv) transcribe [Darwin (1876), Table XCVII](https://darwin-online.org.uk/converted/pdf/1876_Fertilisation_F1249.pdf#page=251). The [masks and table](../../../scientific-plotting/templates/leaf-series/input/) come from Silva and Marçal's [UCI Leaf](https://doi.org/10.24432/C53C78), class 05, *Quercus robur*. Both UCI sources use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The supporting studies above describe the selections, transformations and drawing sources. These are descriptive examples.

The figure uses the `contrast_three` palette with pypubfigs 1.2.0, Matplotlib 3.11.2 and Python 3.12.9. See the [citations](../../../scientific-plotting/references.bib). OpenAI Codex assisted with the drawings, code and review. Check the [destination journal’s artwork policy](../../../scientific-plotting/references/journals.md) and test legibility with readers before reuse.

[Browse all examples](../)
