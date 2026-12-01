# Example: concatenation-phylogeny

**Prompt:** `/concatenation-phylogeny build a partitioned species tree from ../phylogenomic-data/alignments with concordance factors from the gene trees in ../phylogenomic-data/gene_trees; root on Species_I-L`

**Input:** 50 protein alignments and their gene trees, simulated under the multispecies coalescent with three short internal branches ([`../phylogenomic-data/`](../phylogenomic-data/)).

**Command run by the skill:**

```bash
python scripts/concatenation_phylogeny.py -a ../phylogenomic-data/alignments -t ../phylogenomic-data/gene_trees \
    -o output -p 4 --mset LG,WAG --outgroup Species_I,Species_J,Species_K,Species_L
```

`--mset LG,WAG` keeps the example fast (about 4 minutes on 4 threads). A real analysis would leave the full model set.

## Figure

![Concatenation phylogeny figure](output/concatenation_phylogeny.png)

**A.** The partitioned maximum-likelihood tree with UFBoot / gCF / sCF on each branch. Flagged branches are orange.
**B.** Gene against site concordance factors. Three branches sit far below the others.
**C.** For each branch, the share of gene trees that support it, support one of the two alternatives, or are paraphyletic.

Vector version: [`output/concatenation_phylogeny.pdf`](output/concatenation_phylogeny.pdf)

## Result

The concatenated tree ([`concat.treefile`](output/concat.treefile)) matches the true species tree. Its bootstrap support says little about which relationships are hard. UFBoot is 100 for eight of nine branches, yet the three short branches stand out in their concordance factors ([`branch_support.tsv`](output/branch_support.tsv)).

| Branch | True length (coalescent units) | UFBoot | gCF | sCF | Flag |
|---|---|---|---|---|---|
| Species_A–D (15) | 0.15 | 100 | 18 | 34 | UFBoot ≥ 95 but gCF < 33%; more sites support an alternative |
| Species_E–H (16) | 0.45 | 100 | 28 | 37 | UFBoot ≥ 95 but gCF < 33% |
| Species_I + Species_J (21) | 0.10 | 61 | 42 | 35 | More sites support an alternative |
| All other branches | 0.7 or more | 100 | 62–74 | 54–65 | None |

- **The Species_A–D clade** has UFBoot 100, but only 18% of gene trees contain it. Most of the other gene trees are paraphyletic for it (gDFP 64%). This is what incomplete lineage sorting on a short branch produces: the clade is real, but most genes do not record it.
- **The gene-tree discordance is symmetric.** None of the gDF1/gDF2 tests is significant, which fits incomplete lineage sorting rather than introgression. Only the site test for Species_I + Species_J is significant (q < 0.001); it is reported but not used for flags, because sites are not independent.
- **Species_I + Species_J**, the shortest branch, is also the only one without strong bootstrap support (UFBoot 61).

The partition scheme merged 50 genes into 43 partitions ([`concat.best_scheme.nex`](output/iqtree/concat.best_scheme.nex)). The [`methods_draft.txt`](output/methods_draft.txt) paragraph and [`citations.txt`](output/citations.txt) were written by the script.

From [`summary.txt`](output/summary.txt):

```text
Concatenation analysis of 50 protein alignments (12 taxa, 12,500 aligned sites)
PhyKIT v2.10.1; IQ-TREE v3.0.1
Model option: -m MFP+MERGE (rcluster 10%), -mset LG,WAG
Partitions after merging: 43 (from 50 genes)
Gene trees for gCF: 50 supplied gene trees
sCFL: 100 quartets per branch
Rooted on Species_I, Species_J, Species_K, Species_L

Internal branches: 9; UFBoot >= 95: 8; flagged: 3
```

The same data give the same topology with [`coalescent-species-tree`](../coalescent-species-tree/), and [`tree-comparison`](../tree-comparison/) confirms that both match the true tree.
