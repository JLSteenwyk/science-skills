# Example: coalescent-species-tree

**Prompt:** `/coalescent-species-tree run wASTRAL on the gene trees in ../phylogenomic-data/gene_trees, rooted on Species_I-L`

**Input:** 50 IQ-TREE gene trees with UFBoot support, simulated under the multispecies coalescent with three short internal branches ([`../phylogenomic-data/`](../phylogenomic-data/)).

**Command run by the skill:**

```bash
python scripts/coalescent_species_tree.py -t ../phylogenomic-data/gene_trees -o output -p 4 \
    --outgroup Species_I,Species_J,Species_K,Species_L
```

## Figure

![Coalescent species tree figure](output/coalescent_species_tree.png)

**A.** The weighted ASTRAL species tree with local posterior probabilities. The two dashed orange branches could not be distinguished from polytomies.
**B.** Normalized Robinson-Foulds distances between each gene tree and the species tree. The median gene tree differs at 44% of its branches, which is typical when several branches are short.
**C.** Quartet support for each branch: the species-tree resolution (q1) and the two alternatives (q2, q3).

Vector version: [`output/coalescent_species_tree.pdf`](output/coalescent_species_tree.pdf)

## Result

The species tree ([`species_tree.tre`](output/species_tree.tre)) matches the true species tree. Its branch support is more cautious than the concatenation bootstrap for the same data ([`branch_support.tsv`](output/branch_support.tsv)).

| Branch | True length (CU) | Estimated length (CU) | localPP | q1 / q2 / q3 | Polytomy test |
|---|---|---|---|---|---|
| Species_A–D | 0.15 | 0.10 | 0.67 | 0.40 / 0.25 / 0.35 | not rejected (p = 0.39) |
| Species_I + Species_J | 0.10 | 0.16 | 0.83 | 0.42 / 0.28 / 0.30 | not rejected (p = 0.42) |
| Species_E–H | 0.45 | 0.46 | 1.00 | 0.54 / 0.18 / 0.28 | rejected |
| All other branches | 0.7 or more | 0.78–1.76 | 1.00 | q1 0.67–0.84 | rejected |

- **The two shortest branches** are correct but weakly supported: localPP is below 0.95, and with 50 genes the polytomy test cannot reject equal quartet frequencies. The right conclusion is that these data do not resolve them, not that the species tree has them wrong. Concatenation gave the Species_A–D clade UFBoot 100 ([`concatenation-phylogeny`](../concatenation-phylogeny/)).
- **The q2 and q3 tests are not significant** after correction, which fits incomplete lineage sorting.
- **The estimated coalescent-unit lengths** track the true ones for the short branches.

From [`summary.txt`](output/summary.txt):

```text
Weighted ASTRAL species tree from 50 gene trees (12 taxa); ASTER v1.25.3.8
Weighting: hybrid weighting, support on a 0-100 scale
Rooted on Species_I, Species_J, Species_K, Species_L
Internal branches: 9; localPP >= 0.95: 7; polytomy not rejected (p > 0.05): 2
Gene tree vs species tree normalized RF: median 0.44, range 0.11-0.89
```

The [`methods_draft.txt`](output/methods_draft.txt) paragraph and [`citations.txt`](output/citations.txt) were written by the script.
