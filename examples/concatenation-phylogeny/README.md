# Example: concatenation-phylogeny

**Prompt:** `/concatenation-phylogeny build a concatenated species tree from ../phylogenomic-data/alignments with concordance factors from the gene trees in ../phylogenomic-data/gene_trees; root on Species_I-L`

**Input:** 50 protein alignments and their gene trees, simulated under the multispecies coalescent with three short internal branches ([`../phylogenomic-data/`](../phylogenomic-data/)).

**Command run by the skill:**

```bash
python scripts/concatenation_phylogeny.py -a ../phylogenomic-data/alignments -t ../phylogenomic-data/gene_trees \
    -o output -p 4 --outgroup Species_I,Species_J,Species_K,Species_L
```

ModelFinder tested every protein model on the whole supermatrix and chose LG+R4 by BIC. The run took about 15 minutes on 4 threads, most of it model selection.

## Figure

![Concatenation phylogeny figure](output/concatenation_phylogeny.png)

**A.** The maximum-likelihood tree with UFBoot / gCF / sCF on each branch. Flagged branches are orange.
**B.** Gene against site concordance factors. Three branches sit far below the others.
**C.** For each branch, the share of gene trees that support it, support one of the two alternatives, or are paraphyletic.

Vector version: [`output/concatenation_phylogeny.pdf`](output/concatenation_phylogeny.pdf)

## Result

The concatenated tree ([`concat.treefile`](output/concat.treefile)) matches the true species tree except at its shortest branch, where it joins Species_I with Species_K instead of Species_J. Its bootstrap support says little about which relationships are hard. UFBoot is 100 for eight of nine branches, yet the three short branches stand out in their concordance factors ([`branch_support.tsv`](output/branch_support.tsv)).

| Branch | True length (coalescent units) | UFBoot | gCF | sCF | Flag |
|---|---|---|---|---|---|
| Species_A–D (15) | 0.15 | 100 | 18 | 34 | UFBoot ≥ 95 but gCF < 33%; more sites support an alternative |
| Species_E–H (16) | 0.45 | 100 | 28 | 38 | UFBoot ≥ 95 but gCF < 33% |
| Species_I + Species_K (21) | Not in the true tree | 51 | 30 | 38 | More gene trees support an alternative |
| All other branches | 0.7 or more | 100 | 62–74 | 53–66 | None |

- **The Species_A–D clade** has UFBoot 100, but only 18% of gene trees contain it. Most of the other gene trees are paraphyletic for it (gDFP 64%). This is what incomplete lineage sorting on a short branch produces: the clade is real, but most genes do not record it.
- **Species_I + Species_K is wrong, and the diagnostics show it.** The true branch (Species_I + Species_J) is only 0.10 coalescent units long. More gene trees support Species_I + Species_J (42%) than the clade in the tree (30%), so the script flags it, and UFBoot is only 51. This resolution is a near-tie: a run restricted to LG and WAG (`--mset LG,WAG`) also chose LG+R4 but found Species_I + Species_J, with a log-likelihood only 1.3 units lower.
- **The gene-tree discordance is symmetric.** None of the gDF1/gDF2 tests is significant after correction, which fits incomplete lineage sorting rather than introgression.

The [`methods_draft.txt`](output/methods_draft.txt) paragraph and [`citations.txt`](output/citations.txt) were written by the script.

From [`summary.txt`](output/summary.txt):

```text
Concatenation analysis of 50 protein alignments (12 taxa, 12,500 aligned sites)
PhyKIT v2.10.1; IQ-TREE v3.0.1
Model option: -m MFP
Best-fit model (BIC): LG+R4
Log-likelihood: -188251.4845
Gene trees for gCF: 50 supplied gene trees
sCFL: 100 quartets per branch
Rooted on Species_I, Species_J, Species_K, Species_L

Internal branches: 9; UFBoot >= 95: 8; flagged: 3
```

[`coalescent-species-tree`](../coalescent-species-tree/) recovers the true tree from the same data, and [`tree-comparison`](../tree-comparison/) shows that the two species trees differ only at Species_I, Species_J, and Species_K.
