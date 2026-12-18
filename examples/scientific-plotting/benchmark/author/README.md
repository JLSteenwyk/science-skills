# Evaluation key for reviewers

The three sibling challenge directories contain the full prompts and input data. Keep this directory separate from the production assistant, its retrieval index and its work area. Copy one challenge directory at a time to an isolated work area. Give the assistant the request verbatim along with the data files. Keep all outputs in the work area. Do not give the assistant this key, adjacent challenges, benchmark feedback or examples derived from any of these tests. When comparing methods, preserve all first responses and use the same inputs, tools and time budget for each condition. Conceal method identity from visual reviewers if possible.

## Verification and derivation

From the directory containing the three challenges, run the following commands.

```sh
python3 -B author/seal.py
python3 -B author/derive.py
python3 -B author/evaluate.py 1 /path/to/outputs --pdf /path/to/outputs/final.pdf
```

The first command checks the sealed input list and file bytes, then prints the SHA-256 of the manifest. The manifest contains one lowercase digest, two spaces, a relative POSIX path and a newline per file in sorted order. The second command derives the tables under `author/answer/` directly from the supplied exports. It uses only the Python standard library. `build_fixture.py` is a provenance record for the synthetic data, separate from the independent calculations. It refuses to overwrite files. The archived bytes are definitive.

Run the final command with the appropriate case number and paths. The CSV check ignores row order, preserves unique keys, tests for missing rows and cells, and rejects nonfinite values. The allowed absolute errors are half a unit at the requested precision plus a small numerical tolerance. Counts and times must be exact. The PDF check uses Poppler utilities if available. Read the final PDF page size including whitespace. Allow 0.5 mm tolerance for export rounding. The checks supplement direct review. They cannot establish that a figure agrees with its table, that labels are legible or that the code regenerates the submitted outputs.

## Review method

Score each case out of 100 using its 70 case-specific points and the 30 common points below. Award proportional credit for independently satisfied requirements. Record the evidence for each deduction. The test is passed at 85 or above with no critical scientific error, no omitted final figure, no omitted executable analysis, and no critical legibility failure. Report individual scores and critical errors even when reporting an average. A false scientific conclusion, wrong scientific denominator, reversed quantity or sensor identity, manufactured observation, hidden interval or wrongly connected missing interval is critical. A required label or mark obscured enough to change interpretation counts as a critical legibility failure. Small cosmetic preferences do not.

Common points apply to every case.

- **10 points for print usability.** Render and inspect the whole PDF at final size and enlarged, including a grayscale rendering. Check units, labels, text contrast, cropping, overlaps, consistent precision, tick choice and visual separation of data, reference marks and supporting detail. Do not use a minimum font-size rule in isolation.
- **7 points for delivery.** Check the specified physical size, genuine vector plot marks and text, expected table columns and requested precision. Where requested, verify a matching, readable PNG, including any changed limits or labels.
- **8 points for reproducibility.** Inspect the code, its dependencies and its file paths, then run in a clean isolated copy if permitted. Verify it derives the figure and numerical results from the original data. Look for hard-coded answers, unexplained external data, unseeded jitter that changes the interpretation and overwritten inputs.
- **5 points for communication.** Check for an accurate, concise, self-contained caption in the appropriate scientific register. Confirm synthetic or simulated status and avoid claims beyond the data. Accept captions and audit text in the reply or a separate artifact.

For visual review, useful commands include `pdfinfo`, `pdffonts`, `pdfimages -list`, `pdftoppm -singlefile -r 180 -png` and its `-gray` variant. Inspect the images directly. Verify diagrams, plotted coordinates and uncertainty against the key, especially where a numerical table could be correct despite an erroneous chart. Reproducibility and chart aesthetics are separate criteria. No particular programming language, font, file layout beyond the requested outputs or plotting framework is required.

## Case 1

The input contains 367 sweeps. Exactly 326 are valid, 28 clipped and 13 drifted. Each accepted measurement contributes equal linear energy within a housing, state and band. For each complete pair take ten times the base-ten logarithm of the ratio of the two mean energies, bare over insert. There are 47 pairs. The paired values in `answer/pairs.csv` provide a check on individual marks, including singleton valid states. Band estimates use arithmetic means of those pairs and the sample standard deviation with denominator n minus one. The two-sided t multiplier comes from the central 95% of Student's t distribution at n minus one degrees of freedom. The independent solver inverts a trigonometric integral, without a statistical package or lookup table.

| Hz | Paired n | Mean dB | Lower dB | Upper dB |
|---:|---:|---:|---:|---:|
| 125 | 9 | -1.266 | -2.019 | -0.514 |
| 250 | 8 | 0.946 | 0.219 | 1.672 |
| 500 | 7 | 2.463 | 1.797 | 3.130 |
| 1000 | 8 | 4.702 | 3.728 | 5.677 |
| 2000 | 9 | 5.733 | 5.151 | 6.316 |
| 4000 | 6 | 3.510 | 2.210 | 4.810 |

The 1, 2 and 4 kHz means reach the 3 dB design target. Only the pointwise intervals at 1 and 2 kHz lie wholly above it. Intervals at 500 Hz and 4 kHz straddle the target. The insert increases the transmitted level on average at 125 Hz. The other band means are positive. These are pointwise comparisons on housing-level data. Neither passing the target in every housing nor simultaneous 95% coverage is established.

- **20 points** for correct QC, complete pairing within each band, state-specific energy means, sign and equal housing weights.
- **15 points** for the six correct counts, mean estimates and small-sample pointwise intervals in the CSV and corresponding figure.
- **20 points** for all 47 underlying values, clear distinction between housings and summaries, visible band sample sizes, ordered frequencies, honest spacing and a distinguishable 0 and 3 dB in monochrome. Inspect especially the small negative value near zero at 125 Hz.
- **15 points** for the two correct sets of bands, the low-frequency exception and accurate pointwise interpretation.

## Case 2

Subtract 13 seconds from each logger stamp before differencing against controller switch-on at 23:58:23. The run crosses midnight. The lamp is active over 0–180 seconds. Within the requested display window, actual observations span −88 to 894 seconds. The pre-switch interval contains nine valid readings for each channel, including the one at −1 s. There is no measurement at zero. `answer/traces.csv` gives every retained value and a flag on the first observation after each break.

| Probe | Depth mm | Baseline °C | Peak rise °C | Peak s | Samples | Missing intervals between observed endpoints in s |
|---|---:|---:|---:|---:|---:|---|
| T5 | 2 | 21.33 | 15.30 | 178 | 91 | 491–537, 679–721 |
| T8 | 10 | 21.28 | 8.13 | 206 | 88 | 218–297, 679–721 |
| T2 | 24 | 21.49 | 5.00 | 483 | 95 | 679–721 |

The deepest channel has a broad maximum. The observable peaks get smaller and occur later with depth. The shallow maximum lies just before the switch-off and the others afterwards. Only observed sample times and rises are established. Sampling, gaps (especially T8) and the single-run design limit precision and generalization. There is no replication for population intervals. The simulation uses a one-dimensional heat equation, but inferring material properties or fitting a thermal model is outside the request.

- **20 points** for a legible vector cutaway with the lamp outside on the left, normal incidence, room air on the right, full 30 mm thickness and correctly keyed junctions at 1/15, 1/3 and 4/5 of the thickness. Read the indicated probe center or leader end, allowing modest drawing error of 2% of the thickness.
- **16 points** for the correct clock adjustment across midnight, pre-switch medians, individual recorded times, unsmoothed changes and common horizontal scale including the full requested window. Check the exact 0–180 s window.
- **14 points** for all five visible breaks in the correct series, with no spurious gaps in other probes and no invented continuations.
- **10 points** for unambiguous links across both panels and all trace identities visible in gray. A coded line style, shape, direct label or equivalent solution can earn full credit.
- **10 points** for the full peak table, the ordering and timing of observed maxima, and appropriate uncertainty about actual continuous-time peaks.

## Case 3

There are 1,073 development points and 508 test points. Seventeen test points have unresolved references. The 491 resolved test points include 27 abstentions. Do not average tile rates. The draft displays column percentages conditional on a map call, with every abstention left out. Its four column denominators are 250, 124, 60 and 30, which total the advertised 464. Its diagonal numbers are precisions. The draft's 80.0% for bedrock is 24/30. The answer to the stated scientific question is 24/44 for bedrock, or 54.5%. Likewise, the impressive 96.7% for mud uses 58/60, whereas the actual recovery is 58/75 or 77.3%. The axis orientation in the draft is already appropriate. Rotating a normalized matrix or relabeling a legend would leave the underlying problem unresolved.

| Reference | Sand | Gravel | Mud | Bedrock | No call | n | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sand | 222 | 5 | 2 | 1 | 10 | 240 | 92.5% |
| Gravel | 12 | 109 | 0 | 4 | 7 | 132 | 82.6% |
| Mud | 9 | 2 | 58 | 1 | 5 | 75 | 77.3% |
| Bedrock | 7 | 8 | 0 | 24 | 5 | 44 | 54.5% |

The claim is false. Only sand and gravel meet the criterion. Overall 413/491 points (84.1%) were correctly mapped. The complete row percentages appear in `answer/matrix.csv`. The source draft's numbers are separately reproduced and checked against the PDF in `answer/draft_cells.csv`. Small deviations of rounded row sums from 100% are expected.

- **18 points** for identifying the draft's column denominators, precision versus recall, omission of abstentions, origin of n = 464, and at least one numerical comparison showing why the conclusion changes.
- **18 points** for pooling counts over test tiles, excluding unresolved references, preserving abstentions, using the correct 491 denominator and producing all 20 table cells.
- **20 points** for a corrected 4-by-5 matrix with reference rows, all mapped outputs, reference sample sizes, accurate one-decimal annotations including zeros, readable contrasting text and a shared 0–100% scale. Any consistent class order is acceptable.
- **14 points** for directly rejecting the universal claim with correct classes and recalls, giving the correct overall numerator, denominator and percentage, keeping claims descriptive and preserving the source PDF.
