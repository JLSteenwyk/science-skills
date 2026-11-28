# Example: single-gene-phylogeny

**Prompt:** `/single-gene-phylogeny build a tree from input/example_gene.fa`

**Input:** [`input/example_gene.fa`](input/example_gene.fa) contains 12 unaligned protein sequences. They were simulated with IQ-TREE AliSim (LG+G4, with insertions and deletions) on a known tree of three four-taxon clades, so the correct answer is known.

**Command run by the skill:**

```bash
scripts/single_gene_phylogeny.sh input/example_gene.fa output
```

## Result

```text
MAFFT:   v7.525 (2024/Mar/13)
ClipKIT: clipkit 2.11.4
IQ-TREE: IQ-TREE version 3.0.1 for Linux x86 64-bit built May  5 2025
Input:   input/example_gene.fa (12 sequences)
ClipKIT mode: Trimming mode: smart-gap
Untrimmed alignment length: 509
Trimmed alignment length:   436
Best-fit model (BIC):       Q.PFAM+G4
```

Consensus tree with ultrafast bootstrap support ([`output/example_gene.contree`](output/example_gene.contree), drawn with `phykit print_tree`):

```text
  ___________ Species_A
 |
 |____________ Species_B
 |
 |                       ________________ Species_C
_|                  ____|
 |                 |    |___________ Species_D
 |                 |
 |                 |                           _________________ Species_E
 |                 |               ___________|
 |_________________|              |           |__________________ Species_F
                   |        ______|
                   |       |      |        _______________ Species_G
                   |       |      |_______|
                   |       |              |_____________ Species_H
                   |_______|
                           |                       ________________ Species_I
                           |         _____________|
                           |        |             |_________ Species_J
                           |________|
                                    |      _____________ Species_K
                                    |_____|
                                          |________________ Species_L
```

The unrooted tree recovers the simulated topology. All three clades (A–D, E–H, I–L) are present, and every internal branch has an ultrafast bootstrap value of 94 or higher.

## Methods text written by the skill

> Sequences were aligned using MAFFT v7.525 (Katoh and Standley 2013) with the "auto" strategy. The resulting multiple sequence alignment was trimmed using ClipKIT v2.11.4 (Steenwyk et al. 2020) with the default "smart-gap" mode, which retained 436 of 509 sites. The phylogeny was inferred using IQ-TREE v3.0.1 (Wong et al. 2026). The best-fitting substitution model, Q.PFAM+G4, was selected using ModelFinder (Kalyaanamoorthy et al. 2017) according to the Bayesian information criterion. Bipartition support was assessed using 1,000 ultrafast bootstrap replicates (Hoang et al. 2018).

The citations are listed in the skill's [`references.bib`](../../single-gene-phylogeny/references.bib).

## Files

| File | Contents |
|---|---|
| [`example_gene.mafft`](output/example_gene.mafft) | MAFFT alignment |
| [`example_gene.mafft.clipkit`](output/example_gene.mafft.clipkit) | Trimmed alignment |
| [`example_gene.treefile`](output/example_gene.treefile) | Maximum-likelihood tree with UFBoot support |
| [`example_gene.contree`](output/example_gene.contree) | Bootstrap consensus tree |
| [`example_gene.iqtree`](output/example_gene.iqtree) | Full IQ-TREE report, including the ModelFinder table |
| [`example_gene.versions.txt`](output/example_gene.versions.txt) | Versions and values used in the methods text |

IQ-TREE scratch files (checkpoints, logs, distance matrices) are not kept in this example.
