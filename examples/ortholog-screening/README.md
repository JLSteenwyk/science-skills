# Example: ortholog-screening

**Prompt:** `/ortholog-screening check the orthologs in input/alignments using the trees in input/gene_trees; the expected clades are in input/expected_clades.txt`

**Input:** 30 simulated protein alignments ([`input/alignments/`](input/alignments)), IQ-TREE gene trees with 1,000 ultrafast bootstraps ([`input/gene_trees/`](input/gene_trees)), and three expected clades ([`input/expected_clades.txt`](input/expected_clades.txt)). Five kinds of problems were planted in seven genes, so the expected answer is known.

| Gene | Planted problem |
|---|---|
| gene04 | Species_B is a hidden paralog. Its sequence sits next to the Species_E–H clade instead of with Species_A, C, and D. |
| gene09, gene16, gene22 | Species_D is a contaminant from a distant lineage, simulated on a branch of 4 substitutions per site. |
| gene12 | Species_F is a fragment; 70% of its residues are missing. |
| gene19 | Species_K carries a 40-residue non-homologous segment. |
| gene27 | Species_H occurs twice. No gene tree was inferred for this gene, because IQ-TREE rejects duplicate names. |

**Command run by the skill:**

```bash
python scripts/ortholog_screening.py -a input/alignments -t input/gene_trees \
    -c input/expected_clades.txt -o output --write-cleaned --mask-regions
```

## Figure

![Ortholog screening figure](output/ortholog_screening.png)

**A.** Flagged sequences by gene and taxon. Dark cells are on the removal list and light cells are for review only. The number is the count of lines of evidence.
**B.** Flags per taxon, stacked by line of evidence. Species_D stands out, as a contaminated sample would.
**C.** Terminal branch length relative to the gene's median terminal branch. The three contaminant sequences lie beyond the 20× line.

Vector version: [`output/ortholog_screening.pdf`](output/ortholog_screening.pdf)

## Result

The removal list ([`removal_list.tsv`](output/removal_list.tsv)) holds exactly the planted non-orthologous sequences (the contaminant in three genes, the hidden paralog, and the duplicated taxon) and nothing else.

| Gene | Sequence | Why it was removed |
|---|---|---|
| gene09, gene16, gene22 | Species_D | Long branch (27 to 34 times the median terminal branch) and divergent sequence (mean distance to the other sequences 1.8 to 2.0 times the threshold) |
| gene04 | Species_B | Paralogy. It breaks the expected Species_A–D clade on a branch with 100% support, and removing it alone resolves the conflict. Its branch length and sequence look normal, which is typical of hidden paralogs. |
| gene27 | Species_H | Paralogy. The taxon occurs twice, so both copies were removed. |

The other two planted problems are on the review list ([`review_list.tsv`](output/review_list.tsv)), as intended.

- **gene12, Species_F (fragment).** It is 0.30 times the median length. A fragment is incomplete, not necessarily non-orthologous, so one line of evidence is not enough for removal.
- **gene19, Species_K (non-homologous segment).** `alignment_outlier_regions` found the segment (residues 118–161), and `--mask-regions` masked it in [`cleaned_alignments/gene19.fa`](output/cleaned_alignments/gene19.fa). Masking keeps the rest of the sequence. Because the segment covers 18% of the sequence, below the 20% threshold, it was not counted as evidence for removal.

Three more sequences (gene07 Species_I, gene11 Species_B, gene24 Species_L) are on the review list because of a single marginal composition or distance flag. These are the expected false positives of a z-score test, and the two-line rule keeps them in the matrix.

Two tests behaved differently, as expected for a small data set.

- **Diameter impact reached significance only for gene09.** With only 29 trees, the Benjamini-Hochberg correction is strict (q = 0.03, 0.13, and 0.16 for the three contaminants). The 20× rule caught all three.
- **The zero-MAD fallback in PhyKIT 2.9.3 (fixed in 2.10.1) flagged 11 of 12 taxa in gene12 for `entropy_burden`.** The script ignored that feature for the gene and logged it in [`errors.txt`](output/errors.txt).

From [`summary.txt`](output/summary.txt):

```text
PhyKIT version: 2.9.3
Genes screened: 30 (29 with gene trees)
Diameter-impact calibration: across all genes
Sequences screened: 360
Sequences with >=1 line of evidence: 10
Removal list (>= 2 lines, or paralogy): 5 sequences in 5 genes
Flags per line of evidence: Long branch 3, Divergent sequence 7, Length/occupancy 1, Local non-homology 0, Paralogy 2
Most frequently flagged taxa: Species_D (3/30 genes), Species_B (2/30 genes), Species_H (1/30 genes), Species_F (1/30 genes), Species_I (1/30 genes)
```

(The removal list counts gene27's two copies of Species_H as one row.)

## Methods text written by the skill

See [`methods_draft.txt`](output/methods_draft.txt). The paragraph states every threshold used, and [`citations.txt`](output/citations.txt) and [`references.bib`](output/references.bib) list the references.

## Files

| File | Contents |
|---|---|
| [`removal_list.tsv`](output/removal_list.tsv), [`review_list.tsv`](output/review_list.tsv) | Decisions with all evidence |
| [`sequence_evidence.tsv`](output/sequence_evidence.tsv) | One row per gene and sequence |
| [`taxon_summary.tsv`](output/taxon_summary.tsv) | Flags per taxon across genes |
| [`gene_notes.txt`](output/gene_notes.txt) | Gene-level problems (gene27 is multi-copy) |
| [`raw/`](output/raw) | Unfiltered output of every test |
| [`cleaned_alignments/`](output/cleaned_alignments) | Alignments without removal-list sequences and with outlier regions masked; changes in [`changes.tsv`](output/cleaned_alignments/changes.tsv) |
