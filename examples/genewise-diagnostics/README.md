# Example: genewise-diagnostics

**Prompt:** `/genewise-diagnostics profile the genes in input/alignments using the trees in input/gene_trees`

**Input:** 20 simulated protein alignments ([`input/alignments/`](input/alignments)), their IQ-TREE gene trees with 1,000 ultrafast bootstraps ([`input/gene_trees/`](input/gene_trees)), and the species tree ([`input/species_tree.tre`](input/species_tree.tre)). Gene length and evolutionary rate vary across genes, and two problems were planted so the expected answer is known.

- **gene07:** one terminal branch (Species_C) was simulated with a length of 2.5 substitutions per site, far longer than any other branch.
- **gene13:** the gene evolves 12 times faster than the species tree, so it is saturated.

**Command run by the skill:**

```bash
python scripts/genewise_diagnostics.py -a input/alignments -t input/gene_trees \
    -s input/species_tree.tre -o output
```

## Figure

![Gene-wise diagnostics figure](output/genewise_diagnostics.png)

**A.** The distribution of each metric across genes, with flagged outliers in red. Small data sets like this one also label the most extreme genes.
**B.** Spearman correlations among the metrics. Evolutionary rate, DVMC, and saturation are nearly redundant here (|ρ| ≥ 0.95).
**C.** Genes ranked by how many metrics flag them. The dashed line marks three metrics.

Vector version: [`output/genewise_diagnostics.pdf`](output/genewise_diagnostics.pdf)

## Result

The skill found both planted problems and nothing else that was severe.

| Gene | Flagged by | Cause |
|---|---|---|
| gene07 | treeness, DVMC, LB score SD, mean bipartition support (4) | Long branch to Species_C. It is also listed in [`spurious_sequences.tsv`](output/spurious_sequences.tsv) as 23.9 times the median branch length. |
| gene13 | DVMC, evolutionary rate, mean pairwise identity (3) | Saturation from the 12-fold rate |
| gene02, gene12, gene14, gene17 | one metric each | Ordinary variation; worth a look but not removal |

From [`summary.txt`](output/summary.txt):

```text
PhyKIT version: 2.9.3
Genes analyzed: 20
Genes flagged as outliers in >=1 metric: 6
Genes flagged in >=3 metrics: 2
Putatively spurious sequences: 1 in 1 genes
Commands that failed: 0 (see errors.txt)
Subsets written: 10 (top 50% per metric)
Metrics omitted from figure (no variation): normalized_rf
```

Every gene tree matched the species tree (nRF = 0), so that metric was left out of the figure.

## Files

| File | Contents |
|---|---|
| [`genewise_metrics.tsv`](output/genewise_metrics.tsv) | One row per gene and one column per metric |
| [`flagged_genes.tsv`](output/flagged_genes.tsv) | Each outlier with its metric, value, fence, and reason |
| [`spurious_sequences.tsv`](output/spurious_sequences.tsv) | Putatively spurious sequences |
| [`subsets/`](output/subsets) | Top 50% of genes for each metric, for sensitivity analyses |
| [`methods_draft.txt`](output/methods_draft.txt) | Methods paragraph with citations |
| [`citations.txt`](output/citations.txt), [`references.bib`](output/references.bib) | Every reference for the metrics that were computed |
