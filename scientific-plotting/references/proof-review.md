# Read the finished proof

Use this for publication figures, substantive critique, crowded artwork or revisions. A quick exploratory plot rarely needs a reader experiment. All commands below run from the installed skill with Python ≥3.12 and PyMuPDF ≥1.25.3. Keep data, keys and proof copies in an appropriate working directory.

## First reading

1. Read the export at its intended size with the caption hidden. State the comparison, unit, direction, magnitude, denominator and strongest exception you can recover. Point to the marks that support each answer. Record ambiguity before consulting the narrative. Repeat in grayscale. Inspect the actual manuscript placement.
2. Build a separate answer key from raw records, measurement definitions and the analysis plan. Read the source again with independent code where practical. Do not generate the expected values by importing the plotting script or copying its summaries. Confirm exclusions, grouping and unit of replication. When sources are unavailable, identify exactly what remains unverified.
3. Recover values geometrically. Pair printed ticks with their strokes and invert the scale, including any log transform. Check sign against the null, interval endpoints, mark centers, stems, group symbols, headers and order. Compare the graphic, printed number and independent result, allowing only the stated rounding and rendering tolerance. Resolve disagreements even if the text is correct.
4. Trace measurement guides to the documented anatomical landmarks, then to the same landmarks on the exported drawing. Where a drawing encodes dimensions, recover them from the printed scale bar. Verify each enlargement against its own magnification or dimension labels. Check the direction of every operation and distinguish measured, hypothesized and schematic features.
5. Follow an ordinary subject and an exception from raw ID through every view and the summary. Inspect the actual rendered pixels over points, ties, leaders, masks and fitted lines. Compare visible supports with the expected count of distinct positions. Use the [collision remedies](observations.md#collisions-and-gaps) when needed.
6. Read the title, caption, alt text, table and editable figure description against the same key. Check directional words, group names, units, counts, uncertainty and exclusions as well as numbers. Preserve meaningful differences in what each medium should communicate.

## Automated checks on a new study

Use [preflight.py](../scripts/preflight.py) on a saved single-page PDF from any plotting language. The default visibility screen samples repeated small filled or outlined vector shapes across the page. It reports flat regions under `mark_visibility` with centers in native mm from the upper left. These are candidates for inspection. Some will be keys, uniform fills or intentionally clipped textures, such as pores behind the stem in the spore drawing. A visibility warning alone leaves exit status 0. Use explicit checks for important records. A rasterized scatterplot may yield no candidates. A nearby mark, fine texture or partially covering line can escape this screen.

For important claims add a JSON array of source-derived checks. Write it with a separate calculation, or use a hand-worked key. For example, these entries refer to the 183 mm illustrated [Palmer proof](palmer-study.md).

```json
[
  {"id":"x unit","target":"pdf","expect":"Bill length (mm)","count":1},
  {"id":"pooled label","target":"pdf","expect":"−0.24","box_mm":[55,83,62.5,89]},
  {"id":"pooled diamond","target":"mark","expect":"#1f1f1f","box_mm":[32.4,85.6,33.1,86.4]},
  {"id":"eligible records","target":"caption","expect":"Of 344 records, 342 have both measurements."},
  {"id":"pooled sign","target":"alt","expect":"pooled r is −0.24"}
]
```

```bash
python scripts/preflight.py results/bills_nature.pdf --journal nature --panels abc \
  --caption results/bills_nature.caption.txt --alt results/bills_nature.alt.txt \
  --checks checks.json --out review/first
```

- Give each check a distinct `id`. For `pdf`, `caption` and `alt`, `expect` is a literal phrase. Whitespace and Unicode minus are normalized. Supply a nonnegative `count` for exactly that many matches, including zero to forbid a phrase. Otherwise require at least one. Keep PDF regions wide enough to include complete glyphs. For requested labels the checker skips hidden PDF text and characters over a flat patch. Inspect overlapping glyphs and patterned backgrounds yourself. A paraphrase can require review. Matching a fragment cannot exclude a contradiction elsewhere.
- `box_mm` gives left, top, right and bottom from the displayed page's upper left at **native PDF size**, even when checking a different placed width. It is optional for `pdf` and required for `mark`. Derive new boxes for a reflow.
- For `mark` use `contrast` to find local variation or a composited `#RRGGBB` to find at least three pixels within 12 levels per channel. Use `count: 0` to require absence. Keep the region tight and away from nearby ink. Color and contrast checks cannot establish identity or exact coordinates. Inspect low contrast, hidden text, coincident marks and partial coverage directly.
- For a full, study-specific calculation see [check_proof.py](../templates/bills/check_proof.py). It reads the exported labels and geometry independently of the drawing code. For scaled illustrations, [check_plate.py](../templates/spores/check_plate.py) reads the same measurements from R and Python PDFs. Adapt the scientific assumptions and the extraction rules together.

## Does the drawing help?

Compare a matched text-only explanation and an illustrated one. Keep the underlying records, scales, labels, caption, physical dimensions and data panels fixed. Specify the reading error the drawing should prevent before reviewing results. Decide which differences in interpretation would change the science.

```bash
python scripts/reader_test.py text.pdf illustrated.pdf --caption shared.txt --out private/readers
```

[reader_test.py](../scripts/reader_test.py) writes two self-contained HTML sheets and a private `key.txt` in a new directory. It randomizes file labels and strips PDF metadata by rendering each page. It checks page size, not equivalence of the data. Use `--questions prompts.txt` for neutral, one-per-line prompts. Avoid leading with the expected result. Use the same questions in both versions.

- When readers are available, balance first exposures across unfamiliar readers. Provide one sheet per reader through an authorized channel. Keep the key and alternate version private. Print at actual size or check on-screen scaling. Each sheet keeps first answers visible when the caption is revealed and supports a local text download. It sends nothing.
- Score each task separately against the source key. Record correct, incorrect, uncertain or legitimately unknowable, the first-reading denominator, the cue cited, use of enlargement and changes after the caption. Check whether the drawing improves landmark recognition without harming quantitative reading or suggesting an unsupported mechanism. Revise the cue and retest with fresh readers. Separate preference from comprehension.
- Test the accessible description and table separately with the same scientific questions. When nobody else is available, perform a structured self-review and label it as such. An AI reading is a pilot. Report actual evidence and unresolved human review, never invented readers, scores or generalizations.

## Review a revision

Keep the author's reviewed baseline intact. List intended changes and freeze the associated data, scripts and text. If approval is unknown, identify the comparison as provisional. With NumPy installed, run [compare_proofs.py](../scripts/compare_proofs.py).

```bash
python scripts/compare_proofs.py earlier/Fig1.pdf revised/Fig1.pdf --out review/changes.html
```

Supply adjacent `Fig1.caption.txt`, `Fig1.alt.txt` and `Fig1.svg` as available in each directory. The local report compares page geometry, a 300 ppi rendering, words in both text files and SVG bytes. The report localizes clusters of changed pixels and compares font names and sizes for uniquely matched text labels. Separate edits may share one region. PDF metadata alone and text whitespace are ignored. A resized page requires manual alignment. Compare added, removed and changed items with the requested edits. Inspect editable layers separately. Changes to software or fonts may affect rendering.

Exit 0 means the checked content matched, 1 means review differences, 2 means the inputs or output path need attention. The optional HTML path must be new. The report contains figure content. A match can preserve an earlier scientific error. Repeat independent checks for changed claims and review every unexplained difference before accepting a new baseline.
