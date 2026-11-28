# Example: scientific-writing

**Prompt:** `/scientific-writing revise this introduction paragraph`

## Before

> In recent years, phylogenomics has emerged as a pivotal tool in the evolutionary biology landscape. Not only does it allow researchers to delve into the intricate relationships among species, but it also serves as a testament to the power of genome-scale data. However, it is important to note that some branches remain contentious — highlighting the need for robust, novel approaches. In this study, we leverage cutting-edge diagnostics to shed light on these challenges, underscoring the crucial role of gene-wise properties. Our findings pave the way for exciting future research.

## After

> Phylogenomic analyses of genome-scale data have resolved many branches of the tree of life, but some relationships remain contentious, with different data matrices strongly supporting conflicting topologies [refs]. Gene-wise properties such as compositional heterogeneity, saturation, and variation in evolutionary rate can bias phylogenetic inference, yet their contribution to specific conflicts is rarely quantified [refs]. To examine how these properties vary across a data matrix, 13 properties were calculated for each of 20 genes using PhyKIT [ref]. Two genes were flagged as outliers in three or more properties. One gene contained a single terminal branch more than 20 times longer than the median branch length, and the other had an evolutionary rate roughly 11 times the median of the remaining genes. Quantifying gene-wise properties before concatenation therefore identifies genes whose signal may be dominated by error rather than by shared evolutionary history.

## What changed and why

| Problem in the draft | Rule from the skill | Fix |
|---|---|---|
| "In recent years", "it is important to note that" | Remove throat-clearing and meta-commentary | Deleted; the paragraph opens with its subject |
| "pivotal", "landscape", "delve", "intricate", "testament", "crucial", "cutting-edge", "novel" | Avoid inflated and AI-typical vocabulary | Replaced with plain, specific claims |
| "Not only … but also …" | Avoid negative parallelisms | Rewritten as one direct sentence |
| "serves as" | Use "is/are/has" instead of copula substitutes | Removed |
| Em dash plus "-ing" tail ("— highlighting the need …") | No em dashes; no superficial "-ing" clauses | Split into a sentence with a concrete gap |
| "we leverage" | No first person | The study's analysis became the subject ("13 properties were calculated …") |
| "robust" as general praise | Use "robust" only in its technical sense | Removed |
| No numbers, no citations | Specifics over vague claims; cite claims | Gene counts, the number of flagged genes, the causes, and citation slots added |
| "pave the way for exciting future research" | No generic positive conclusions | Closes on what the result implies for analysis |

## Self-audit score

| Dimension | Before | After |
|---|:-:|:-:|
| Directness | 2 | 9 |
| Rhythm | 4 | 8 |
| Trust | 3 | 9 |
| Authenticity | 2 | 8 |
| Density | 2 | 9 |
| **Total (target ≥ 40)** | **13** | **43** |

The numbers in the revised paragraph describe the simulated [genewise-diagnostics example](../genewise-diagnostics/). Scores are the skill's own self-assessment.
