<p align="center">
  <img src="assets/banner.svg" alt="science-skills: Claude Code skills for reproducible, well-cited science" width="100%">
</p>

<p align="center">
  <a href="#skills"><img alt="Skills" src="https://img.shields.io/badge/skills-5-0072B2?style=flat-square"></a>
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
| 📊 | [**scientific-plotting**](scientific-plotting/SKILL.md) | Builds publication-quality figures with colorblind-friendly palettes and themes from [**ggpubfigs**](https://github.com/JLSteenwyk/ggpubfigs) in R or [**pypubfigs**](https://github.com/JLSteenwyk/pypubfigs) in Python, exported at journal dimensions. | [R + Python figures](examples/scientific-plotting/) |

The skills are designed to work together. Gene trees built with `single-gene-phylogeny` feed straight into `ortholog-screening`, and the cleaned alignments go on to `genewise-diagnostics`. Methods paragraphs follow the house style of `scientific-writing`, and every figure follows the rules of `scientific-plotting`.

## Gallery

Every example below was produced by the skills themselves from simulated data with fixed seeds. The inputs and full outputs are in [`examples/`](examples/).

**genewise-diagnostics.** This is the summary figure for 20 simulated genes. Two problems were planted: a long branch in gene07 and saturation in gene13. Both were recovered, and they are the only genes flagged by three or more metrics (panel C). [Full example →](examples/genewise-diagnostics/)

<p align="center">
  <img src="examples/genewise-diagnostics/output/genewise_diagnostics.png" alt="Gene-wise diagnostics: metric distributions, metric correlations, and the most-flagged genes" width="88%">
</p>

**ortholog-screening.** Thirty simulated genes with planted problems: a contaminant in three genes, a hidden paralog, a duplicated taxon, a fragment, and a non-homologous segment. The removal list holds exactly the contaminant, paralog, and duplicate sequences. The fragment is left for review, and the segment is masked. [Full example →](examples/ortholog-screening/)

<p align="center">
  <img src="examples/ortholog-screening/output/ortholog_screening.png" alt="Ortholog screening: flagged sequences by gene and taxon, flags per taxon, and terminal branch length ratios" width="88%">
</p>

**scientific-plotting.** The same figure from the R template (ggplot2 + ggpubfigs) and the Python template (matplotlib + pypubfigs), both using the colorblind-friendly `ito_seven` palette. [Full example →](examples/scientific-plotting/)

<p align="center">
  <img src="examples/scientific-plotting/figure_r.png" alt="R template figure" width="42%">
  &nbsp;
  <img src="examples/scientific-plotting/figure_python.png" alt="Python template figure" width="42%">
</p>

**single-gene-phylogeny.** Twelve unaligned sequences go in. The skill returns the trimmed alignment, an IQ-TREE tree with ultrafast bootstrap support that recovers the simulated topology, the best-fit model (Q.PFAM+G4), and a methods paragraph with every citation. [Full example →](examples/single-gene-phylogeny/)

**scientific-writing.** A draft paragraph full of AI-style filler is rewritten into precise scientific prose. A table explains each change, and the self-audit score rises from 13 to 43 out of 50. [Full example →](examples/scientific-writing/)

### Check your installation

```bash
examples/make_examples.sh    # regenerates every example; takes ~7 minutes on 8 threads
```

If the script finishes, every skill works on your machine. Set `PHYKIT=/path/to/phykit` if PhyKIT ≥ 2.9.3 lives in a separate Python 3.12 environment, or set `SKIP_R=1` to skip the R figure.

## Quick start

```bash
git clone https://github.com/JLSteenwyk/science-skills.git
mkdir -p ~/.claude/skills
cp -r science-skills/{scientific-writing,single-gene-phylogeny,ortholog-screening,genewise-diagnostics,scientific-plotting} ~/.claude/skills/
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
├── scientific-plotting/
│   ├── SKILL.md                    # palette chooser, themes, design + export rules
│   ├── references.bib              # BibTeX for ggpubfigs, ggplot2, matplotlib, seaborn
│   └── templates/
│       ├── plot_template.R         # ggplot2 + ggpubfigs starter
│       └── plot_template.py        # matplotlib/seaborn + pypubfigs starter
└── examples/
    ├── make_examples.sh            # regenerates all examples; doubles as an install check
    ├── scientific-writing/         # before/after paragraph with an explanation of each edit
    ├── single-gene-phylogeny/      # input FASTA, alignment, trees, IQ-TREE report
    ├── ortholog-screening/         # 30 simulated genes with planted paralogs, contaminants, fragments
    ├── genewise-diagnostics/       # 20 simulated genes, metrics, flags, subsets, figure
    └── scientific-plotting/        # R and Python template figures (PNG + PDF)
```

## Requirements

Each skill only needs the tools for its own task.

| Skill | Software |
|---|---|
| scientific-writing | None |
| single-gene-phylogeny | [MAFFT](https://mafft.cbrc.jp/alignment/software/) ≥ 7, [ClipKIT](https://github.com/JLSteenwyk/ClipKIT) ≥ 2, [IQ-TREE](https://iqtree.github.io/) 2 or 3 (v1 is supported) |
| ortholog-screening | [PhyKIT](https://github.com/JLSteenwyk/PhyKIT) ≥ 2.9.3, 2.10.1 recommended (needs Python ≥ 3.12), Python with `pandas`, `matplotlib`, `biopython`, and `pypubfigs` |
| genewise-diagnostics | [PhyKIT](https://github.com/JLSteenwyk/PhyKIT) ≥ 2.9.3 (needs Python ≥ 3.12), Python with `pandas`, `matplotlib`, and `pypubfigs` |
| scientific-plotting | R with `ggplot2` and `ggpubfigs`, or Python with `matplotlib`, `seaborn`, and `pypubfigs` |

```bash
# phylogenetics
conda install -c bioconda mafft clipkit iqtree
# ortholog screening and gene-wise diagnostics
pip install -U "phykit>=2.10.1" pypubfigs pandas matplotlib biopython
# plotting (Python)
pip install pypubfigs matplotlib seaborn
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
