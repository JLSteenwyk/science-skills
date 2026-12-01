# Example data: 50 genes simulated under the multispecies coalescent

This is the shared input for the [`concatenation-phylogeny`](../concatenation-phylogeny/), [`coalescent-species-tree`](../coalescent-species-tree/), and [`tree-comparison`](../tree-comparison/) examples. [`make_examples.sh`](../make_examples.sh) regenerates it with fixed seeds.

- **True species tree** ([`true_species_tree.tre`](true_species_tree.tre)). It has 12 taxa in three groups, Species_A–D, Species_E–H, and Species_I–L. Three internal branches are short in coalescent units (generations divided by the effective population size), so incomplete lineage sorting makes many gene trees disagree there.

  | Branch | Length (coalescent units) |
  |---|---|
  | Species_I + Species_J | 0.10 |
  | Species_A–D | 0.15 |
  | Species_E–H | 0.45 |

  All other internal branches are 0.7 coalescent units or longer.
- **Gene genealogies.** 50 genealogies were simulated under the multispecies coalescent, one lineage per species. They were scaled to substitutions per site with a per-gene rate and lognormal per-branch rate variation.
- **Alignments** ([`alignments/`](alignments)). Protein sequences of 150–350 residues were simulated along each genealogy with AliSim (LG+G4), 12,500 sites in total.
- **Gene trees** ([`gene_trees/`](gene_trees)). They were inferred with IQ-TREE (LG+G4, 1,000 ultrafast bootstraps), as `single-gene-phylogeny` would produce them.

The true species tree is known, so each method's answer can be checked.
