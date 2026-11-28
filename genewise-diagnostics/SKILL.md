---
name: genewise-diagnostics
description: Compute gene-wise diagnostics for a phylogenomic data matrix with PhyKIT (alignment length, parsimony-informative sites, RCV, treeness, treeness/RCV, saturation, DVMC, evolutionary rate, pairwise identity, bipartition support, long-branch scores, spurious sequences, and RF distance to the species tree), flag outlier genes, write top-fraction gene subsets for sensitivity analyses, and draw a colorblind-friendly summary figure with ggpubfigs palettes. Use when the user has many gene alignments and gene trees and wants to assess, filter, or subsample genes, or describe the properties of a phylogenomic data matrix.
---

# Gene-wise diagnostics for phylogenomic data matrices

Use this skill to characterize every gene in a phylogenomic data matrix, find genes with problems, and build gene subsets for checking whether a phylogenomic result holds up. All metrics come from PhyKIT, the figure uses ggpubfigs color palettes (through pypubfigs), and every run reports the citations it needs.

## Inputs

- **A directory of trimmed gene alignments**, one FASTA file per gene. This is typically the `.mafft.clipkit` output of the `single-gene-phylogeny` skill.
- **A directory of gene trees** with support values on the branches, one per gene. This is typically the IQ-TREE `.treefile`.
- **The species tree (optional).** It is used to compute the normalized Robinson-Foulds distance between each gene tree and the species tree.

Alignments and trees are matched by gene ID. The ID is the file name with known alignment or tree extensions removed from the end, so `OG0001.mafft.clipkit` and `OG0001.treefile` both become `OG0001`, and dots inside the name are kept (`OG0001.1.fa` becomes `OG0001.1`). When `--aln-suffix` or `--tree-suffix` is given, exactly that suffix is removed. If a directory holds several files per gene (an IQ-TREE output folder has both `.treefile` and `.contree`), select one with `--tree-suffix .treefile` or `--aln-suffix .clipkit`.

If the user has only unaligned genes, run the `single-gene-phylogeny` skill on each gene first.

## Running it

```bash
pip install -U "phykit>=2.9.3" pypubfigs pandas matplotlib
phykit --version        # confirm 2.9.3 or newer
python scripts/genewise_diagnostics.py \
    -a alignments/ -t gene_trees/ --tree-suffix .treefile \
    -s species_tree.tre -o genewise_diagnostics -p 8
```

This skill was tested with PhyKIT 2.9.3. PhyKIT 2.9 and newer require **Python 3.12 or newer**. On an older Python, `pip install phykit` silently installs the last compatible release (2.8.0) without an error, so always check `phykit --version`. If it reports an older version, create a Python 3.12+ environment (e.g., `python3.12 -m venv pk && pk/bin/pip install phykit`) and pass `--phykit pk/bin/phykit`. The diagnostics script itself runs on any Python 3.9 or newer, because it calls PhyKIT as a separate program.

| Option | Default | Meaning |
|---|---|---|
| `-p/--threads` | half of the CPUs | Number of genes processed in parallel. Each PhyKIT call is pinned to one thread. |
| `-f/--fraction` | 0.5 | Fraction of genes kept in each "top" subset |
| `--palette` | `contrast_three` | ggpubfigs palette. Color 1 marks genes and color 2 marks flagged genes. The script rejects names that are not ggpubfigs palettes. |
| `--phykit` | `phykit` on `PATH` | Path to the PhyKIT executable |
| `--no-figure` | off | Skip the figure |

The run takes about a second per gene on one core. A 869-gene, 94-taxon data matrix took 52 seconds on 24 threads. A single failing command, such as `bss` on a tree without support values, does not stop the run. It is logged in `errors.txt` with a plain-language reason and leaves that value empty. A metric with no values for any gene is left out of `methods_draft.txt`, and a note at the end of that file lists what was omitted.

## Metrics

| Column | PhyKIT command | Better when | What it captures |
|---|---|---|---|
| `alignment_length` | `pis` | higher | Number of sites |
| `parsimony_informative_sites` (and `_pct`) | `pis` | higher | Informative sites |
| `variable_sites` (and `_pct`) | `vs` | no preferred direction | Variability. Very high values may indicate saturation. |
| `rcv` | `toverr` | lower | Compositional heterogeneity among taxa |
| `treeness` | `toverr` | higher | Proportion of tree length on internal branches, a signal-to-noise measure |
| `treeness_over_rcv` | `toverr` | higher | Signal relative to compositional bias |
| `saturation` | `sat` | higher (closer to 1) | Slope of uncorrected distances on patristic distances |
| `dvmc` | `dvmc` | lower | Degree of violation of a molecular clock |
| `evolutionary_rate` | `evo_rate` | no preferred direction | Tree length divided by the number of taxa |
| `mean_pairwise_identity` | `pi` | no preferred direction | Sequence-based proxy for rate |
| `mean_bipartition_support` | `bss` | higher | Mean gene-tree support |
| `lb_score_sd`, `max_lb_score`, `max_lb_taxon` | `lbs -v` | lower | Heterogeneity in long-branch scores, and the taxon with the longest branch |
| `n_spurious_sequences` | `ss` | lower | Terminal branches longer than 20 times the median branch length |
| `normalized_rf` | `rf` | lower | Topological distance from the species tree. Requires `-s`. |

## Outputs

| File | Contents |
|---|---|
| `genewise_metrics.tsv` | One row per gene and one column per metric. This is the main result. |
| `flagged_genes.tsv` | Gene, metric, value, fence, and reason. Uses Tukey fences at 1.5 × IQR, applied only in the "worse" direction, or in both directions for metrics with no preferred direction. |
| `spurious_sequences.tsv` | Gene, taxon, branch length, threshold, and median branch length for each putatively spurious sequence |
| `subsets/top50pct_<metric>.txt` | Gene IDs in the best fraction of genes for each directional metric, ready for building subsampled supermatrices |
| `genewise_diagnostics.pdf` / `.png` | The summary figure (see below) |
| `citations.txt`, `references.bib` | Every reference needed for the metrics that were actually computed |
| `methods_draft.txt` | Methods paragraph with the PhyKIT version and the gene count filled in |
| `summary.txt` | Counts, median of each metric, and metrics omitted from the figure |
| `errors.txt`, `unmatched_files.txt` | Commands that failed, and files without a matching alignment or tree |

## The figure

The figure is 180 mm wide (full page width) and saved as a vector PDF with editable text and as a 300 dpi PNG. It has three panels.

- **A. Distribution of each metric.** Each metric gets a horizontal boxplot with every gene shown as a jittered point. Outlier genes are drawn in the palette's second color, with a count of flagged genes above each panel and a note showing which direction is better. Point size and transparency scale with the number of genes. For data sets of 50 genes or fewer, the two most extreme outliers in each panel are also labeled; for larger data sets panel C names the genes instead. This panel shows the overall character of the data matrix and which genes stand out.
- **B. Spearman correlation among metrics.** This is a lower-triangle heatmap on a diverging scale built from the palette's two colors with white at zero. It shows which metrics are redundant, such as treeness/RCV and RCV, so readers do not count the same signal twice when choosing subsets.
- **C. Genes flagged by the most metrics.** This bar chart shows the top 15 genes. Genes flagged by three or more metrics are highlighted, and a dashed line marks that threshold. These genes are the strongest candidates for closer inspection or removal.

Metrics with no variation (e.g., nRF = 0 for every gene) are dropped from the figure and listed in `summary.txt`.

All colors come from ggpubfigs palettes through pypubfigs. If pypubfigs is not installed, the script uses the same `contrast_three` hex codes and prints a warning. Do not substitute colors from outside the ggpubfigs palettes. For changes beyond the defaults, follow the `scientific-plotting` skill.

## Interpreting and reporting

- A flag means "worth inspecting", not "remove". Before dropping a gene, look at why it was flagged (`flagged_genes.tsv`). A gene flagged for one spurious sequence may only need that sequence removed and the tree rebuilt. A gene flagged in three or more metrics is a stronger candidate for exclusion.
- The subsets support sensitivity analyses. Infer trees from, for example, the top 50% of genes by treeness/RCV, by fewest long-branch problems, and by lowest DVMC. Then compare those topologies with the tree from the full matrix. If a branch changes across subsets, it is sensitive to gene properties.
- Report the median and range of the key metrics, the number of flagged genes, and how flagged genes were handled.
- Write the text with the `scientific-writing` skill if it is available. Start from `methods_draft.txt`, check every number in it, and edit it for the analysis that was actually run.

## Citations

Always cite PhyKIT, plus the reference for each metric that was reported. Cite ggpubfigs whenever the figure is used. The script writes the applicable subset to `citations.txt`. The complete list is below, and the BibTeX entries are in `references.bib`. Every entry was checked against its DOI record.

- **PhyKIT (always).** Steenwyk JL, Buida TJ, Labella AL, Li Y, Shen X-X, Rokas A. 2021. PhyKIT: a broadly applicable UNIX shell toolkit for processing and analyzing phylogenomic data. *Bioinformatics* 37(16):2325-2331. https://doi.org/10.1093/bioinformatics/btab096
- **ggpubfigs (whenever the figure is used).** Steenwyk JL, Rokas A. 2021. ggpubfigs: colorblind-friendly color palettes and ggplot2 graphic system extensions for publication-quality scientific figures. *Microbiology Resource Announcements* 10(44):e00871-21. https://doi.org/10.1128/MRA.00871-21
- **matplotlib (figure).** Hunter JD. 2007. Matplotlib: a 2D graphics environment. *Computing in Science & Engineering* 9(3):90-95. https://doi.org/10.1109/MCSE.2007.55
- **Gene properties in phylogenomics and parsimony-informative sites.** Shen X-X, Salichos L, Rokas A. 2016. *Genome Biology and Evolution* 8(8):2565-2580. https://doi.org/10.1093/gbe/evw179
- **Parsimony-informative sites.** Steenwyk JL, Buida TJ, Li Y, Shen X-X, Rokas A. 2020. ClipKIT. *PLOS Biology* 18(12):e3001007. https://doi.org/10.1371/journal.pbio.3001007
- **RCV, treeness, and treeness/RCV.** Phillips MJ, Penny D. 2003. *Molecular Phylogenetics and Evolution* 28(2):171-185. https://doi.org/10.1016/S1055-7903(03)00057-5
- **Treeness.** Lanyon SM. 1988. *The Auk* 105(3):565-573. https://doi.org/10.1093/auk/105.3.565
- **Saturation.** Philippe H, et al. 2011. *PLoS Biology* 9(3):e1000602. https://doi.org/10.1371/journal.pbio.1000602
- **DVMC.** Liu L, et al. 2017. *PNAS* 114(35). https://doi.org/10.1073/pnas.1616744114
- **Evolutionary rate.** Telford MJ, et al. 2014. *Proceedings of the Royal Society B* 281(1786):20140479. https://doi.org/10.1098/rspb.2014.0479
- **Pairwise identity.** Chen M-Y, Liang D, Zhang P. 2017. *Genome Biology and Evolution* 9(8):1998-2012. https://doi.org/10.1093/gbe/evx147
- **Long-branch scores.** Struck TH. 2014. *Evolutionary Bioinformatics* 10. https://doi.org/10.4137/EBO.S14239
- **Spurious sequences.** Shen X-X, et al. 2018. *Cell* 175(6):1533-1545. https://doi.org/10.1016/j.cell.2018.10.023
- **Robinson-Foulds distance.** Robinson DF, Foulds LR. 1981. *Mathematical Biosciences* 53(1-2):131-147. https://doi.org/10.1016/0025-5564(81)90043-2

If the gene trees or alignments came from the `single-gene-phylogeny` skill, also cite MAFFT, ClipKIT, IQ-TREE, ModelFinder, and UFBoot2 as listed there. Never invent a citation. If a reference cannot be verified, tell the user.
