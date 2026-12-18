# Palettes, themes and attribution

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
python -m pip install pypubfigs matplotlib "seaborn>=0.13" numpy pandas
```
```python
import matplotlib.pyplot as plt
import seaborn as sns
from pypubfigs import friendly_pal, theme_simple
```

For the adaptive figure families, use [the renderer dependencies](../requirements.txt) and [first proof instructions](figure-starters.md). The Python distribution starter also uses this environment. The full gallery was tested with Python 3.12 and R 4.6. The spore illustration in R uses grid clipping paths, which require a capable graphics device such as Cairo.

Check the project environment first. Tell the user before installing packages. Use only the packages needed for this figure.

## Palettes

Both packages provide the same palettes under the same names. Each name gives the number of colors (for example, `ito_seven` has 7).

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

### Applying a palette
- Map each group to the same color in every figure of a manuscript. Define one named color vector at the top of the script and reuse it.
- `retro_four` contains a near-white color (`#F9F4EC`) that disappears on a white background. Use it only on dark themes or drop that color.
- `wong_eight` contains black. `bright_seven` and `vibrant_seven` contain grey (`#BBBBBB`), which works well for an "other" or background category.
- For more than 9 categories, color is no longer a reliable cue. Prefer faceting or direct labels. Pool rare groups only when scientifically justified and disclosed. Use `tableau_ten` or `glasbey_twelve` only when that is impossible, and add shapes or labels as a second cue.
- Never rely on color alone for a key distinction. Add shape, line type, facets, or direct labels when the distinction matters.
- For diverging data (e.g., log fold change, z-scores), build the scale from two contrasting palette colors with a neutral midpoint, such as `#004488` and `#BB5566` from `contrast_three` with white at zero. Keep limits and normalization consistent across comparable panels.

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
sns.boxplot(data=df, x="group", y="value", hue="group", palette=pal[:3],
            saturation=1, legend=False)

# stable mapping across figures
group_cols = dict(zip(["Control", "Drug A", "Drug B"], friendly_pal("ito_seven")[:3]))
sns.scatterplot(data=df, x="x", y="y", hue="group", palette=group_cols)

# continuous (friendly_pal returns RGBA tuples; wrap in a colormap)
from matplotlib.colors import ListedColormap, LinearSegmentedColormap
cmap = ListedColormap(friendly_pal("viridis_eight", n=256, type="continuous"))
plt.imshow(matrix, cmap=cmap)

# diverging
from matplotlib.colors import CenteredNorm
low, high = friendly_pal("contrast_three")[:2]
div = LinearSegmentedColormap.from_list("div", [low, "white", high])
plt.imshow(matrix, cmap=div, norm=CenteredNorm(vcenter=0))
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

## Methods and acknowledgment text

Use the project’s scientific writing conventions. Name only tools actually used. Adapt one of these examples.

> Figures were generated in R v4.4.1 using ggplot2 v3.5.1 (Wickham 2016) with colorblind-friendly color palettes and themes from ggpubfigs (Steenwyk and Rokas 2021).

> Figures were generated in Python v3.12 using matplotlib v3.9 (Hunter 2007) and seaborn v0.13 (Waskom 2021) with colorblind-friendly color palettes and themes from pypubfigs, the Python implementation of ggpubfigs (Steenwyk and Rokas 2021).

Replace each version number with the installed version (`packageVersion("ggplot2")` in R, `matplotlib.__version__` in Python).

## Citations

Cite ggpubfigs for both R and Python figures. Cite the plotting library as well. BibTeX entries are in [references.bib](../references.bib).

- **ggpubfigs (always).** Steenwyk JL, Rokas A. 2021. ggpubfigs: colorblind-friendly color palettes and ggplot2 graphic system extensions for publication-quality scientific figures. *Microbiology Resource Announcements* 10(44):e00871-21. https://doi.org/10.1128/MRA.00871-21
- **ggplot2 (R).** Wickham H. 2016. *ggplot2: Elegant Graphics for Data Analysis*. Springer-Verlag, New York. https://doi.org/10.1007/978-3-319-24277-4
- **matplotlib (Python).** Hunter JD. 2007. Matplotlib: a 2D graphics environment. *Computing in Science & Engineering* 9(3):90-95. https://doi.org/10.1109/MCSE.2007.55
- **seaborn (Python, if used).** Waskom ML. 2021. seaborn: statistical data visualization. *Journal of Open Source Software* 6(60):3021. https://doi.org/10.21105/joss.03021

If other packages are used (e.g., patchwork, ggtree, cowplot), run `citation("pkg")` in R or check the package documentation for the correct reference. Never invent one.
