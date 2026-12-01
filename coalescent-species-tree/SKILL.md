---
name: coalescent-species-tree
description: Infer a coalescent-based species tree from gene trees with ASTER (weighted ASTRAL with hybrid weighting by default, or ASTRAL-IV), report local posterior probabilities, quartet frequencies for every branch, the ASTRAL polytomy test, a test for unequal alternative resolutions, and per-gene discordance with the species tree. Writes the rooted species tree, a branch table, a colorblind-friendly figure with ggpubfigs palettes, a methods paragraph, and every citation. Use when the user wants an ASTRAL or wASTRAL tree, a summary or multispecies-coalescent species tree, a polytomy test, or asks how much gene trees disagree about a branch.
---

# Coalescent species tree

Use this skill to summarize gene trees into a species tree under the multispecies coalescent. It complements `concatenation-phylogeny`: the two approaches answer the same question with different assumptions, and branches where they disagree deserve attention (compare them with `tree-comparison`).

1. **Gene trees.** One tree per gene, with support values. IQ-TREE labels such as `SH-aLRT/UFBoot` are reduced to the last value.
2. **Species tree.** Weighted ASTRAL (`wastral`, hybrid mode) weights each gene-tree quartet by its branch support and length, so poorly supported gene-tree branches count less. No support threshold is needed. Branch support is the local posterior probability (localPP).
3. **Quartet frequencies.** The species tree is rescored with unweighted ASTRAL-IV. This gives, for every branch, the fraction of gene-tree quartets that support the species-tree resolution (q1) and each of the two alternatives (q2, q3).
4. **Tests.**
   - The polytomy test (Sayyari and Mirarab 2018) asks whether q1, q2, and q3 could be equal. If they could, the branch may be a hard polytomy (a rapid radiation) or the data may be too weak to resolve it.
   - A chi-square test asks whether q2 and q3 are equal, as expected under incomplete lineage sorting alone.
5. **Gene discordance.** Each gene tree is compared with the species tree (normalized Robinson-Foulds distance after pruning to shared taxa) to find unusually discordant genes.

## Inputs

- **Gene trees**, either a directory with one tree per file (e.g., `.treefile` from `single-gene-phylogeny`, or after `ortholog-screening`) or one file with one tree per line (e.g., `gene_trees.tre` from `concatenation-phylogeny`). Support values are strongly recommended. Without them, weighted ASTRAL falls back to length-only weighting.
- **An outgroup** (recommended) to root the tree. ASTRAL trees are unrooted.
- **A mapping file** (optional, `--mapping`) when gene trees hold several individuals or gene copies per species. Each line is `tip_name species_name`.

## Running it

```bash
conda install -c bioconda aster          # provides wastral and astral4
pip install pypubfigs matplotlib
python scripts/coalescent_species_tree.py \
    -t gene_trees/ --tree-suffix .treefile \
    --outgroup Species_X,Species_Y -o coalescent -p 8
```

Use `--method astral4` for unweighted ASTRAL-IV. With it, `--collapse 10` contracts gene-tree branches with support below 10 first, which is the usual practice for unweighted ASTRAL. `--more-rounds` searches more thoroughly for large data sets. ASTER is fast: 50 gene trees with 12 taxa take under a second, and thousands of genes with hundreds of taxa take minutes.

## Outputs

| File | Contents |
|---|---|
| `species_tree.tre` | Rooted species tree with localPP on branches and lengths in coalescent units |
| `species_tree.annotated.tre` | ASTER's full annotation for each branch (q1-q3, f1-f3, pp1-pp3, length) |
| `branch_support.tsv` | One row per branch: clade, localPP, length, weighted q1, unweighted q1-q3 and quartet counts (f1-f3), polytomy-test p-value, alternative-resolution test, and flags |
| `gene_discordance.tsv` | One row per gene: taxa, resolved branches, RF and normalized RF to the species tree, most discordant first |
| `gene_trees.tre` | The gene trees as analyzed (one support value per branch) |
| `aster/`, `commands.log`, `tool_output.log` | Raw ASTER outputs, exact commands, and raw tool output |
| `coalescent_species_tree.pdf/.png` | Figure (see below) |
| `summary.txt`, `skipped_gene_trees.tsv` | Run summary with every branch, and gene trees that could not be used |
| `citations.txt`, `references.bib`, `methods_draft.txt` | References and a methods paragraph with the versions and settings used |

## Figure

- **A.** The species tree as a cladogram, with localPP on each branch and a branch ID in blue. Branches where the polytomy test is not rejected are dashed and orange.
- **B.** The distribution of normalized RF distances between gene trees and the species tree. Genes in the far right tail are worth checking for paralogy or alignment errors (`ortholog-screening`).
- **C.** For each branch, the share of gene-tree quartets supporting the species-tree resolution (q1) and each alternative (q2, q3). The dashed line marks 1/3. An asterisk marks branches where q2 and q3 differ significantly.

The default palette is ggpubfigs `ito_seven`. Any ggpubfigs palette with at least four colors works (`--palette`).

## Interpreting results for the user

- **localPP is not a bootstrap.** It is the probability that the branch is correct given the quartet frequencies, assuming the gene trees are correct and evolve under the coalescent. Values of 0.95 or more are strong support. With many genes, localPP can be near 1 even when q1 is only slightly above 1/3, so always report q1 as well.
- **Polytomy not rejected.** Say that the data cannot distinguish the branch from a polytomy. Do not call it a resolved relationship. Adding genes, or longer genes with better-resolved trees, is the remedy.
- **q2 ≠ q3** suggests a process other than incomplete lineage sorting, such as introgression, or systematic gene-tree error. Report it as a lead to examine, not as evidence of hybridization.
- **Branch lengths** are in coalescent units (generations / effective population size). Short internal branches (below about 0.5) are expected to show high discordance. Terminal branch lengths are not estimated.
- **Compare with concatenation.** Where the coalescent and concatenated trees disagree, run `tree-comparison` and check gCF and q1 for the branches involved.

## Methods text

`methods_draft.txt` is written by the script with the real numbers. For example:

> A coalescent-based species tree was inferred from 50 gene trees using weighted ASTRAL (Zhang and Mirarab 2022) as implemented in ASTER v1.25.3.8 (Zhang et al. 2025), which weights gene-tree quartets by branch support and branch length (hybrid weighting). Branch support was assessed using local posterior probabilities (Sayyari and Mirarab 2016)...

Edit it to follow the `scientific-writing` skill if needed. Never leave example values in place.

## Citations

Every run writes `citations.txt` with the references for the analyses it performed, and copies `references.bib`. All entries were checked against their DOI records.

- ASTER (Zhang et al. 2025), plus weighted ASTRAL (Zhang and Mirarab 2022) for the default method, and ASTRAL-III (Zhang et al. 2018) when low-support branches are contracted.
- Local posterior probabilities (Sayyari and Mirarab 2016) and the polytomy test (Sayyari and Mirarab 2018).
- Robinson and Foulds (1981) for gene-tree discordance, and Benjamini and Hochberg (1995) for adjusted p-values.
- ggpubfigs (Steenwyk and Rokas 2021) and matplotlib (Hunter 2007) for the figure.

Also cite the software used to infer the gene trees (e.g., the `single-gene-phylogeny` citations). Never invent a citation.
