# One study at different journal widths

> /scientific-plotting Show how penguin bill dimensions relate within species and across species. Explain the measurements, keep each adult visible, and check whether pooling the seasons changes the story.

**Bill length and depth correlate positively within each species and negatively when pooled.** Among 342 complete records the pooled Pearson correlation is −0.24. Within Adélie, Chinstrap and Gentoo penguins it is +0.39, +0.65 and +0.64, respectively. Each of the three breeding seasons shows this same sign pattern. The data include both members of some pairs. These numbers describe the observed records.

![Schematic of bill landmarks, 342 bill measurements and 16 correlations. Within-species slopes are positive and the pooled slope is negative.](bills_nature.png)

**Follow the evidence.** The drawing defines the axes. In the lower cluster, find the ring at 45.1 mm by 14.5 mm. [Gentoo samples 22 and 33](observations.csv) share that position. Search the SVG source for `split-Gentoo-22` to see both IDs. Each counts once. Two of the 344 records lack measurements and appear only in the ledger. The [table of estimates](estimates.csv) records sample sizes, exclusions, fitted ranges and coefficients.

### See the tie at print size

Fitted lines are drawn behind observations. The 89 mm detail keeps the measurement coordinates fixed. Samples 22 and 33 coincide, while 53 is 0.1 mm shallower. The window was selected after inspecting overlap. The main analysis still includes every eligible record.

<img src="detail.png" alt="Ten Gentoo measurements at nine positions. Samples 22 and 33 share 45.1 by 14.5 mm. Sample 53 has depth 14.4 mm at that length." width="445">

[Detail PDF](detail.pdf) · [SVG](detail.svg) · [Ten records](detail.csv) · [Caption](detail.caption.txt) · [Alt text](detail.alt.txt)

## Compare the layouts

| Intended placement | What changes | Editable files and text |
|---|---|---|
| Nature, 183 × 117 mm | Landmark drawing beside the data, four aligned columns of estimates | [PDF](bills_nature.pdf) · [SVG](bills_nature.svg) · [Caption](bills_nature.caption.txt) · [Alt text](bills_nature.alt.txt) |
| Nature, 89 × 156 mm | The drawing moves above the plot. Each correlation and count sits under its own mark. | [PDF](bills_nature_compact.pdf) · [SVG](bills_nature_compact.svg) · [Caption](bills_nature_compact.caption.txt) · [Alt text](bills_nature_compact.alt.txt) |
| Science, 184 × 125 mm | The same 342 measurements appear twice with identical axes. Grouping reveals the reversal. | [PDF](bills_science.pdf) · [SVG](bills_science.svg) · [Caption](bills_science.caption.txt) · [Alt text](bills_science.alt.txt) |
| Cell, 174 × 117 mm, provisional | Revised panel letters and horizontal spacing | [PDF](bills_cell.pdf) · [SVG](bills_cell.svg) · [Caption](bills_cell.caption.txt) · [Alt text](bills_cell.alt.txt) |

![Two scatterplots share the same scales. The pooled fit slopes down, and each of three species fits slopes up. All three seasons show the same reversal.](bills_science.png)

Shrinking the wide Nature PDF to 89 mm makes its smallest text 3.1 pt. The recomposed file keeps body text at 6.3–7 pt. The SVGs group the lettering, anatomy, observations, fits and estimates for further editing. Recheck after any font substitution or manual edit.

These are worked examples. OpenAI Codex (GPT-6) assisted with the analysis, code, schematic, layout and text. The Science example omits the schematic. Check [artwork eligibility, required disclosures and current journal guidance](../../../scientific-plotting/references/journals.md) before submission. Cell’s specific sizing still needs confirmation. The examples carry no editorial approval.

## Build and verify

From the repository root with Python ≥3.12, Matplotlib, pypubfigs, pandas, NumPy and PyMuPDF ≥1.25.3 installed, run the following. Base R provides an additional independent check when available. The example renders offline.

```bash
gallery=examples/scientific-plotting/journals
bash "$gallery/render.sh" /path/to/output
python "$gallery/test_preflight.py"
python "$gallery/test_proof.py"
```

[render.sh](render.sh) rebuilds the table above and runs the [PDF preflight](../../../scientific-plotting/scripts/preflight.py). Without a destination it refreshes the gallery in place. For color vision proofs install `colorspacious` and run the [preflight command](../../../scientific-plotting/references/journals.md#preflight-the-actual-pdf) with `--vision`. Inspect the result at final size.

- [verify.py](verify.py) runs [the independent reader installed with the skill](../../../scientific-plotting/templates/bills/check_proof.py). It matches every position and ID to the [input CSV](../../../scientific-plotting/templates/bills/measurements.csv), checks rendered mark visibility, species keys, anatomical guides and fit endpoints, and reads correlation markers, stems, counts, season headings and printed values. It checks selected caption, alt text and SVG claims. Its rules depend on this study and layout.
- [test_proof.py](test_proof.py) introduces 23 edits on disposable copies, one at a time. They include covered marks, swapped headings, a reversed correlation, a duplicated fit, wrong units, an incomplete SVG tooltip and changes to prose alone. The checks were developed using these cases. They provide regression coverage for this example.
- [verify.R](verify.R) checks the exported ledger against the input and recomputes counts, correlations and regression coefficients using base R. [test_preflight.py](test_preflight.py) exercises the general PDF checker with intentionally flawed exports.

For another design, try the [controlled comparison of two fish figures](../reader-study/). To inspect a later revision of any figure, use the [local comparison report](../../../scientific-plotting/references/proof-review.md#review-a-revision).

## Sources

[Figure code](../../../scientific-plotting/templates/bills/figure.py) · [Drawing](../../../scientific-plotting/templates/bills/anatomy.py) · [Analysis](../../../scientific-plotting/templates/bills/measurements.py) · [Provenance and pinned input](../../../scientific-plotting/references/palmer-study.md)

CC0 measurements from Kristen Gorman and Palmer Station LTER, via [Horst, Hill and Gorman (2020)](https://doi.org/10.5281/zenodo.3960218). See [Gorman, Williams and Fraser (2014)](https://doi.org/10.1371/journal.pone.0090081) for the study. The schematic uses [published measurement definitions](https://allisonhorst.github.io/palmerpenguins/) and the [Australian Museum species description](https://australian.museum/learn/animals/birds/adelie-penguin/). Colors and theme use pypubfigs, [Steenwyk and Rokas (2021)](https://doi.org/10.1128/MRA.00871-21), with [Matplotlib](https://doi.org/10.1109/MCSE.2007.55).
