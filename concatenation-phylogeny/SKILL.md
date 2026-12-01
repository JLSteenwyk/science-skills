---
name: concatenation-phylogeny
description: Infer a concatenation-based (supermatrix) species tree from a set of gene alignments with PhyKIT (create_concatenation_matrix) and IQ-TREE (edge-linked proportional partition model, ModelFinder with partition merging, 1,000 ultrafast bootstraps), then quantify genealogical concordance with gene and site concordance factors (gCF, sCFL) and flag branches that bootstrap supports but most genes or sites do not. Writes the tree, an annotated UFBoot/gCF/sCF tree, a branch table, a colorblind-friendly figure with ggpubfigs palettes, a methods paragraph, and every citation. Use when the user wants a concatenated or partitioned phylogenomic tree, a supermatrix analysis, concordance factors, or asks how well a high-bootstrap branch is really supported.
---

# Concatenation phylogeny

Use this skill to build a species tree from many gene alignments by concatenating them into one supermatrix. The workflow has four steps.

1. **Supermatrix.** PhyKIT `create_concatenation_matrix` joins the alignments, fills missing taxa with gaps, and writes the partition file and an occupancy table.
2. **Tree.** IQ-TREE infers the maximum-likelihood tree with an edge-linked proportional partition model (`-p`). ModelFinder merges partitions with similar models (`-m MFP+MERGE`, relaxed clustering of the top 10% of pairs) and selects each model by BIC. Support comes from 1,000 ultrafast bootstrap replicates (`-B 1000`).
3. **Concordance.** IQ-TREE computes the gene concordance factor (gCF, the percentage of decisive gene trees that contain the branch) and the likelihood-based site concordance factor (sCFL, from 100 quartets per branch).
4. **Diagnosis.** For each branch, the script tests whether the two alternative topologies (gDF1 and gDF2) are equally frequent among discordant gene trees, as expected under incomplete lineage sorting alone. It also flags well-bootstrapped branches that few genes or sites support.

Do not change these settings unless the user asks. If they do, the methods text and the citations change with them.

## Inputs

- **A directory of gene alignments**, one FASTA file per gene, all DNA or all protein. Run `ortholog-screening` first; alignments with a taxon present twice are skipped.
- **A directory of gene trees** (recommended), one per gene, with the same gene IDs (e.g., the `.treefile` files from `single-gene-phylogeny`). They are used for gCF. Without them, the script infers one tree per locus with IQ-TREE `-S`, which adds time.
- **An outgroup** (recommended), used only to root the output tree and the figure.

Gene IDs come from file names, as in the other skills (known extensions are removed, and `--aln-suffix`/`--tree-suffix` select one file type).

## Running it

```bash
pip install -U "phykit>=2.10.1" pypubfigs matplotlib
conda install -c bioconda iqtree        # IQ-TREE 2.2 or newer; IQ-TREE 3 recommended
python scripts/concatenation_phylogeny.py \
    -a alignments/ -t gene_trees/ --tree-suffix .treefile \
    --outgroup Species_X,Species_Y -o concatenation -p 8
```

PhyKIT 2.9.3 and newer need **Python 3.12 or newer**. If PhyKIT lives in another environment, pass `--phykit /path/to/phykit`. The script itself runs on any Python 3.

Partition merging is the slow step. For large data sets:

- `--mset LG,WAG,JTT,Q.pfam` (or `GTR,HKY` for DNA) restricts the candidate models.
- `-m MFP` keeps one partition per gene and skips merging.
- `--rcluster` lowers or raises the fraction of partition pairs examined.

Long runs can be resumed: rerunning the same command reuses finished steps, and `--redo` starts over. A 50-gene, 12-taxon protein data set took about 4 minutes on 4 threads with `--mset LG,WAG`.

## Outputs

| File | Contents |
|---|---|
| `concat.treefile` | Maximum-likelihood tree with UFBoot support (unrooted, as IQ-TREE writes it) |
| `concat.rooted.treefile` | The same tree rooted on the outgroup (or at the midpoint) |
| `concordance.tre` | Rooted tree with `UFBoot/gCF/sCF` on every branch |
| `branch_support.tsv` | One row per branch: clade, UFBoot, length, gCF, gDF1, gDF2, gDFP, sCF, sDF1, sDF2, the two discordance tests, and flags |
| `supermatrix.fa`, `partitions.nex`, `occupancy.tsv` | The concatenated alignment, one charset per gene, and per-gene taxon occupancy |
| `gene_trees.tre` | The gene trees used for gCF (reuse them in `coalescent-species-tree`) |
| `iqtree/` | IQ-TREE reports, logs, and the best partition scheme (`concat.best_scheme.nex`) |
| `concatenation_phylogeny.pdf/.png` | Figure (see below) |
| `summary.txt`, `commands.log`, `tool_output.log`, `skipped_alignments.tsv` | Run summary with every branch, exact commands, raw tool output, and skipped files |
| `citations.txt`, `references.bib`, `methods_draft.txt` | References and a methods paragraph filled in with the versions, model choices, and counts |

## Figure

- **A.** The rooted tree with `UFBoot/gCF/sCF` on each branch and a branch ID in blue. Flagged branches are orange.
- **B.** gCF against sCF for every branch, colored by UFBoot. Dashed lines mark 33%, the value expected when the three resolutions of a branch are equally likely.
- **C.** For each branch, the share of decisive gene trees that support it (gCF), support each of the two alternative resolutions (gDF1, gDF2), or are paraphyletic (gDFP). An asterisk marks branches where gDF1 and gDF2 differ significantly.

The default palette is ggpubfigs `ito_seven`. Any ggpubfigs palette with at least four colors works (`--palette`).

## Interpreting results for the user

- **Bootstrap measures sampling error, not conflict.** With thousands of sites, UFBoot reaches 100 for almost every branch, including branches that few genes support. Report gCF and sCF next to UFBoot for every branch discussed.
- **Flagged branches** fall into two groups.
  - "UFBoot ≥ 95 but gCF < 33%", or "more gene trees support an alternative", means the concatenated signal disagrees with most genes. Recommend comparing with the coalescent tree (`coalescent-species-tree`, then `tree-comparison`) before drawing conclusions about that relationship.
  - "Unequal gene discordance" means one alternative topology is more common than the other among discordant genes. Incomplete lineage sorting alone predicts equal frequencies, so suggest introgression, systematic error (for example, long-branch attraction or compositional bias), or paralogy as explanations to examine. Do not present any one of them as established.
- **Low gCF with low but balanced gDF1 and gDF2** is expected for short branches under incomplete lineage sorting. A high gDFP usually means gene trees are poorly resolved (short genes), not that they conflict.
- **sCF near 33%** means sites barely distinguish the three resolutions. The site test (sDF1 vs sDF2) is reported in the table but not used for flags, because sites are not independent and the test is anti-conservative.
- **Rooting.** The ML tree is unrooted. State the outgroup used, or that midpoint rooting was used only for display.

## Methods text

`methods_draft.txt` is written by the script with the real numbers. Edit it to follow the `scientific-writing` skill if needed. For example:

> A concatenated data matrix of 50 gene alignments (12,500 sites, 12 taxa) was constructed using PhyKIT v2.10.1 (Steenwyk et al. 2021). The maximum-likelihood phylogeny was inferred using IQ-TREE v3.0.1 (Wong et al. 2026) with an edge-linked proportional partition model (Chernomor et al. 2016), in which partitions with similar models were merged and the best-fitting model for each merged partition was selected using ModelFinder (Kalyaanamoorthy et al. 2017) according to the BIC...

Never copy the example values above into a manuscript.

## Citations

Every run writes `citations.txt` with the references for the analyses it performed, and copies `references.bib`. All entries were checked against their DOI records.

- PhyKIT (Steenwyk et al. 2021) and IQ-TREE 3 (Wong et al. 2026) or IQ-TREE 2 (Minh et al. 2020), matching the version used.
- Partition models (Chernomor et al. 2016).
- ModelFinder (Kalyaanamoorthy et al. 2017), and relaxed clustering (Lanfear et al. 2014) when partitions are merged.
- UFBoot2 (Hoang et al. 2018).
- Concordance factors (Minh et al. 2020), and sCFL (Mo et al. 2023).
- Benjamini and Hochberg (1995) for the adjusted p-values.
- ggpubfigs (Steenwyk and Rokas 2021) and matplotlib (Hunter 2007) for the figure.

If the workflow is changed (for example, `-bnni`, a mixture model, or a different bootstrap), check the "To cite" section of `iqtree/concat.iqtree` for further required citations. Never invent a citation.
