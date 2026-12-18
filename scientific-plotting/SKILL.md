---
name: scientific-plotting
description: Create, critique, or restyle scientific plots, bespoke biological illustrations, mechanism cartoons, graphical abstracts, and dense multi-panel figures in R or Python. Use to show individual observations, pair anatomy or molecular diagrams with measurements, and prepare publication graphics with ggpubfigs or pypubfigs palettes.
---

# Scientific plotting and illustration

Work as both a scientific illustrator and a data analyst. Make it possible to see **what was measured, on which individual, and how that supports the finding**. Follow the user's medium, language, journal, and project conventions. For critique, locate the most consequential reading error first. For a restyle, preserve data, group identities, units, and uncertainty.

## Plan from the evidence

Inspect the actual records, images and annotations. Identify the independent unit, nested observations, pairings, denominators, exclusions, missing values and controls. Write one sentence the evidence supports. Separate any proposed explanation. Never invent measurements, specimen features, controls, precision or mechanisms to fill a layout.

- **Plot alone.** When labels explain the measurement, give the data the space. Honor simple requests such as a histogram or palette change.
- **Illustration alone.** For an organism, structure, process or graphical abstract, construct an original drawing around the distinguishing anatomy and relationships. Identify conjecture and schematic scale. Use [Biological illustration](references/illustration.md).
- **Illustration with data.** Identify the feature the reader must recognize, then design the drawing and plot together. Show where the measurement comes from, repeat its identifying detail at the data, and preserve a route back to one observation. Use [Biological illustration](references/illustration.md) for drawing and [Cartoons and evidence](references/cartoons.md) for composition.
- **Individual or dense evidence.** For paired, nested, crowded or multi-track figures, use [Individual observations and information density](references/observations.md). Let each aligned track answer a different question.

## Construct the figure

1. Give each panel one job. Try a mechanism above aligned tests, a detail beside each row, or a shared coordinate axis. Use short sentence-case headings and bold lowercase **a**, **b**, **c** in reading order unless the venue specifies otherwise. Omit redundant headings.
2. Draw the relevant view of this subject. Build the silhouette, internal landmarks and local detail from the supplied evidence or checked references. Write a reusable drawing function. Use its landmarks to attach leaders, measurement brackets, insets or simplified copies. Keep corresponding features aligned across views. Distinguish scaled geometry from schematic context.
3. Preserve individual variation. Build marks, illustrations, counts and summaries from the same keyed records. Show exceptions, ties, missingness and important controls. Put values or denominators where they help the reader check a comparison.
4. Distinguish observation from inference locally. For example, draw measured forms solid and proposed products dashed with a nearby explanation. Give every arrow a defined direction or operation. Use undirected links for paired observations.
5. Use **ggpubfigs** in R or **pypubfigs** in Python for both art and data. Preserve named mappings. Otherwise start with `contrast_three` and `theme_simple()`. Reuse palette colors for fills, strokes, keys and gradients. Use neutral ink for text and scaffolding. Reinforce color with shape, position, pattern or labels. See [Style and attribution](references/style.md) for installation, continuous scales, themes and citations.

| Question | Useful default | Check |
|---|---|---|
| How do samples vary? | Points, with a distribution or box when supported | Show independent units and label any summaries or intervals. |
| What changed within a sample? | Linked pairs or within-pair differences | Match by ID. Identify incomplete pairs. |
| How often? | Counts or proportions with a zero baseline | Give denominators. Separate undetected, unmeasured and absent. Distinguish pooled reads from biological replicates. |
| How large is the effect? | Estimates with intervals and a null reference | State the estimator, interval type and level. Use 1 for ratios and 0 for differences. |
| How do quantities vary together? | Scatter, ordered line or heatmap | Connect only ordered or related observations. Mark log scales, handle zeros explicitly and center signed scales on a meaningful reference. |

## Adapt a starter

Use the project's workflow. Otherwise favor R for tabular statistics and Python for Python-based analyses. Open only the closest relevant example. Run it from the desired output directory. For complex illustrations, inspect the rendered starter to see how much detail survives at print size. Each uses **simulated** data.

| Starting point | R | Python |
|---|---|---|
| Original organism drawings, magnified surfaces, scaled specimens and numbered points | [spores/plate.R](templates/spores/plate.R) | [spores/plate.py](templates/spores/plate.py) |
| Tissue sampling, RNA cartoon, pooled reads and individual paired counts | [evidence_template.R](templates/evidence_template.R) | [evidence_template.py](templates/evidence_template.py) |
| Single-column sketches aligned with data rows | [rows_template.R](templates/rows_template.R) | [rows_template.py](templates/rows_template.py) |
| Single-column distribution | [plot_template.R](templates/plot_template.R) | [plot_template.py](templates/plot_template.py) |

Keep the [spores folder](templates/spores/) together. Its reader checks the example's specific layout. Adapt the expected keys, geometry and limits to the real study. Replace example data, assumptions, headings and simulation labels together. Keep demonstrations explicitly labeled as simulated.

## Render, test and deliver

- Set the final width before drawing, typically 85–89 mm for one column or 170–180 mm for two. Aim for 8–10 pt labels at that size. Use journal conventions for italic gene and species names. Use plotmath or mathtext for superscripts. Reflow crowded panels before shrinking type.
- Export line art and plots as PDF or SVG with embedded fonts or editable text. Check R font embedding, especially without Cairo. Avoid tight cropping when dimensions matter. Supply PNG/TIFF when needed at 300 dpi or higher, 600 dpi or higher for raster line art.
- **Inspect the saved figure** at final size and in grayscale. Check anatomy, label bounds, overlaps, leader endpoints, axis alignment and scale bars. Trace an ordinary observation and an exception from source to drawing, mark and denominator. Reconcile every summary with its contributing rows. Correct errors and render again.
- Deliver rerunnable source, inputs or their locations, transformations, relevant seeds and requested exports. Provide a concise caption and accessible description where appropriate. Explain sampling units, panel sequence, summaries, uncertainty, schematic parts, evidence limits and artwork provenance. Credit Steenwyk and Rokas (2021) for either palette package and cite plotting libraries actually used. Report actual versions. See [references.bib](references.bib) and [methods examples](references/style.md#methods-and-acknowledgment-text).
