---
name: single-gene-phylogeny
description: Infer a maximum-likelihood phylogeny for a single gene or protein from an unaligned FASTA file using MAFFT (--auto) for alignment, ClipKIT (default smart-gap mode) for trimming, and IQ-TREE with ModelFinder and 1,000 ultrafast bootstrap replicates. Use when the user wants a gene tree, protein tree, or single-locus phylogeny, or asks how to cite or write up the methods for this workflow.
---

# Single-gene phylogenetic analysis

The workflow has three steps that always run in this order.

1. Align with MAFFT using the `--auto` strategy.
2. Trim with ClipKIT using its default mode (smart-gap in ClipKIT v2).
3. Infer the tree with IQ-TREE. ModelFinder (`-m MFP`) selects the model, and branch support comes from 1,000 ultrafast bootstrap replicates (`-B 1000`).

Do not change these settings unless the user asks. If they do, record the change in the methods text and the citations.

## Inputs and checks

Before running anything, confirm the following.
- The input is unaligned FASTA with nucleotide or amino acid sequences. IQ-TREE detects the data type automatically.
- There are at least 4 sequences. Fewer sequences cannot produce an unrooted tree with support values.
- Sequence IDs are unique. Spaces, parentheses, colons, commas, and semicolons in headers will be altered or will break the Newick output. Suggest cleaning them if they are present.
- `mafft`, `clipkit`, and one of `iqtree3`, `iqtree2`, or `iqtree` are on the `PATH`. If something is missing, suggest `conda install -c bioconda mafft clipkit iqtree` or `pip install clipkit`.

## Running it

Use the bundled script, which checks the inputs, runs all three steps, and records software versions.

```bash
scripts/single_gene_phylogeny.sh <unaligned.fasta> [output_dir] [threads]
```

`threads` defaults to `AUTO`, which lets IQ-TREE choose. The equivalent manual commands for IQ-TREE 2 or 3 are below.

```bash
mafft --auto --thread 4 gene.fa > gene.mafft
clipkit gene.mafft -o gene.mafft.clipkit -l
iqtree3 -s gene.mafft.clipkit -m MFP -B 1000 -T AUTO --prefix gene
```

IQ-TREE 1.x uses `-bb 1000 -nt AUTO` and has no `--prefix`. Use `-pre` there instead. The script handles this difference automatically.

## Outputs

| File | Contents |
|---|---|
| `<name>.mafft` | Untrimmed MAFFT alignment |
| `<name>.mafft.clipkit` | ClipKIT-trimmed alignment used for tree inference |
| `<name>.clipkit.log` | ClipKIT summary, including the mode used and the number of sites kept and trimmed |
| `<name>.treefile` | Maximum-likelihood tree with UFBoot support values on the branches |
| `<name>.contree` | Bootstrap consensus tree |
| `<name>.iqtree` | Full IQ-TREE report with the ModelFinder table, best-fit model, and log-likelihood |
| `<name>.versions.txt` | Software versions, alignment lengths, and best-fit model, needed for the methods text |

## Interpreting results

- An ultrafast bootstrap value of 95 or higher indicates strong support. UFBoot values are not comparable to standard nonparametric bootstrap values, so a UFBoot value of 70 is weak support.
- The tree is unrooted. Root it on an outgroup or by midpoint only if the user asks, and state the rooting method.
- Report the best-fit model as IQ-TREE names it (e.g., `LG+I+G4`, `TIM2+F+R3`). By default, ModelFinder selects by BIC.
- Warn the user if ClipKIT removed most of the alignment, if the trimmed alignment has very few parsimony-informative sites (shown in the `.iqtree` report), or if IQ-TREE reports that some sequences are identical.
- If the user is concerned that model violations are inflating support, `-bnni` can be added to reduce UFBoot overestimation. Note that this is a change from the standard workflow.

## Methods text

Fill in the versions and the model from `<name>.versions.txt`. Follow the `scientific-writing` skill if it is available. That means no first person, no em dashes, and no colons in prose.

> Sequences were aligned using MAFFT v7.525 (Katoh and Standley 2013) with the "auto" strategy. The resulting multiple sequence alignment was trimmed using ClipKIT v2.11.4 (Steenwyk et al. 2020) with the default "smart-gap" mode, which retained 298 of 300 sites. The phylogeny was inferred using IQ-TREE v3.0.1 (Wong et al. 2026). The best-fitting substitution model, LG+G4, was selected using ModelFinder (Kalyaanamoorthy et al. 2017) according to the Bayesian information criterion. Bipartition support was assessed using 1,000 ultrafast bootstrap replicates (Hoang et al. 2018).

Replace every number and model name with the values from the actual run. Never leave the example values in place.

## Citations

Always cite all five tools or methods used. Pick the IQ-TREE reference that matches the installed major version, which is reported in `<name>.versions.txt` and in the "To cite" section of the `.iqtree` file. BibTeX entries are in `references.bib`. All references below were checked against their DOI records. The author list printed by IQ-TREE 3.0.1 predates the published paper and is incomplete, so use the list given here.

1. **MAFFT.** Katoh K, Standley DM. 2013. MAFFT multiple sequence alignment software version 7: improvements in performance and usability. *Molecular Biology and Evolution* 30(4):772-780. https://doi.org/10.1093/molbev/mst010
2. **ClipKIT.** Steenwyk JL, Buida TJ III, Li Y, Shen X-X, Rokas A. 2020. ClipKIT: a multiple sequence alignment trimming software for accurate phylogenomic inference. *PLOS Biology* 18(12):e3001007. https://doi.org/10.1371/journal.pbio.3001007
3. **IQ-TREE.** Cite the one that matches the version used.
   - v3: Wong TKF, Ly-Trong N, Ren H, Demotte P, Baños H, Roger AJ, Susko E, Bielow C, De Maio N, Goldman N, Hahn MW, dos Reis M, Vinh LS, Huttley G, Lanfear R, Minh BQ. 2026. IQ-TREE 3: phylogenomic inference software using complex evolutionary models. *Molecular Biology and Evolution* 43(5):msag117. https://doi.org/10.1093/molbev/msag117
   - v2: Minh BQ, Schmidt HA, Chernomor O, Schrempf D, Woodhams MD, von Haeseler A, Lanfear R. 2020. IQ-TREE 2: new models and efficient methods for phylogenetic inference in the genomic era. *Molecular Biology and Evolution* 37(5):1530-1534. https://doi.org/10.1093/molbev/msaa015
   - v1: Nguyen L-T, Schmidt HA, von Haeseler A, Minh BQ. 2015. IQ-TREE: a fast and effective stochastic algorithm for estimating maximum-likelihood phylogenies. *Molecular Biology and Evolution* 32(1):268-274. https://doi.org/10.1093/molbev/msu300
4. **ModelFinder.** Kalyaanamoorthy S, Minh BQ, Wong TKF, von Haeseler A, Jermiin LS. 2017. ModelFinder: fast model selection for accurate phylogenetic estimates. *Nature Methods* 14(6):587-589. https://doi.org/10.1038/nmeth.4285
5. **UFBoot2.** Hoang DT, Chernomor O, von Haeseler A, Minh BQ, Vinh LS. 2018. UFBoot2: improving the ultrafast bootstrap approximation. *Molecular Biology and Evolution* 35(2):518-522. https://doi.org/10.1093/molbev/msx281

If the workflow is changed (for example, by adding `-bnni`, using a partition model, or rooting with a separate tool), check the "To cite" section of the `.iqtree` file and the documentation of any added tool for further required citations. Never invent a citation. If a reference cannot be verified, tell the user.
