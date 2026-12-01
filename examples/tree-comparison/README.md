# Example: tree-comparison

**Prompt:** `/tree-comparison which branches differ between the wASTRAL species tree and the gene tree of gene01? Root on Species_I-L`

**Input:** the species tree from the [`coalescent-species-tree`](../coalescent-species-tree/) example and one of its 50 gene trees, [`gene01`](../phylogenomic-data/gene_trees/gene01.treefile). In the simulation, the true genealogy of gene01 places Species_C next to the Species_E–H clade, an example of incomplete lineage sorting.

**Command run by the skill:**

```bash
python scripts/compare_trees.py ../coalescent-species-tree/output/species_tree.tre \
    ../phylogenomic-data/gene_trees/gene01.treefile \
    --names wASTRAL gene01 --outgroup Species_I,Species_J,Species_K,Species_L -o output
```

## Figure

![Tree comparison figure](output/tree_comparison.png)

The two trees face each other, and the lines join each taxon. Thick orange branches are conflicts that are well supported in both trees, and thick blue branches are conflicts with weak support in at least one tree. Species_C changes position, and the script names it as the one taxon whose removal makes the trees agree.

Vector version: [`output/tree_comparison.pdf`](output/tree_comparison.pdf)

## Result

The trees differ at 4 of 18 bipartitions (normalized RF 0.22). All four differences come from Species_C ([`differences.tsv`](output/differences.tsv)).

| Tree | Clade only in this tree | Support | Best-supported conflicting clade in the other tree |
|---|---|---|---|
| gene01 | Species_C + Species_E–H | 100 | Species_C + Species_D (1.0) |
| gene01 | Species_A, Species_B, Species_D | 100 | Species_C + Species_D (1.0) |
| wASTRAL | Species_C + Species_D | 1.0 | Species_C + Species_E–H (100) |
| wASTRAL | Species_A–D | 0.67 | Species_C + Species_E–H (100) |

Three conflicts are well supported in both trees. The fourth is weak because the species tree gives the Species_A–D clade only 0.67, the short branch flagged in the coalescent example. Removing Species_C makes the two topologies identical. The gene tree is not wrong: it correctly recovers a genealogy that differs from the species tree.

## Two more comparisons

The example also compares the two species trees and checks one against the truth.

- [`concatenation_vs_wastral/`](concatenation_vs_wastral/summary.txt). The trees differ at one branch (RF = 2). Concatenation joins Species_I with Species_K (UFBoot 51), and wASTRAL joins Species_I with Species_J (localPP 0.83). Neither is well supported, and removing any one of the three taxa makes the trees agree.

  ![Concatenation vs wASTRAL](concatenation_vs_wastral/tree_comparison.png)
- [`wastral_vs_true/`](wastral_vs_true/summary.txt). The wASTRAL tree matches the true species tree (RF = 0), so the concatenation tree is the one that is wrong here. It has no figure, because there are no differences.

From [`output/summary.txt`](output/summary.txt):

```text
Taxa: 12 in wASTRAL, 12 in gene01, 12 shared
Internal branches: 9 in wASTRAL, 9 in gene01 (a fully resolved tree has 9); 7 shared
Branches only in wASTRAL: 2 (2 conflicting, 0 unresolved in gene01)
Branches only in gene01: 2 (2 conflicting, 0 unresolved in wASTRAL)
Robinson-Foulds distance (PhyKIT): 4 (normalized 0.2222)
Support thresholds for a strong conflict: wASTRAL 0.95, gene01 95
Strongly supported conflicts: 3
Taxa whose removal makes the topologies agree: {Species_C}
```
