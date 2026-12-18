# From a leaf tip to a paired difference

**[Illustrated PDF](placement/maize.pdf) · [Editable SVG](placement/maize.svg) · [Measurement-only PDF](placement/measurements.pdf) · [All 15 pairs](proof/differences.csv) · [Caption](proof/figure.caption.txt) · [Alternative text](proof/figure.alt.txt)**

![Two young maize plants share a pot. Their measured heights match the second row of the adjacent table. Two of fifteen signed bars point left and one of four pot means is negative.](proof/figure.png)

Try following **pot I, pair 02**. The crossed plant measured 30.48 cm and the self-fertilised plant measured 51.7525 cm. The same filled circle and open square identify their heights on the second row. Subtracting gives −21.2725 cm. This one pair outweighs the two positive differences in pot I. In pot IV another pair reverses direction, yet that pot’s mean stays positive.

Crossed plants were taller in 13 of 15 pairs and on average in three of the four pots. Equally weighting the 15 pairs gives **+6.6463 cm**. Equally weighting the four pot means gives **+5.7957 cm**. Pot III, with the highest mean and five pairs, receives less weight in the second calculation. These are descriptive contrasts. Sharing a pot matters for interpretation.

## What the drawing encodes

The leaf-tip guides in panel a use 1 mm on paper per centimetre of plant height. The shared baseline, pot, pairing and marked endpoint explain where the two numbers in row I–02 come from. The plant outlines, leaf shapes, posture, number of leaves and pot shape are schematic. The drawing simplifies one shared pot to one pair. Panels b and c use a common row for each pair, with four shaded pot summaries. Panel d changes only the weighting. Values on paper are rounded independently. The calculations use the unrounded measurements.

Three sketch layouts used the same records. The [row arrangement](sketches/sketch-1.png) retained room for both measurements, the sign of the difference and a clear link to the plant pair. The [stacked views](sketches/sketch-2.png) required looking across the labels. [Small multiples](sketches/sketch-3.png) made exact comparisons across pots harder. See the [decision table](sketches/decision.csv). The thumbnails are design studies. The image above shows the [original proof](proof/figure.pdf) with larger type. The first two links use a [Nature size profile](../../../../scientific-plotting/references/journals.md) at the same 183 × 143 mm placement.

## Rebuild and check

Use the [renderer environment](../../../../scientific-plotting/references/figure-starters.md). From this directory, run the following in Python 3.12 or newer. Each output directory must be new.

```sh
python answers/check.py proof/differences.csv
python figure.py --out general
python verify.py brief/maize.csv general
python figure.py --journal nature --out illustrated
python verify.py brief/maize.csv illustrated --checks checks.json
python figure.py --journal nature --data-only --out measurements
```

The first command verifies both the transcribed input and the exported table against a separate decimal transcription. The verifier uses exact fractions and recovers the two scales, the position of all 30 observations, 15 differences, four pot means and both tip-to-soil dimensions directly from the illustrated PDF. It also checks the labels, SVG groups, preview dimensions and text. The numerical test assumes this study and this physical layout.

```sh
S=../../../../scientific-plotting
python "$S/scripts/preflight.py" illustrated/figure.pdf --journal nature --panels abcd \
  --at-width-mm 183 --checks checks.json --alt illustrated/figure.alt.txt \
  --caption illustrated/figure.caption.txt --out print-review --vision
```

[The measurement-only SVG](placement/measurements.svg), [caption](placement/measurements.caption.txt) and [alternative text](placement/measurements.alt.txt) use the same observations. Panels b–d match the illustrated version pixel for pixel when rendered here at 300 ppi. Choose the artwork and its disclosure in light of the journal’s current rules. An export check cannot establish reader comprehension, scientific validity or publication eligibility.

## Compare the first reading

Use the same [neutral caption](reader-caption.txt) and [questions](reader-questions.txt) for the two placement versions. The questions ask readers to identify endpoints, trace one pair, interpret the pot summary, explain the weighting and distinguish measured features from schematic context.

```sh
python ../../../../scientific-plotting/scripts/reader_test.py \
  placement/maize.pdf placement/measurements.pdf --caption reader-caption.txt \
  --questions reader-questions.txt --out private-readers
```

The tool assigns anonymous codes locally. Keep `key.txt` private. With permission, give each reader one HTML file and collect the first answer before revealing the caption. Score each task separately against the source and record zoom or uncertainty. Both forms of panel a explain the measurement. Their local annotations also differ, so interpret the result as a comparison of two complete explanations. Human readers have yet to be tested. See the [evaluation protocol](../../../../scientific-plotting/references/independent-evaluation.md).

## Where the numbers came from

The [historical source](https://darwin-online.org.uk/converted/pdf/1876_Fertilisation_F1249.pdf#page=251) is Charles Darwin (1876), *The Effects of Cross and Self Fertilisation in the Vegetable Kingdom*, Table XCVII, *Zea mays*, p. 234. The [CSV](brief/maize.csv) encodes the printed measurements as integer eighths of an inch. Multiply by 0.3175 to get centimetres. Combine pot and pair to make the key. Keep leading zeros. All 30 measurements contribute.

The original scan resolves two fractional digits that differ across online transcriptions. See the [source check](answers/criteria.md#source-check-before-the-trial). The discrepancies cancel in the overall pair-weighted mean. A check of that mean alone would miss both errors.

The plant drawing was built from vector paths using the anatomical description in the [brief](brief/request.md) and a [maize morphology reference](https://evolution.earthathome.org/grasses/andropogoneae/maize-morphology/). Only the stated heights are measured. No photographs or external illustration assets were used. OpenAI Codex assisted with transcription, code, drawing, text and review. The blind maker received the brief, transcription and a frozen skill. It worked offline. This is a case-specific script with guards for a changed result, scale or set of pairs. For a different experiment, adapt the illustration and the analysis to its own design.

Uses [pypubfigs](https://doi.org/10.1128/MRA.00871-21) `contrast_three` and `theme_simple` with [Matplotlib](https://doi.org/10.1109/MCSE.2007.55). The first build used Python 3.12.9, Matplotlib 3.11.2, NumPy 2.5.5, pypubfigs 1.2.0, Seaborn 0.13.2 and Pillow 13.0.0. Verify fonts again if the SVG is opened on a different machine.
