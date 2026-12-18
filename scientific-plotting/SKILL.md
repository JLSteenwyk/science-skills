---
name: scientific-plotting
description: Create, critique, or restyle publication figures in R or Python. Use for scientific plots, graphical abstracts, mechanism cartoons, and multi-panel figures that connect diagrams with quantitative evidence. Uses ggpubfigs or pypubfigs colorblind-friendly palettes.
---

# Scientific plotting

Make the comparison easy to see and the limits of the evidence easy to find. Follow the requested deliverable, journal, and project conventions. For a critique, identify the most consequential reading error first. For a restyle, preserve the original data, group identities, units, and uncertainty.

## Choose what to show

Read the actual inputs. Identify the independent unit, pairing, denominators, exclusions, missing values, reference group, and what was measured. Write one sentence the evidence supports. Separately identify any proposed explanation. Never invent measurements, precision, controls, or a biological mechanism to complete a layout.

- **Data alone.** When labels alone explain the measurement, give the data the space. Preserve simple requests such as a histogram or a change of palette.
- **Cartoon alone.** For a process, model, or graphical abstract without measurements, diagram the supplied relationships. Identify conjectural steps and schematic scale. Leave out quantitative marks unless values are available.
- **Cartoon with data.** When the reader needs to know which molecule, event, region, or comparison was counted, illustrate it where the eye needs it. For a mechanism with several tests, start with one explanatory panel above aligned evidence panels. For a single comparison, try a miniature diagram directly beside each data row. Let the number and size of panels follow the evidence.

For either kind of illustration, use [Cartoons and evidence](references/cartoons.md) for composition, drawing, and worked examples. For setup, palette selection, continuous scales, themes, and citation text, see [Style and attribution](references/style.md).

## Connect the parts

1. Give each panel a question to answer. Use short sentence-case headings that state the observation or qualify the model. Use bold lowercase **a**, **b**, **c** in reading order unless the venue specifies otherwise. Omit redundant headings on simple plots.
2. Draw only the features needed to interpret the comparison. Label objects directly. Keep the same orientation, geometry, names, order, and colors for corresponding objects. Repeat the identifying part of the cartoon beside its measurement. A reader should be able to point from the plotted value to the feature that produced it.
3. Separate evidence from inference. For example, use solid outlines for measured forms and dashed outlines for proposed products, with a small key or explicit labels. Reserve arrows for a defined direction or operation. An association alone cannot establish a causal arrow.
4. Use **ggpubfigs** in R or **pypubfigs** in Python across both art and data. Keep existing named mappings. Otherwise start with `contrast_three` for two or three groups and `theme_simple()`. Use package colors for all scientific encodings, including strokes, icons, and gradients. Use black, white, or neutral ink for typography and scaffolding. Avoid library default cycles, rainbow scales, and unrelated accent colors. Duplicate critical distinctions with labels, patterns, position, or shapes.

## Show the measurement honestly

| Question | Useful default | Check |
|---|---|---|
| How do samples vary? | Individual points with a box or distribution when supported by sample size | Show independent units. Avoid a bar of means. Label any summary and intervals. |
| What changed within a sample? | Linked pairs or a plot of within-pair differences | Match by ID. Show missing pairs explicitly. Connect only related observations. |
| How often? | Counts or proportions with a zero baseline | Give denominators, including for zeros. Distinguish undetected, unmeasured, and absent. Separate pooled reads from biological replicates. |
| How large is the effect? | Estimates with intervals and a null reference | State the estimator, interval type and level. Use 1 for ratios and 0 for differences. |
| How do quantities vary together? | Scatter, ordered line, or heatmap | Connect ordered measurements only. Mark log scales, handle zeros explicitly, and center signed scales on a meaningful reference. |

Keep units on axes and comparable ranges aligned. Label controls and sample sizes close to the marks. Use whitespace and light rules to group related parts. Avoid decorative icons, redundant legends, and 3D effects.

## Build and deliver

Use the requested language or the project's existing workflow. Otherwise favor R for tabular statistics and Python for Python-based analyses. Adapt the nearest standalone starter. Each runs in the output directory with **simulated** data.

| Starting point | R | Python |
|---|---|---|
| Single-column sketches aligned with data rows | [rows_template.R](templates/rows_template.R) | [rows_template.py](templates/rows_template.py) |
| Single-column distribution | [plot_template.R](templates/plot_template.R) | [plot_template.py](templates/plot_template.py) |
| Vector cartoon, composition bars, paired observations | [evidence_template.R](templates/evidence_template.R) | [evidence_template.py](templates/evidence_template.py) |

Replace example data, assumptions, headings, annotations, and simulation labels together. Derive values and counts from the same records as the plotted marks. Keep simulated data clearly identified in demonstrations. For a real figure, provide rerunnable source, inputs or their locations, transformations, seeds where relevant, and the requested exports.

- Set the final width before drawing, typically 85–89 mm for one column or 170–180 mm for two. Aim for readable 8–10 pt labels at final size. Reflow or split a crowded figure before shrinking text. Use journal conventions for italic gene and species names. Use plotmath in R or mathtext in Python for superscripts.
- Save line art and plots as PDF or SVG. Use embedded fonts or editable SVG text. In R, check font embedding if Cairo is unavailable. In Python, avoid tight cropping when the final dimensions matter. Keep the physical canvas fixed through export. Supply PNG/TIFF when needed at 300 dpi or higher, 600 dpi or higher for raster line art.
- Render the **saved** artifact. Check final-size labels, bounds, overlaps, leader endpoints, reading order, comparable axes, and grayscale distinctions. Trace a value from input to label, including its denominator. Check that a reader can identify what remains untested without relying on color. Fix and render again.
- Supply a concise caption when appropriate. Explain the panel sequence, units, independent sample sizes, summaries, uncertainty, symbols, schematic scale, and relevant limitations. Credit Steenwyk and Rokas (2021) for either palette package and cite the plotting libraries actually used. Report actual versions. Use [references.bib](references.bib) and the [methods examples](references/style.md#methods-and-acknowledgment-text).
