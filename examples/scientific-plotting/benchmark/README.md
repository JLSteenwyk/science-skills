# Can the skill handle an unfamiliar figure?

[**Start with the maize study**](botany/). Follow a measured leaf tip to one of 15 pairs in four pots. The same observations answer two different questions when the unit receiving equal weight changes.

| Case | What could go wrong? | Inspect the first submission | Try the revised code |
|---|---|---|---|
| [Acoustics](challenge1/request.md) | Treat technical sweeps as independent units, or confuse a mean with an interval | [PDF](first-pass/acoustic/attenuation.pdf) · [47 contrasts and exclusions](first-pass/acoustic/housings.csv) | [Near-zero label](solutions/attenuation.pdf) · [Source](solutions/acoustic.py) |
| [Thermal pulse](challenge2/request.md) | Map a probe to the wrong depth, ignore clock offsets or draw through gaps | [PDF](first-pass/thermal/figure.pdf) · [Peaks](first-pass/thermal/peaks.csv) | [Source](solutions/thermal.py) |
| [Shoreline classification](challenge3/request.md) | Accept the [deliberately erroneous input figure](challenge3/draft.pdf), divide by the wrong total, or drop abstentions | [Audit](first-pass/shore/audit.md) · [Corrected matrix](first-pass/shore/matrix.pdf) | [Source](solutions/shore.py) |
| [Historical maize](botany/brief/request.md) | Lose the pot identifier, reverse a contrast, or draw unmeasured anatomical detail as if observed | [PDF](botany/proof/figure.pdf) · [Editable source](botany/proof/figure.svg) | [Source](botany/figure.py) · [Reader comparison](botany/#compare-the-first-reading) |

The first three cases are synthetic. The last uses historical observations, an original schematic and a separate key. Each maker received a fresh workspace, a frozen skill, one request, its raw inputs, local dependencies and fonts. The makers had no answer key, reference figure or feedback. The intentionally flawed draft in the third brief is part of its input. These examples now serve as public regression tests. Another blind evaluation needs new, unseen material.

## What happened on the first attempt?

A separate AI evaluator wrote the three synthetic briefs and the [scoring rubric](author/), then graded the first submissions. It knew the answers during review. All three scored **99/100** by that rubric. No scores were revised after repairs. See the [score breakdown](first-pass/scores.json) and [changed-input diagnostics](first-pass/supplemental.json). Each submission passed the prewritten threshold of 85 with no critical error. This is a small technical exercise with no human reader study, physical printing, peer review or comparison against unaided performance. It cannot estimate a success rate or predict journal acceptance.

- **Acoustics.** The verifier recovered 47 marks and six means and intervals. The mean reached 3 dB at 1, 2 and 4 kHz. Only the 1 and 2 kHz pointwise intervals lay entirely above 3 dB. One mark at 125 Hz was just 0.061 mm from zero. It lost a print-usability point. The revised figure labels the value without moving the mark.
- **Thermal pulse.** The verifier checked the depth scale, the 180 s exposure, all 274 readings, eight disconnected line segments and three peaks. The caption and accessible text stayed fixed when two series were exchanged. One reproducibility point was deducted. The revised text derives both trends from the observations and handles tied or nonmonotone results.
- **Shoreline.** The corrected 4 × 5 matrix retains 27 abstentions among 491 eligible test points. Sand and gravel reach 80% recall. The original accessible text still named those classes when the input labels changed, costing one reproducibility point. Both text files now use the current row counts.
- **Maize.** The biological case was prepared separately after the skill was frozen. Its author reviewed the first submission against the [five prespecified dimensions](botany/answers/criteria.md). Integrity, interpretation, illustration, screen design and fixed-input reproduction were verified in the recorded setting. All 15 composite keys, 30 observations, 15 differences, four pot means and both drawn heights agreed. The [placement versions](botany/placement/) add a smaller type profile and a measurement-only alternative. This case received no numerical score.

In the original environment, 13 generated files from the first three runs and six from the botanical run reproduced byte for byte. These counts cover the promised script outputs, including previews and numerical tables. They exclude separately written answers. The archived files preserve the submitted figures and tables. The public code includes fixes, path changes and formatting for reuse. Rebuilding the revised scripts is a different test. Expect small differences across fonts and backend versions.

## Check the evidence yourself

Start with Python 3.12 or newer and the [renderer dependencies](../../../scientific-plotting/requirements.txt). Run the commands from this directory without Python optimization. Use a fresh output destination.

```sh
python author/seal.py
python author/read_outputs.py
python botany/answers/check.py botany/proof/differences.csv
python botany/verify.py botany/brief/maize.csv botany/proof
python solutions/acoustic.py --out rebuilt/acoustic
python solutions/thermal.py --out rebuilt/thermal
python solutions/shore.py --out rebuilt/shore
python author/read_outputs.py rebuilt
python solutions/test_revisions.py
```

`author/read_outputs.py` reads the actual exported vector coordinates, labels and selected preview pixels. It is specific to these layouts. It does not import the plotting code. Read its numerical tolerances in context. An exploratory test of sub-millisecond agreement of marker centers flagged a 0.00119 s deviation on the thermal page. This corresponds to 0.00012 mm on paper. All marker times round to the original seconds. The script also checks the plotted line vertices and physical distances. Review the proof visually in color and gray.

For a different solution, use the [output checker and review instructions](author/). Do not apply geometry assumptions from the reference layout to a new design. The changed-input tests operate on copies and exercise changed class names, none or all qualifying, an exact cutoff, reversed series, ties and shuffled rows.

## Provenance

The frozen `scientific-plotting` Git tree was `f01d546e6b6f56ef45bd3a0652e84dd0da06f4e5`. The SHA-256 of [the three-case manifest](author/challenges.sha256) is `74509370d9bf91953d5e9fd9c3d30af4ed5eec6cdbc4b075e65a0f7187585d36`. It covers the briefs and input bytes only. The original manifest does not authenticate the private key, rubric or submissions. The [separate botanical manifest](botany/sealed.sha256) covers its brief, transcription, independent calculation and criteria. Its SHA-256 is `a658a6e0019e24f315f74e450b020dcf573eebea6ce2581e4fdc8eb520e33975`.

The [synthetic fixture generator](author/build_fixture.py) and [independent calculations](author/derive.py) are separate. Use `derive.py` in a scratch copy because it writes the reference tables. The original draft in case 3 is intentionally incorrect and should always travel with its brief. The figures and cases were created and reviewed with AI assistance. They use [pypubfigs](https://doi.org/10.1128/MRA.00871-21) and [Matplotlib](https://doi.org/10.1109/MCSE.2007.55). For a study, confirm source permissions, scientific interpretation and artwork policy separately. See [independent evaluation](../../../scientific-plotting/references/independent-evaluation.md).
