---
name: ortholog-screening
description: Screen a set of putatively single-copy ortholog alignments (and their gene trees) for spurious sequences, such as hidden paralogs, contaminants, fragments, and misaligned or non-homologous segments, using PhyKIT (spurious_sequence with the median-factor and TreeShrink-like diameter-impact methods, alignment_outlier_taxa, alignment_outlier_regions) plus duplicate-taxon, length, and expected-clade checks. Combines the lines of evidence per sequence, writes a removal list, a review list, per-taxon totals, optional cleaned alignments, a colorblind-friendly figure with ggpubfigs palettes, and every citation. Use when the user wants to check orthologs, find contamination or paralogs, clean a phylogenomic data matrix before concatenation or coalescent analysis, or asks why one taxon behaves strangely across genes.
---

# Ortholog screening

Use this skill before building a phylogenomic data matrix, to find sequences that should not be in a single-copy ortholog alignment. Each sequence (one gene in one taxon) is tested with several independent lines of evidence. A sequence goes on the removal list when two or more lines agree, or when there is direct evidence of paralogy. Everything else that was flagged goes on a review list. All tests come from PhyKIT except for three small checks done in the script. The figure uses ggpubfigs colors through pypubfigs, and each run writes the citations it needs.

## Inputs

- **A directory of gene alignments**, one FASTA file per gene (e.g., `.mafft.clipkit` from the `single-gene-phylogeny` skill).
- **A directory of gene trees** (recommended), one per gene, with support values. The tree-based lines of evidence need them.
- **An expected-clades file** (optional, recommended for hidden paralogy). Each line lists the taxa of one clade the user is confident in, separated by spaces, in the format PhyKIT's `hidden_paralogy_check` uses:

  ```text
  Species_A Species_B Species_C Species_D
  Species_E Species_F Species_G Species_H
  ```

  Ask the user for these clades, or build them from an accepted taxonomy. Do not take them from the species tree inferred from the same genes, because that is circular.

Gene IDs come from file names exactly as in `genewise-diagnostics` (known extensions are removed from the end, and `--aln-suffix`/`--tree-suffix` select one file type). Genes with an alignment but no tree get the alignment-based checks only. If sequence IDs carry more than the taxon name (`Species_A|gene123`), pass `--taxon-delimiter '|'` so that duplicate taxa and per-taxon totals are counted by taxon.

## Running it

```bash
pip install -U "phykit>=2.10.1" pypubfigs pandas matplotlib biopython
phykit --version        # 2.10.1 recommended; 2.9.3 is the minimum
python scripts/ortholog_screening.py \
    -a alignments/ -t gene_trees/ --tree-suffix .treefile \
    -c expected_clades.txt -o ortholog_screening -p 8
```

PhyKIT 2.9.3 and newer need **Python 3.12 or newer**. On an older Python, `pip` silently installs PhyKIT 2.8.0, which lacks the commands used here, and the script stops with an error saying so. In that case, make a Python 3.12 environment and pass `--phykit /path/to/phykit`.

A 869-gene, 94-taxon data matrix took 38 seconds on 24 threads.

## Lines of evidence

| Line | Test | Source |
|---|---|---|
| **Long branch** | Terminal branch at least 20 times the median terminal branch of the gene tree (`spurious_sequence`, median-factor), **or** an outlier in the tree-diameter-impact test (`spurious_sequence --method diameter-impact --tree-list`) with a Benjamini-Hochberg q ≤ 0.05 | PhyKIT; Shen et al. 2018; Mai and Mirarab 2018 |
| **Divergent sequence** | Unusual amino acid or nucleotide composition, or high mean distance to the other sequences (`alignment_outlier_taxa`, robust z ≥ 4) | PhyKIT |
| **Length/occupancy** | Fewer than 0.5 times or more than 1.5 times the gene's median ungapped length, or a gap/occupancy outlier in `alignment_outlier_taxa` | Script and PhyKIT |
| **Local non-homology** | At least 20% of the sequence's residues fall in regions flagged by `alignment_outlier_regions` | PhyKIT; Zhang et al. 2021 (TAPER) |
| **Paralogy** | The taxon occurs more than once in the alignment, or the taxon is the one whose removal resolves every conflict between an expected clade and gene-tree branches with support ≥ 95 | Script; Siu-Ting et al. 2019 |

The script makes these choices deliberately:

- **Diameter-impact calibration.** With 100 or more trees, the test is calibrated separately for each taxon, as in TreeShrink's default mode. This keeps lineages that are always fast evolving from being flagged in every gene. With fewer trees, it is calibrated across all genes. Override with `--di-mode`.
- **Clade conflicts are support-aware.** Before PhyKIT 2.10.1, `hidden_paralogy_check` ignored support, so a weakly supported misplacement counted the same as a strong one (2.10.1 adds `--min-support`). The script keeps its own split-based check, which also names the taxon responsible and works with older versions. Here, only branches with support at or above `--min-support` (default 95, for UFBoot) count. The script then names the one or two taxa whose removal resolves the conflict. A conflict that no single taxon explains is written to `gene_notes.txt` instead of being blamed on a sequence.
- **Features not counted as evidence.** Three features from `alignment_outlier_taxa` stay in `raw/outlier_taxa.tsv` with `counted = False`:
  - **`entropy_burden`** tracks how much of a sequence falls in variable sites. On real data it mostly flags fragments, so it double counts the length line.
  - **`rcvt`** is computed from symbol counts, so it rises with sequence length as well as with composition. Counting it would double count the length line, and `composition_distance` already covers composition. (PhyKIT 2.9.3 also reported it on the wrong scale; this is fixed in 2.10.1.)
  - **`composition_distance` for short sequences** is not counted, because composition estimated from few residues is noise.
- **Majority flags are dropped.** A feature that flags more than half of a gene's taxa is ignored for that gene and noted in `errors.txt`. This happened with PhyKIT 2.9.3 (fixed in 2.10.1), whose fallback for a zero median absolute deviation flagged a tied majority; the guard stays in place as a safeguard.
- **Paralogy counts on its own.** A single-copy ortholog should neither occur twice in one taxon nor contradict a well-supported expected clade, so paralogy alone is enough for the removal list. Use `--paralogy-not-decisive` to require two lines of evidence for paralogy as well. Mention to the user that a clade conflict can also come from incomplete lineage sorting or horizontal transfer when the expected clade is shallow.

Every other threshold is an option: `--min-evidence`, `--factor`, `--alpha`, `--aot-z`, `--region-cutoff`, `--min-region`, `--min-region-frac`, `--short`, `--long`, `--min-support`, and `--max-culprits`.

## Outputs

| File | Contents |
|---|---|
| `removal_list.tsv` | Sequences to remove, with the reason and every piece of evidence |
| `review_list.tsv` | Sequences flagged by one line only. Look at them; do not remove them by default |
| `sequence_evidence.tsv` | One row per gene and sequence, with a 0/1 column per line of evidence |
| `taxon_summary.tsv` | Per taxon: genes present, genes flagged, genes on the removal list, flags per line |
| `gene_notes.txt` | Gene-level problems: multi-copy taxa and clade conflicts that no single taxon explains |
| `raw/` | Unfiltered output of every test, including all diameter-impact p- and q-values |
| `cleaned_alignments/` | Only with `--write-cleaned`. Alignments without removal-list sequences. With `--mask-regions`, outlier regions are also masked with `?`. All changes are logged in `changes.tsv` |
| `ortholog_screening.pdf/.png` | Figure (see below) |
| `citations.txt`, `references.bib`, `methods_draft.txt` | References and a methods paragraph that states the thresholds used |
| `summary.txt`, `errors.txt`, `unmatched_files.txt` | Run summary, skipped or failed commands, and files without a partner |

Gene trees must be re-inferred after sequences are removed. Run the `single-gene-phylogeny` skill on each cleaned alignment, or rerun IQ-TREE with the same settings.

## Figure

- **A.** Genes by taxa for the flagged sequences, colored by decision (removal list or review only). The number in each cell is the number of lines of evidence. Large data sets show the 40 genes and 30 taxa with the most flags.
- **B.** Flags per taxon, summed over genes and stacked by line of evidence. One taxon with many flags across genes points to a sample-level problem, such as contamination, a poor assembly, or a fragmented transcriptome, rather than a single bad ortholog.
- **C.** Terminal branch length relative to the gene's median terminal branch, for every sequence, on a log scale. Removal-list sequences are stacked in color 2. The dashed line marks the 20× rule.

The default palette is ggpubfigs `ito_seven`. Any ggpubfigs palette with at least five colors works (`--palette`).

## Interpreting results for the user

- **Report the removal list first**, grouped by reason. Contaminants usually have a long branch and a divergent sequence. Hidden paralogs usually have a clade conflict on a well-supported branch and an otherwise normal sequence.
- **Report taxa flagged in many genes** (top of `taxon_summary.tsv`). Suggest checking those samples for contamination or assembly quality before blaming individual genes.
- **Keep fragments and small misaligned segments on the review list.** They are incomplete or locally wrong, not necessarily non-orthologous. Masking (`--mask-regions`) fixes the segments without dropping the sequence.
- **Removal changes the data matrix.** Recommend rerunning the gene trees and `genewise-diagnostics` on the cleaned alignments. Also recommend a sensitivity analysis with and without the removed sequences when a key relationship depends on the flagged taxa.

## Citations

Every run writes `citations.txt` with the references for the analyses it performed, and copies `references.bib`. Cite PhyKIT for all runs; Shen et al. 2018, Mai and Mirarab 2018, and Benjamini and Hochberg 1995 when trees were used; Zhang et al. 2021 for outlier regions; Siu-Ting et al. 2019 when expected clades were tested; and ggpubfigs and matplotlib for the figure. All entries in `references.bib` were checked against their DOI records.
