<p align="center">
  <img src="assets/banner.svg" alt="science-skills: Claude Code skills for reproducible, well-cited science" width="100%">
</p>

<p align="center">
  <a href="#skills"><img alt="Skills" src="https://img.shields.io/badge/skills-8-0072B2?style=flat-square"></a>
  <a href="https://docs.claude.com/en/docs/claude-code/skills"><img alt="Claude Code" src="https://img.shields.io/badge/Claude%20Code-skills-D55E00?style=flat-square"></a>
  <a href="#citing"><img alt="Citations included" src="https://img.shields.io/badge/citations-DOI%20verified-009E73?style=flat-square"></a>
  <a href="https://github.com/JLSteenwyk/ggpubfigs"><img alt="Colorblind friendly" src="https://img.shields.io/badge/figures-colorblind%20friendly-CC79A7?style=flat-square"></a>
</p>

<p align="center">
  <b>Opinionated, tested workflows that turn Claude into a careful scientific collaborator.</b><br>
  Each skill encodes how the work should be done <i>and</i> how it should be cited.
</p>

---

## Skills

| | Skill | What it does | Example |
|:-:|---|---|:-:|
| ✍️ | [**scientific-writing**](scientific-writing/SKILL.md) | Drafts and edits manuscripts in a precise, measured academic voice. It strips out AI writing tells, avoids first person, follows a clear paragraph and section structure, and ends with a 50-point self-audit. | [before / after](examples/scientific-writing/) |
| 🌳 | [**single-gene-phylogeny**](single-gene-phylogeny/SKILL.md) | Takes an unaligned FASTA file through **MAFFT** (`--auto`), **ClipKIT** (default smart-gap mode), and **IQ-TREE** (ModelFinder with 1,000 ultrafast bootstraps) to a tree. It also produces ready-to-paste methods text and a complete reference list. | [tree + methods](examples/single-gene-phylogeny/) |
| 🧬 | [**genewise-diagnostics**](genewise-diagnostics/SKILL.md) | Profiles every gene in a phylogenomic data matrix with [**PhyKIT**](https://github.com/JLSteenwyk/PhyKIT). It covers information content, compositional bias, saturation, clock-likeness, long branches, spurious sequences, and distance from the species tree. It flags outlier genes, writes top-fraction subsets for sensitivity analyses, draws a three-panel summary figure, and reports every citation needed. | [figure + tables](examples/genewise-diagnostics/) |
| 🔍 | [**ortholog-screening**](ortholog-screening/SKILL.md) | Screens single-copy ortholog alignments and gene trees for hidden paralogs, contaminants, fragments, and non-homologous segments with [**PhyKIT**](https://github.com/JLSteenwyk/PhyKIT) (long-branch, TreeShrink-like diameter-impact, outlier-taxon, and TAPER-style outlier-region tests), plus duplicate-taxon, length, and expected-clade checks. Sequences supported by several lines of evidence go on a removal list. It also writes per-taxon totals, optional cleaned alignments, a three-panel figure, and every citation. | [figure + removal list](examples/ortholog-screening/) |
| 🧱 | [**concatenation-phylogeny**](concatenation-phylogeny/SKILL.md) | Builds a supermatrix with [**PhyKIT**](https://github.com/JLSteenwyk/PhyKIT) and infers the species tree with **IQ-TREE** (one ModelFinder-selected substitution model, 1,000 ultrafast bootstraps). It then measures gene and site concordance factors for every branch and flags branches that bootstrap supports but most genes or sites do not. | [figure + concordance](examples/concatenation-phylogeny/) |
| 🌲 | [**coalescent-species-tree**](coalescent-species-tree/SKILL.md) | Summarizes gene trees into a species tree with **weighted ASTRAL** (ASTER). It reports local posterior probabilities and quartet frequencies, tests every branch for a polytomy, and finds the gene trees that disagree most with the species tree. | [figure + polytomy tests](examples/coalescent-species-tree/) |
| ⚖️ | [**tree-comparison**](tree-comparison/SKILL.md) | Compares two trees branch by branch. It lists every branch that differs, says whether each conflict is well supported in both trees, names the taxa that move, and draws the two trees face to face with the differences highlighted. | [tanglegram + table](examples/tree-comparison/) |
| 📊 | [**scientific-plotting**](scientific-plotting/SKILL.md) | Creates bespoke biological illustrations, individual-level plots and multi-panel figures with colorblind-friendly palettes from [**ggpubfigs**](https://github.com/JLSteenwyk/ggpubfigs) in R or [**pypubfigs**](https://github.com/JLSteenwyk/pypubfigs) in Python. Reflows figures at print size, checks evidence, and coordinates manuscript-wide styles. | [Figure gallery](examples/scientific-plotting/) · [Illustrated atlas](examples/scientific-plotting/atlas/) |

The skills are designed to work together. Gene trees built with `single-gene-phylogeny` feed straight into `ortholog-screening`, and the cleaned alignments go on to `genewise-diagnostics`. The cleaned alignments and gene trees then give a species tree by `concatenation-phylogeny` and by `coalescent-species-tree`, and `tree-comparison` shows where the two disagree. Methods paragraphs follow the house style of `scientific-writing`, and every figure follows the rules of `scientific-plotting`.

**Scientific visualization has a dedicated [collection of 16 skills](https://github.com/JLSteenwyk/scientific-visualization-skills).** The [interactive gallery](https://jlsteenwyk.com/scientific-visualization-skills/) pairs each task with example figures, editable source files and a prompt. The `scientific-plotting` folder here continues to work on its own. Keep one active copy of that skill per assistant.

## Gallery

The examples include seeded simulations and [illustrated studies](examples/scientific-plotting/) using real leaf, flower, maize and penguin measurements. See [`examples/`](examples/) for inputs and outputs.

**genewise-diagnostics.** This is the summary figure for 20 simulated genes. Two problems were planted: a long branch in gene07 and saturation in gene13. Both were recovered, and they are the only genes flagged by three or more metrics (panel C). [Full example →](examples/genewise-diagnostics/)

<p align="center">
  <img src="examples/genewise-diagnostics/output/genewise_diagnostics.png" alt="Gene-wise diagnostics: metric distributions, metric correlations, and the most-flagged genes" width="88%">
</p>

**ortholog-screening.** Thirty simulated genes with planted problems: a contaminant in three genes, a hidden paralog, a duplicated taxon, a fragment, and a non-homologous segment. The removal list holds exactly the contaminant, paralog, and duplicate sequences. The fragment is left for review, and the segment is masked. [Full example →](examples/ortholog-screening/)

<p align="center">
  <img src="examples/ortholog-screening/output/ortholog_screening.png" alt="Ortholog screening: flagged sequences by gene and taxon, flags per taxon, and terminal branch length ratios" width="88%">
</p>

**concatenation-phylogeny.** Fifty genes simulated under the multispecies coalescent, with three short internal branches. The concatenated tree has UFBoot 100 almost everywhere, but only 18% of gene trees contain the short-branched Species_A–D clade (gCF, panels A and C), so the skill flags it. It also flags the one wrong branch, Species_I + Species_K, which fewer genes support than an alternative. [Full example →](examples/concatenation-phylogeny/)

<p align="center">
  <img src="examples/concatenation-phylogeny/output/concatenation_phylogeny.png" alt="Concatenation phylogeny: tree with UFBoot/gCF/sCF, gCF vs sCF, and gene-tree discordance per branch" width="88%">
</p>

**coalescent-species-tree.** The same 50 gene trees summarized with weighted ASTRAL. The species tree is also correct, and for the two shortest branches the polytomy test cannot reject equal quartet frequencies (dashed orange in panel A). [Full example →](examples/coalescent-species-tree/)

<p align="center">
  <img src="examples/coalescent-species-tree/output/coalescent_species_tree.png" alt="Coalescent species tree: tree with local posterior probabilities, gene-tree discordance, and quartet support per branch" width="88%">
</p>

**tree-comparison.** The species tree is compared with the gene tree of gene01, whose simulated genealogy places Species_C next to Species_E–H. The comparison finds four differing branches, three of them well supported in both trees, and names Species_C as the one taxon whose removal makes the trees agree. [Full example →](examples/tree-comparison/)

<p align="center">
  <img src="examples/tree-comparison/output/tree_comparison.png" alt="Tree comparison: species tree and gene tree facing each other with conflicting branches highlighted" width="80%">
</p>

**[scientific-plotting](examples/scientific-plotting/)** pairs biological drawings with the observations behind them. Follow the two flowers with identical lengths, the maize pair that reverses the pattern in its pot, or the two oak leaves that exchange ranks. [See the three studies →](examples/scientific-plotting/three-studies/)

<p align="center">
  <a href="examples/scientific-plotting/three-studies/"><img src="examples/scientific-plotting/three-studies/proof/figure.png" alt="Iris petal and sepal widths with counts of shared measurements, a pair of maize seedlings with differences by pot, and two measured oak outlines with all twelve ranks." width="98%"></a>
</p>

[**Explore 70 leaves**](examples/scientific-plotting/leaves/) · [**Try the interactive iris plot**](examples/scientific-plotting/iris/) · [**Trace a maize pair**](examples/scientific-plotting/benchmark/botany/) · [**Browse all examples**](examples/scientific-plotting/) · [**Download 22 practice projects**](https://github.com/JLSteenwyk/science-skills/raw/refs/heads/main/examples/scientific-plotting/atlas/editable-projects.zip)

The [illustrated atlas](examples/scientific-plotting/atlas/) includes [competing receptor models](examples/scientific-plotting/atlas/#which-model-fits-the-control) and [exon, signal and protein tracks](examples/scientific-plotting/atlas/#one-locus-two-coordinate-systems). Both use simulated data. The [composition guide](scientific-plotting/references/illustrated-series.md) shows how to plan a main figure and a supplement together.

<details>
<summary>More plotting examples in R and Python</summary>

**Mushroom anatomy and individual spores.** In this simulated example, follow the gold ring from the enlarged spore to G3, column 2 and then to its numbered point. The cap drawings explain the two groups. The 39 complete observations reveal where they overlap. [See all four layouts in R and Python →](examples/scientific-plotting/)

<p align="center">
  <img src="examples/scientific-plotting/spores_python.png" alt="Schematic gills and pores, measured spore dimensions, and numbered length-to-width ratios for eight simulated fruiting bodies. G3 spore 2 has a ratio of 2.00." width="90%">
</p>

**[Explore the illustrated figure atlas](examples/scientific-plotting/atlas/)** with six runnable families, editable biological drawings and a searchable offline gallery. In this simulated time series, find the missed visit in L2 and the late decline in L3. Compare the [89 mm](examples/scientific-plotting/atlas/proofs/time-89.pdf) and [183 mm](examples/scientific-plotting/atlas/proofs/time-183.pdf) placements.

<p align="center">
  <img src="examples/scientific-plotting/atlas/proofs/time-183.png" alt="Leaf development, cohort median and separate individual trajectories with a gap in L2 and a late decline in L3." width="85%">
</p>

**The same evidence at two widths.** In 342 penguin records, the association between bill length and depth changes sign when species are pooled. The [publication example](examples/scientific-plotting/journals/) includes editable drawings, a data-only version, and a check that reads every plotted coordinate back from the PDF. Compare the [183 mm figure](examples/scientific-plotting/journals/bills_nature.pdf) with the [89 mm version](examples/scientific-plotting/journals/bills_nature_compact.pdf).

**[Build the offline starter kit](examples/scientific-plotting/atlas/#build-the-offline-starter-kit)** to try the gallery, download all 22 editable projects and compare a coordinated set of manuscript figures.

**[Follow a measurement from plant to plot](examples/scientific-plotting/benchmark/botany/)** in Darwin’s maize table. Compare the [illustrated proof](examples/scientific-plotting/benchmark/botany/placement/maize.pdf) with the [measurement-only version](examples/scientific-plotting/benchmark/botany/placement/measurements.pdf). The [four evaluation cases](examples/scientific-plotting/benchmark/) include the original briefs, evidence checks, first results and revisions.

**[Test what the drawing adds](examples/scientific-plotting/reader-study/)** with two matched proofs of ten simulated fish. The [proof review](scientific-plotting/references/proof-review.md) checks visible marks and companion text, prepares offline reader sheets and highlights changes between revisions.

</details>

**single-gene-phylogeny.** Twelve unaligned sequences go in. The skill returns the trimmed alignment, an IQ-TREE tree with ultrafast bootstrap support that recovers the simulated topology, the best-fit model (Q.PFAM+G4), and a methods paragraph with every citation. [Full example →](examples/single-gene-phylogeny/)

**scientific-writing.** A draft paragraph full of AI-style filler is rewritten into precise scientific prose. A table explains each change, and the self-audit score rises from 13 to 43 out of 50. [Full example →](examples/scientific-writing/)

### Check your installation

```bash
examples/make_examples.sh    # regenerates the simulations in ~20 minutes on 8 threads
```

The [real-data plotting example](examples/scientific-plotting/journals/#build-and-verify) has a separate build and PDF check. The simulations need ASTER (`wastral`, `astral4`) on your `PATH` for the coalescent example. Set `PHYKIT=/path/to/phykit` if PhyKIT ≥ 2.9.3 lives in a separate Python 3.12 environment, or set `SKIP_R=1` to skip the R figure.

## Quick start

```bash
git clone https://github.com/JLSteenwyk/science-skills.git
mkdir -p ~/.claude/skills
cp -r science-skills/{scientific-writing,single-gene-phylogeny,ortholog-screening,genewise-diagnostics,concatenation-phylogeny,coalescent-species-tree,tree-comparison,scientific-plotting} ~/.claude/skills/
```

Or install one skill into a single project.

```bash
mkdir -p .claude/skills
cp -r science-skills/single-gene-phylogeny .claude/skills/
```

Claude loads a skill automatically when a request matches it. You can also call one directly.

```text
> /single-gene-phylogeny build a tree from data/hsp90.fa
> /ortholog-screening check the orthologs in alignments/ with trees in gene_trees/ and clades in clades.txt
> /genewise-diagnostics profile the genes in alignments/ using the trees in gene_trees/
> /concatenation-phylogeny build a concatenated species tree from alignments/ with concordance factors
> /coalescent-species-tree run wASTRAL on gene_trees/ rooted on Species_X
> /tree-comparison which branches differ between concat.treefile and species_tree.tre?
> /scientific-plotting illustrate the cap surfaces and connect each spore in measurements.csv to its length-to-width ratio
> /scientific-plotting diagram the two RNA forms and plot pooled and per-plant inclusion from counts.csv
> /scientific-plotting show every gene in quartets.csv under its topology and alignment length at both 89 mm and 183 mm
> /scientific-plotting compare three compositions for the mechanism and its control using predictions.csv, then explain your choice
> /scientific-plotting apply the condition names, colors and measurement scales from style.json across these figures
> /scientific-plotting review Fig2.pdf and its caption at 89 mm for Nature and check the result against measurements.csv
> /scientific-plotting compare the revised Fig2.pdf, caption and alt text with the reviewed copies and explain changes beyond the requested relabeling
> /scientific-plotting test whether this anatomy panel helps readers recover the measurement without changing the data plot
> /scientific-plotting make a violin plot of growth rate by strain from results.csv
> /scientific-writing tighten the discussion section in draft.md
```

## What's inside

```text
science-skills/
├── scientific-writing/
│   └── SKILL.md                    # style rules, AI-tell blacklist, audit rubric
├── single-gene-phylogeny/
│   ├── SKILL.md                    # workflow, interpretation, methods text, citations
│   ├── references.bib              # BibTeX for MAFFT, ClipKIT, IQ-TREE, ModelFinder, UFBoot2
│   └── scripts/
│       └── single_gene_phylogeny.sh  # end-to-end pipeline with input checks + version log
├── ortholog-screening/
│   ├── SKILL.md                    # lines of evidence, decision rules, outputs, figure, citations
│   ├── references.bib              # BibTeX for PhyKIT, TreeShrink, TAPER, Siu-Ting et al., BH, ggpubfigs
│   └── scripts/
│       └── ortholog_screening.py     # PhyKIT tests + duplicate/length/clade checks, removal list, figure
├── genewise-diagnostics/
│   ├── SKILL.md                    # metrics, outputs, figure, interpretation, citations
│   ├── references.bib              # BibTeX for PhyKIT, ggpubfigs, and each metric's source
│   └── scripts/
│       └── genewise_diagnostics.py   # PhyKIT metrics, outlier flags, subsets, figure, citations
├── concatenation-phylogeny/
│   ├── SKILL.md                    # supermatrix workflow, concordance factors, flags, citations
│   ├── references.bib              # BibTeX for PhyKIT, IQ-TREE, ModelFinder, UFBoot2, gCF/sCF
│   └── scripts/
│       └── concatenation_phylogeny.py  # PhyKIT + IQ-TREE, gCF/sCFL, discordance tests, figure
├── coalescent-species-tree/
│   ├── SKILL.md                    # wASTRAL workflow, localPP, polytomy test, interpretation
│   ├── references.bib              # BibTeX for ASTER, wASTRAL, ASTRAL-III, local PP, polytomy test
│   └── scripts/
│       └── coalescent_species_tree.py  # ASTER runs, quartet tests, gene discordance, figure
├── tree-comparison/
│   ├── SKILL.md                    # branch classes, moving taxa, distances, interpretation
│   ├── references.bib              # BibTeX for PhyKIT, Robinson-Foulds, Kuhner-Felsenstein
│   └── scripts/
│       └── compare_trees.py          # branch-by-branch comparison, tanglegram figure
├── scientific-plotting/
│   ├── SKILL.md                    # figure design, interpretation and export
│   ├── agents/                     # display name and sample invocation for Codex
│   ├── requirements.txt            # Python renderer and proof checks
│   ├── references/                 # drawing, observations, journal profiles and evidence review
│   ├── scripts/                    # figure and manuscript builders, evidence checks and reader tests
│   ├── assets/                     # offline reader sheet and interactive proof gallery
│   ├── references.bib              # BibTeX for ggpubfigs, ggplot2, matplotlib, seaborn
│   └── templates/
│       ├── plates/                  # adaptive layouts, editable drawings and sample inputs
│       ├── leaf-series/             # six measured cases, linked supplement and proof checks
│       ├── bills/                   # Palmer measurements, illustration and journal layouts
│       ├── spores/                  # illustrated plate, drawing helpers and simulated CSV
│       ├── evidence_template.{R,py} # tissue samples, RNA forms and paired read counts
│       ├── rows_template.{R,py}     # sketches beside quantitative rows
│       └── plot_template.{R,py}     # distribution with individual observations
└── examples/
    ├── make_examples.sh            # regenerates the simulated examples and checks the installation
    ├── scientific-writing/         # before/after paragraph with an explanation of each edit
    ├── single-gene-phylogeny/      # input FASTA, alignment, trees, IQ-TREE report
    ├── ortholog-screening/         # 30 simulated genes with planted paralogs, contaminants, fragments
    ├── genewise-diagnostics/       # 20 simulated genes, metrics, flags, subsets, figure
    ├── phylogenomic-data/          # 50 genes simulated under the multispecies coalescent
    ├── concatenation-phylogeny/    # supermatrix tree, concordance factors, figure
    ├── coalescent-species-tree/    # wASTRAL tree, quartet support, polytomy tests, figure
    ├── tree-comparison/            # species tree vs a gene tree, and concatenation vs wASTRAL
    └── scientific-plotting/        # R and Python figures, editable SVGs and journal examples
```

## Requirements

Each skill only needs the tools for its own task.

| Skill | Software |
|---|---|
| scientific-writing | None |
| single-gene-phylogeny | [MAFFT](https://mafft.cbrc.jp/alignment/software/) ≥ 7, [ClipKIT](https://github.com/JLSteenwyk/ClipKIT) ≥ 2, [IQ-TREE](https://iqtree.github.io/) 2 or 3 (v1 is supported) |
| ortholog-screening | [PhyKIT](https://github.com/JLSteenwyk/PhyKIT) ≥ 2.9.3, 2.10.1 recommended (needs Python ≥ 3.12), Python with `pandas`, `matplotlib`, `biopython`, and `pypubfigs` |
| genewise-diagnostics | [PhyKIT](https://github.com/JLSteenwyk/PhyKIT) ≥ 2.9.3 (needs Python ≥ 3.12), Python with `pandas`, `matplotlib`, and `pypubfigs` |
| concatenation-phylogeny | [PhyKIT](https://github.com/JLSteenwyk/PhyKIT) ≥ 2.9.3 (needs Python ≥ 3.12), [IQ-TREE](https://iqtree.github.io/) ≥ 2.2 (3 recommended), Python with `matplotlib` and `pypubfigs` |
| coalescent-species-tree | [ASTER](https://github.com/chaoszhang/ASTER) (`wastral`, `astral4`), Python with `matplotlib` and `pypubfigs` |
| tree-comparison | [PhyKIT](https://github.com/JLSteenwyk/PhyKIT) ≥ 2.9.3 (needs Python ≥ 3.12), Python with `matplotlib` and `pypubfigs` |
| scientific-plotting | R with `ggplot2`, `ggpubfigs` and a clipping-capable device for the spore insets, or Python ≥ 3.12 with the [renderer dependencies](scientific-plotting/requirements.txt). The atlas and R bridge use the Python renderer. |

```bash
# phylogenetics
conda install -c bioconda mafft clipkit iqtree aster
# ortholog screening and gene-wise diagnostics
pip install -U "phykit>=2.10.1" pypubfigs pandas matplotlib biopython
# plotting and proof checks, from the root of the repository with Python 3.12 or newer
python -m pip install -r scientific-plotting/requirements.txt
```
```r
# plotting (R)
install.packages(c("ggplot2", "devtools"))
devtools::install_github("JLSteenwyk/ggpubfigs")
```

## Design principles

- **Cite everything.** Each analysis skill ships a `references.bib` file, and every entry was checked against its DOI record. Version-specific references (e.g., IQ-TREE 1, 2, or 3) are chosen from the software that was actually run.
- **Record provenance.** Pipelines log software versions and key parameters so the methods section can be written from facts, not memory.
- **Make figures accessible by default.** Every plot uses colorblind-friendly palettes, and color is never the only cue.
- **Use one voice.** Generated text follows the same writing rules whether it is a methods paragraph, a figure legend, or a discussion.

## Citing

If these skills help your work, cite the underlying tools. Each `SKILL.md` lists the exact references to use. Figures made with the plotting skill should cite the following paper.

> Steenwyk JL, Rokas A. 2021. ggpubfigs: colorblind-friendly color palettes and ggplot2 graphic system extensions for publication-quality scientific figures. *Microbiology Resource Announcements* 10(44):e00871-21. https://doi.org/10.1128/MRA.00871-21

## Contributing

New skills are welcome. A good skill does one scientific task end to end, states its defaults explicitly, includes tested scripts or templates, and lists every citation needed to publish with it. Open an issue or pull request with your proposal.
