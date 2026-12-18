---
name: scientific-plotting
description: Create, critique, or restyle scientific plots, bespoke biological illustrations, mechanism cartoons, graphical abstracts, and multi-panel figures in R or Python with ggpubfigs or pypubfigs. Use to connect drawings to individual observations, verify finished figures and captions against data, test comprehension, compare revisions, or preflight Nature, Science and Cell figures at print size.
---

# Scientific plotting and illustration

Work as both a scientific illustrator and a data analyst. Make it possible to see **what was measured, on which individual, and how that supports the finding**. Follow the user's medium, language, journal, and project conventions. For critique, locate the most consequential reading error first. For a restyle, preserve data, group identities, units, and uncertainty.

## Plan from the evidence

Inspect the actual records, images and annotations. Identify the independent unit, nested observations, pairings, denominators, exclusions, missing values and controls. Write one sentence the evidence supports. Separate any proposed explanation. Never invent measurements, specimen features, controls, precision or mechanisms to fill a layout.

For publication or substantive critique, use [Evidence review](references/evidence-review.md) and [Review the finished proof](references/proof-review.md). Identify the most plausible alternative reading and make a decisive check visible when the evidence permits. For a named journal or submission, read [Journal preparation](references/journals.md) **before drawing**. Confirm the article type, stage, placement and artwork policy. Account separately for primary images, data graphics and AI-assisted schematics. Preserve a data-only alternative when needed.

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

Use the project's workflow. Otherwise favor R for tabular statistics and Python for Python-based analyses. Open only the closest relevant example. Run it from the desired output directory. For complex illustrations, inspect the rendered starter to see how much detail survives at print size. These four starters use **simulated** data.

| Starting point | R | Python |
|---|---|---|
| Original organism drawings, magnified surfaces, scaled specimens and numbered points | [spores/plate.R](templates/spores/plate.R) | [spores/plate.py](templates/spores/plate.py) |
| Tissue sampling, RNA cartoon, pooled reads and individual paired counts | [evidence_template.R](templates/evidence_template.R) | [evidence_template.py](templates/evidence_template.py) |
| Single-column sketches aligned with data rows | [rows_template.R](templates/rows_template.R) | [rows_template.py](templates/rows_template.py) |
| Single-column distribution | [plot_template.R](templates/plot_template.R) | [plot_template.py](templates/plot_template.py) |

Both distribution starters accept `--journal nature`, `science`, `science-art` or `cell` with the [profiles](references/journal-profiles.csv) in place. For the other simulated starters, set the target dimensions and type in the source. Keep the [spores folder](templates/spores/) together. Its reader checks the example's specific layout. Adapt the expected keys, geometry and limits to the real study. Replace example data, assumptions, headings and simulation labels together. Keep demonstrations explicitly labeled as simulated.

For **real observations**, see the [Palmer study](references/palmer-study.md) and [Python figure](templates/bills/figure.py). It pairs a bill diagram with two measured traits, preserves coincident points, checks a pooled association by species and season, and recomposes the same evidence at two widths.

## Render, test and deliver

For a first proof, read the result from the **marks before the caption**. For a revision, compare it with the reviewed file and the list of intended edits. Follow [the proof review](references/proof-review.md) for independent checks and [compare_proofs.py](scripts/compare_proofs.py) for a revision. Use [reader_test.py](scripts/reader_test.py) to compare matched versions when the value of an illustration is uncertain. Keep ordinary exploratory plots lightweight.

- Set the final width before drawing. Use the journal's sizes and panel case. Without a target, try 89 or 178 mm and 8–10 pt labels. Use appropriate italics and mathematical notation. Reflow crowded panels before shrinking type.
- Export plots and line art as PDF with embedded fonts or SVG with editable text. Keep an editable source and avoid automatic tight cropping. Supply raster formats at the venue's effective resolution. Preserve original pixels for primary images.
- For manuscript PDFs run [preflight.py](scripts/preflight.py) with the intended width, expected panel letters, caption and alt text. Supply source-derived checks for key claims when practical. Follow [the commands and limits](references/journals.md#preflight-the-actual-pdf). If unavailable, check manually and state what remains unverified. Never certify submission readiness from a file check.
- **Inspect the saved figure** at final size and in grayscale. Check anatomy, label bounds, overlaps, leader endpoints, axis alignment and scale bars. Trace an ordinary observation and an exception from source to drawing, mark and denominator. Recompute key results independently. Reconcile each summary, header, unit, symbol, caption and accessible description with its contributing rows. Check that the rendered marks are visible even when the file contains all records. Correct errors and render again.
- Deliver rerunnable source, shareable inputs or their locations, transformations, seeds and requested exports. For publication include a caption, alt text and outstanding review items. Explain sampling units, summaries, uncertainty, schematic parts, evidence limits and artwork provenance. Credit Steenwyk and Rokas (2021) for either palette package and cite plotting libraries actually used. Report actual versions and AI assistance. See [references.bib](references.bib) and [methods examples](references/style.md#methods-and-acknowledgment-text).
