# Example: scientific-plotting

**Prompt:** `/scientific-plotting make a figure of growth rate by treatment`

The skill's two starting templates produce the same figure in R and in Python. Both figures show every data point over a boxplot, use the ggpubfigs `ito_seven` palette with one fixed color per group, label the y axis with units, and are exported at single-column width (89 mm) as a PDF and a 300 dpi PNG.

| R (ggplot2 + ggpubfigs) | Python (matplotlib/seaborn + pypubfigs) |
|:-:|:-:|
| ![R figure](figure_r.png) | ![Python figure](figure_python.png) |
| [`plot_template.R`](../../scientific-plotting/templates/plot_template.R) · [PDF](figure_r.pdf) | [`plot_template.py`](../../scientific-plotting/templates/plot_template.py) · [PDF](figure_python.pdf) |

The data are simulated inside each template. R and Python use different random number generators, so the points differ between the two panels.

**Citation added by the skill:** Steenwyk JL, Rokas A. 2021. ggpubfigs: colorblind-friendly color palettes and ggplot2 graphic system extensions for publication-quality scientific figures. *Microbiology Resource Announcements* 10(44):e00871-21. https://doi.org/10.1128/MRA.00871-21
