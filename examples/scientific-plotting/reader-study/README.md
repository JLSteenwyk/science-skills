# Does the drawing help readers find the measurement?

> /scientific-plotting Show how two observers measured the same ten fish. Make it possible to find a disagreement and a missing reading. Test whether a drawing clarifies the endpoints without changing the data.

These [simulated measurements](simulated.csv) are a teaching example. Compare the [illustrated proof](illustrated.pdf) with the [text-only explanation](text.pdf). Both have an identical definition, the same 178 × 82 mm page, caption and data panels. Only the measurement panel changes. Its open space in the text version preserves the scale of the experiment. The drawing depicts no particular fish or species.

![A schematic measures from the snout tip to the tail fork. Seven of nine paired differences are positive. F04 is negative, F06 is tied and F08 has no second reading.](illustrated.png)

[Editable drawing and data](illustrated.svg) · [Shared caption](illustrated.caption.txt) · [Illustrated alt text](illustrated.alt.txt) · [Text version alt text](text.alt.txt) · [Neutral prompts](questions.txt)

## Prepare a reading

Run from the repository root with Python ≥3.12, Matplotlib, pypubfigs, NumPy and PyMuPDF ≥1.25.3. Choose a new directory for the private outputs.

```bash
study=examples/scientific-plotting/reader-study
bash "$study/render.sh" /path/to/new-directory
python "$study/test_review.py"
```

[render.sh](render.sh) builds both versions from [plot.py](plot.py) and the [fish drawing](fish.py). It checks the artwork and text, then prepares two standalone reader sheets. The files run locally. Keep `readers/key.txt` and the answers below separate from `readers/A.html` and `readers/B.html`.

Use [the reading procedure](../../../scientific-plotting/references/proof-review.md#does-the-drawing-help). Decide ahead of time which error matters. Here a reader could measure to the longest tail tip, miss a tie or count an unmatched observation. Give each unfamiliar reader just one version. Compare the endpoints they name, the comparison they recover and the exceptions they can trace before and after the caption. Record each cue they found confusing. A reader who correctly identifies the limits of the data has answered a scientific question.

This exercise supplies a test design and materials. No human comprehension advantage has been established.

## Answer key for the author

| Reading task | What the evidence supports |
|---|---|
| Find the endpoints | Snout tip to the notch between the tail lobes, in millimeters. The outer tail tips extend beyond that point. |
| Trace an observation | Each row is one fish. Observer 1 is an open circle and observer 2 a triangle. F05 runs from 140 to 145 mm, a difference of +5 mm. |
| Count the pairs | Ten fish, 19 measured lengths and nine complete pairs. F08 has one 125 mm reading and no paired difference. |
| Read the result | Observer 2 minus observer 1 is positive for seven of nine pairs. The median paired difference is +2 mm. |
| Find exceptions | F04 goes from 128 to 126 mm. Both F06 readings are 119 mm. The small offset at F03 separates symbols while preserving 134 and 135 mm. |
| Limit the conclusion | Neither observer supplies a reference standard. These readings establish neither accuracy nor a biological change. |

## Check the graphics independently

[evidence.py](evidence.py) reads the CSV and printed tick positions without importing the plotter. It verifies that the two data panels are identical at 300 ppi, then writes a source-derived JSON key for [preflight.py](../../../scientific-plotting/scripts/preflight.py). The key tests visible color at expected marks, absent marks, signed labels, denominators, exceptions and selected wording. Adapt the key and its tolerances for new evidence. Correct colors alone cannot verify the shape or meaning of a mark.

[test_review.py](test_review.py) covers a concealed pair, changed typography and geometry, missing or altered companion files, metadata-only revisions and reader sheet generation. The deliberately altered copies live in temporary storage.

The figure uses [Matplotlib](https://doi.org/10.1109/MCSE.2007.55) and the `contrast_three` palette and theme from pypubfigs, [Steenwyk and Rokas (2021)](https://doi.org/10.1128/MRA.00871-21). OpenAI Codex (GPT-6) assisted with the simulated records, drawing, analysis, code and pilot readings. Confirm artwork eligibility and disclosures before adapting a figure for submission.
