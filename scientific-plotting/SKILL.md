---
name: scientific-plotting
description: Make publication-quality, colorblind-friendly scientific figures (scatter, bar, box, violin, histogram, line, heatmap, multi-panel) in R or Python. R plots use ggplot2 with ggpubfigs palettes and themes; Python plots use matplotlib/seaborn with pypubfigs. Use whenever the user asks to plot, chart, graph, or visualize data, or to restyle or recolor an existing figure.
---

# Scientific plotting

Every figure must use a colorblind-friendly palette from ggpubfigs (R) or pypubfigs (Python). Do not use default ggplot2, matplotlib, or seaborn colors, rainbow or jet colormaps, or hand-picked hex codes that are not from these packages. Cite ggpubfigs whenever either package is used (see "Citations").

## Choose the language

- If the user names a language, or the project already uses one, use that.
- Otherwise, use R for statistical and tabular figures and Python when the data are already in a Python workflow.
- Always produce a standalone, rerunnable script that saves the figure to a file. Do not rely on interactive display only.

## Setup

R
```r
# install.packages(c("ggplot2", "devtools"))
# devtools::install_github("JLSteenwyk/ggpubfigs")
library(ggplot2)
library(ggpubfigs)
```

Python
```bash
pip install pypubfigs matplotlib seaborn
```
```python
import matplotlib.pyplot as plt
import seaborn as sns
from pypubfigs import friendly_pal, theme_simple
```

Do not install packages without telling the user. If a package is missing, show the install command.

## Palettes

Both packages provide the same palettes under the same names. Each name gives the number of colors (e.g., `ito_seven` has 7).

| Number of groups | Recommended palette | Alternatives |
|---|---|---|
| 2 to 3 | `contrast_three` | `zesty_four` |
| 4 | `zesty_four` | `ibm_five`, `ito_seven` |
| 5 | `ibm_five` | `nickel_five`, `ito_seven` |
| 6 to 7 | `ito_seven` | `bright_seven`, `vibrant_seven` |
| 8 | `wong_eight` | `tol_eight` |
| 9 | `muted_nine` | — |
| 10 to 12 | `tableau_ten`, `glasbey_twelve` | Reduce the number of groups instead (see below) |
| Continuous or sequential | `viridis_eight`, `cividis_eight` | Interpolate with `type = "continuous"` |

Rules for using them:
- Map each group to the same color in every figure of a manuscript. Define one named color vector at the top of the script and reuse it.
- `retro_four` contains a near-white color (`#F9F4EC`) that disappears on a white background. Use it only on dark themes or drop that color.
- `wong_eight` contains black. `bright_seven` and `vibrant_seven` contain grey (`#BBBBBB`), which works well for an "other" or background category.
- For more than 9 categories, color is no longer a reliable cue. Prefer collapsing rare groups into "Other", faceting, or direct labels. Use `tableau_ten` or `glasbey_twelve` only when that is impossible, and add shapes or labels as a second cue.
- Never rely on color alone for a key distinction. Add shape, line type, facets, or direct labels when the distinction matters.
- For diverging data (e.g., log fold change, z-scores), build the scale from two contrasting palette colors with a neutral midpoint, such as `#004488` and `#BB5566` from `contrast_three` with white at zero.

### R usage

```r
# discrete
scale_fill_manual(values = friendly_pal("ito_seven"))
scale_color_manual(values = friendly_pal("contrast_three"))

# stable mapping across figures
group_cols <- setNames(friendly_pal("ito_seven")[1:3], c("Control", "Drug A", "Drug B"))
scale_fill_manual(values = group_cols)

# continuous
scale_fill_gradientn(colors = friendly_pal("viridis_eight", 100, type = "continuous"))

# diverging
scale_fill_gradient2(low = "#004488", mid = "white", high = "#BB5566", midpoint = 0)
```

### Python usage

```python
# discrete
pal = friendly_pal("ito_seven")            # list of hex strings
sns.set_palette(pal)
sns.boxplot(data=df, x="group", y="value", hue="group", palette=pal[:3])

# stable mapping across figures
group_cols = dict(zip(["Control", "Drug A", "Drug B"], friendly_pal("ito_seven")[:3]))
sns.scatterplot(data=df, x="x", y="y", hue="group", palette=group_cols)

# continuous (friendly_pal returns RGBA tuples; wrap in a colormap)
from matplotlib.colors import ListedColormap, LinearSegmentedColormap
cmap = ListedColormap(friendly_pal("viridis_eight", n=256, type="continuous"))
plt.imshow(matrix, cmap=cmap)

# diverging
div = LinearSegmentedColormap.from_list("div", ["#004488", "white", "#BB5566"])
```

## Themes

The same theme names exist in both packages. In Python, call the theme function once before plotting. In R, add the theme to the plot.

| Use | Theme |
|---|---|
| Default for publication figures | `theme_simple()` |
| Small panels that must be readable when reduced | `theme_big_simple()` |
| When readers need to read values off the axes | `theme_grid()`, `theme_big_grid()` |
| Light grey background | `theme_grey()` |
| Slides with dark backgrounds | `theme_black()`, `theme_blue()`, `theme_red()` |

In R, `ggpubfigs::theme_grey()` masks `ggplot2::theme_grey()`. Use the namespaced form `ggpubfigs::theme_grey()` so the intent is explicit.

## Figure-design rules

- Show the data. Prefer points, boxplots or violins with overlaid jittered points, or dot plots with intervals over bar charts of means. Use bar charts for counts and proportions, not for summarizing continuous distributions.
- Always state what error bars represent (SD, SEM, or 95% CI), and give the sample sizes in the legend or on the plot.
- Label every axis with the quantity and its units, such as "Growth rate (h⁻¹)". In R, write superscripts with plotmath (`expression("Growth rate (h"^-1*")")`), because the default `pdf()` device replaces Unicode superscripts with dots. In Python, use mathtext (`r"Growth rate (h$^{-1}$)"`). Use sentence case for labels, and italicize species and gene names (`expression(italic("S. cerevisiae"))` in R, `r"$\it{S.\ cerevisiae}$"` in Python).
- Start bar-chart axes at zero. Use log scales when the data span orders of magnitude, and say so in the axis label.
- Remove chart junk. That means no 3D effects, no unnecessary legends (use direct labels when possible), and no titles inside the plot when the figure legend will carry the title.
- For multi-panel figures, use `patchwork` or `cowplot` in R, or `plt.subplots` or `subplot_mosaic` in Python. Label panels with bold uppercase letters (A, B, C) and keep shared axes aligned.

## Export

- Size the figure at its final printed dimensions. A single column is about 85 to 89 mm (3.35 to 3.5 in), and a full page width is about 170 to 180 mm (6.7 to 7 in). Check the target journal's guidelines.
- Text should be at least 6 to 8 pt at the final size.
- Save vector formats (PDF or SVG) for line art and plots. Save raster formats (PNG or TIFF) at 300 dpi or more, or 600 dpi or more for line art, only when required.
- In R, use `ggsave("fig1.pdf", p, width = 89, height = 70, units = "mm")`.
- In Python, set `plt.rcParams["pdf.fonttype"] = 42` and `plt.rcParams["svg.fonttype"] = "none"` so text stays editable in Illustrator or Inkscape, then run `fig.savefig("fig1.pdf", bbox_inches="tight")`.
- After saving, open or render the file and check it. Labels should not be clipped, the legend should not cover the data, and every color should be distinguishable.

Starting scripts are in `templates/plot_template.R` and `templates/plot_template.py`. Copy and adapt them rather than writing from scratch.

## Methods and acknowledgment text

Follow the `scientific-writing` skill if it is available. An example follows.

> Figures were generated in R v4.4.1 using ggplot2 v3.5.1 (Wickham 2016) with colorblind-friendly color palettes and themes from ggpubfigs (Steenwyk and Rokas 2021).

> Figures were generated in Python v3.12 using matplotlib v3.9 (Hunter 2007) and seaborn v0.13 (Waskom 2021) with colorblind-friendly color palettes and themes from pypubfigs, the Python implementation of ggpubfigs (Steenwyk and Rokas 2021).

Replace each version number with the installed version (`packageVersion("ggplot2")` in R, `matplotlib.__version__` in Python).

## Citations

Cite ggpubfigs for both R and Python figures. Cite the plotting library as well. BibTeX entries are in `references.bib`, and every entry was checked against its DOI record.

- **ggpubfigs (always).** Steenwyk JL, Rokas A. 2021. ggpubfigs: colorblind-friendly color palettes and ggplot2 graphic system extensions for publication-quality scientific figures. *Microbiology Resource Announcements* 10(44):e00871-21. https://doi.org/10.1128/MRA.00871-21
- **ggplot2 (R).** Wickham H. 2016. *ggplot2: Elegant Graphics for Data Analysis*. Springer-Verlag, New York. https://doi.org/10.1007/978-3-319-24277-4
- **matplotlib (Python).** Hunter JD. 2007. Matplotlib: a 2D graphics environment. *Computing in Science & Engineering* 9(3):90-95. https://doi.org/10.1109/MCSE.2007.55
- **seaborn (Python, if used).** Waskom ML. 2021. seaborn: statistical data visualization. *Journal of Open Source Software* 6(60):3021. https://doi.org/10.21105/joss.03021

If other packages are used (e.g., patchwork, ggtree, cowplot), run `citation("pkg")` in R or check the package documentation for the correct reference. Never invent one.
