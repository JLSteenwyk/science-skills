---
name: tree-comparison
description: Compare two phylogenies branch by branch (e.g., concatenation vs coalescent, two data sets, two models, or an inferred vs a published tree). Prunes both trees to shared taxa, classifies every branch as shared, conflicting, or unresolved in the other tree, flags conflicts that are well supported in both trees, names the smallest sets of taxa whose removal makes the trees agree, reports Robinson-Foulds and Kuhner-Felsenstein distances from PhyKIT, and draws a facing-trees (tanglegram) figure with the differing branches highlighted using ggpubfigs palettes. Use when the user asks which branches differ between two trees, whether two topologies conflict, or how to report topological differences.
---

# Tree comparison

Use this skill to find exactly where two trees differ and how much each difference matters. A Robinson-Foulds distance says how many branches differ. This skill says which ones, how strongly each tree supports its version, and which taxa move.

For every branch (bipartition) in either tree, the script reports one of three outcomes.

- **Shared.** Both trees have the branch.
- **Conflict.** The branch is absent from the other tree, and the other tree has a branch that contradicts it. A conflict is **well supported** when both contradicting branches have support at or above the threshold of their tree.
- **Unresolved in the other tree.** The branch is absent, but nothing contradicts it, because the other tree has a polytomy there.

Support thresholds default to 95 for 0-100 support (UFBoot, bootstrap) and 0.95 for 0-1 support (local posterior probability, aBayes), detected separately for each tree. A tree without support values (for example, a published topology) is treated as fixed, so any conflict with it counts as well supported when the other tree's branch is.

## Inputs

- **Two Newick trees.** Any mix of IQ-TREE, RAxML, ASTRAL/ASTER, or plain trees. Labels such as `SH-aLRT/UFBoot` use the last value by default (`--support-field` picks another, e.g., `--support-field 1` for the UFBoot in IQ-TREE `UFBoot/gCF/sCF` labels). ASTER's annotated labels use `localPP`.
- **Short names** for the two trees (`--names concatenation wASTRAL`).
- **An outgroup** (recommended). It is used to draw both trees the same way and to name clades. It does not change the comparison, which uses unrooted bipartitions.

Taxa present in only one tree are pruned and listed in the summary.

## Running it

```bash
pip install -U "phykit>=2.10.1" pypubfigs matplotlib
python scripts/compare_trees.py concat.treefile species_tree.tre \
    --names concatenation wASTRAL --outgroup Species_X,Species_Y -o tree_comparison
```

PhyKIT 2.9.3 and newer need **Python 3.12 or newer**. If PhyKIT lives in another environment, pass `--phykit /path/to/phykit`. The script itself runs on any Python 3 and needs nothing else for the comparison.

## Outputs

| File | Contents |
|---|---|
| `differences.tsv` | Branches found in only one tree: status, well-supported flag, clade, support in its tree, the best-supported contradicting clade in the other tree and its support, and the moving taxa |
| `branch_comparison.tsv` | The same columns for every branch, shared ones included |
| `summary.txt` | Taxa compared, branch counts, RF and normalized RF, KF distance, number of well-supported conflicts, the smallest taxon sets whose removal makes the trees agree, and each difference in words |
| `<name>.pruned.tre` | Both trees pruned to the shared taxa and rooted the same way |
| `tree_comparison.pdf/.png` | Figure (see below) |
| `citations.txt`, `references.bib`, `methods_draft.txt` | References and a methods paragraph with the real numbers |

**Moving taxa.** For each conflict, and for the trees as a whole, the script searches for the smallest sets of up to `--max-movers` taxa (default 2) whose removal resolves it. Several equally small sets are often possible; all of them are listed. For example, if one tree has ((A,B),(C,D)) and the other has (A,B) outside (C,D), removing either {A, B} or {C, D} makes them agree, and the data cannot say which pair moved. If no small set works, the difference involves many taxa (a rearrangement deep in the tree).

## Figure

The two trees face each other as cladograms, with matching tips joined by lines. Tree 2 is rotated to follow tree 1, so crossing lines show taxa that moved. Branches found in both trees are gray, conflicts well supported in both trees are drawn thick in color 2, weakly supported conflicts in color 1, and branches unresolved in the other tree in color 3. Support values are printed on the branches. When exactly one smallest set of taxa makes the trees agree, those taxa are highlighted; otherwise the alternatives are written under the figure. The default palette is ggpubfigs `ito_seven` (`--palette`).

## Interpreting results for the user

- **Lead with well-supported conflicts.** These are real disagreements between the analyses. Weak conflicts and branches unresolved in one tree are usually just uncertainty.
- **Say what the conflict is about**, using the clades and moving taxa (e.g., "the concatenated tree places A+B outside C-H with UFBoot 97, whereas the coalescent tree groups A-D with localPP 1.0").
- **Compare support types with care.** UFBoot, standard bootstrap, and local posterior probabilities are on different scales and measure different things. Report each in its own terms.
- **Explain conflicts with other evidence.** For a concatenation-coalescent conflict, check gCF/sCF from `concatenation-phylogeny` and q1-q3 from `coalescent-species-tree` for the branches involved. Low concordance on both sides points to incomplete lineage sorting on a short branch; one-sided support points to model violation or a few genes with strong signal.
- **RF distance needs context.** A normalized RF of 0.1 can be one branch in a small tree or many in a large one. Report the count of differing branches as well.
- **KF distance** combines topology and branch lengths. It is only meaningful when both trees have branch lengths in the same units (e.g., two ML trees, not an ML tree and an ASTRAL tree).

## Citations

Every run writes `citations.txt` and copies `references.bib`. All entries were checked against their DOI or PubMed records.

- PhyKIT (Steenwyk et al. 2021), which computes the distances.
- Robinson and Foulds (1981) for the RF distance, and Kuhner and Felsenstein (1994) when the KF distance is reported. PhyKIT 2.10.1's help text gives a DOI for the KF distance that does not resolve; cite the Molecular Biology and Evolution article in `references.bib` instead.
- ggpubfigs (Steenwyk and Rokas 2021) and matplotlib (Hunter 2007) for the figure.

Also cite the methods that produced each tree. Never invent a citation.
