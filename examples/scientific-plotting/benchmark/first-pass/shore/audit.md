# Shoreline validation audit

**No. Only sand and gravel reached 80% recall.** Of the 491 held-out points with resolved references, the map classified 413 correctly (84.1%). The overall percentage weights each point equally, so large classes such as sand contribute more than small ones such as bedrock.

| Reference type | Draft diagonal, correct / mapped | Corrected recall, correct / reference | No calls in reference row | Reached 80%? |
|---|---:|---:|---:|:---:|
| Sand | 222/250 = 88.8% | 222/240 = 92.5% | 10 | Yes |
| Gravel | 109/124 = 87.9% | 109/132 = 82.6% | 7 | Yes |
| Mud | 58/60 = 96.7% | 58/75 = 77.3% | 5 | No |
| Bedrock | 24/30 = 80.0% | 24/44 = 54.5% | 5 | No |

## Why the draft appears to support the claim

All 16 percentages printed in the draft match division by the **mapped column** total to one decimal place. Its diagonal therefore measures precision, the share of points given a label that truly belong to that class. The question asks for recall, the share of each **reference row** that received the correct label.

For example, the map assigned 30 points to bedrock. Their reference labels were sand (1), gravel (4), mud (1) and bedrock (24). This gives the draft’s 24/30 = 80.0%. Following the bedrock reference row instead, 7 points were mapped as sand, 8 as gravel, 0 as mud and 24 as bedrock, with 5 no calls. Thus 24/(7 + 8 + 0 + 24 + 5) = 24/44 = 54.5%.

The draft’s 464 points equal the four mapped column totals, 250 + 124 + 60 + 30. The omitted 10 + 7 + 5 + 5 = 27 abstentions bring the denominator to 491. Each abstention remains in its reference row and contributes no correct classification. Removing abstentions alone would raise mud recall to 58/70 = 82.9%, changing its threshold result.

## Reconciliation

- The 137 unique nonempty tallies represent 1,581 synthetic points. Excluding 1,073 development points leaves 508 test points. Excluding the 17 test points with unresolved references leaves 491.
- We summed point counts across test tiles H11–H15 (37, 76, 95, 121 and 162 eligible points, respectively). Each cell is a count divided by the sum across all five outputs in that reference row, multiplied by 100. Both unobserved combinations, gravel or bedrock mapped as mud, count as zero.
- Overall correctness is (222 + 109 + 58 + 24)/(240 + 132 + 75 + 44) = 413/491 = 84.1%. The remaining 78 points comprise 51 incorrect class assignments and 27 abstentions.
- These are descriptive results for this synthetic test set. The source contains grouped counts, so point identities and independence cannot be checked. No inferential claims are made.

## Reproduction and review

See [the benchmark](../../README.md) for the revised code and independent checks. Inspect the original [matrix](matrix.pdf), [table](matrix.csv), [caption](matrix.caption.txt) and [accessible description](matrix.alt.txt). The first-pass files are correct for the fixed case. The original script hard-coded the names of the two passing classes in its accessible description. The revised code derives them from the eligible rows.

Python 3.12.9 with Matplotlib 3.11.2 ([Hunter, 2007](https://doi.org/10.1109/MCSE.2007.55)) and pypubfigs 1.2.0 ([Steenwyk and Rokas, 2021](https://doi.org/10.1128/MRA.00871-21)) generated the plot. The colors interpolate from a pale tint to the blue in `contrast_three`. PyMuPDF 2.3 read the PDFs for verification. OpenAI Codex assisted with the analysis, plotting code, caption and visual review. The figure contains only data graphics. Review covered the standalone 140 × 86 mm export in color and grayscale. Manuscript placement and author approval remain to be checked.
