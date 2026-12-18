# Illustrated figures you can rebuild

Pick a question, open a proof and follow one observation. Every example on this page is simulated or schematic. For real observations, see [three studies on one page](../three-studies/), the [six-species leaf study](../leaves/), [interactive iris example](../iris/), [Darwin maize pairs](../benchmark/botany/) and [Palmer penguin study](../journals/).

**[Download all 22 editable atlas projects](https://github.com/JLSteenwyk/science-skills/raw/refs/heads/main/examples/scientific-plotting/atlas/editable-projects.zip)** · [View the archive in this checkout](editable-projects.zip)

The ZIP contains 11 practice layouts at 89 and 183 mm. Unzip it, pick a folder and open `START-HERE.txt`. The real-data studies and the alternative protein example below have their own inputs.

**[First proof and input formats](../../../scientific-plotting/references/figure-starters.md)** · **[Editable drawings](../../../scientific-plotting/references/drawing-components.md)** · **[Shared manuscript styles](../../../scientific-plotting/references/manuscripts.md)** · **[Compare designs](../../../scientific-plotting/references/art-direction.md)**

![Leaf development beside four simulated trajectories. Only three plants have day-five measurements and one plant declines after day seven.](proofs/time-183.png)

**Try it.** Plant L2 has no measurement at day 5. Find the corresponding break and the count of three below the median. Then find L3. Its late decline is easy to miss in the rising median. The stage drawings are schematic. Compare the [183 mm PDF](proofs/time-183.pdf) with the [89 mm PDF](proofs/time-89.pdf). The smaller placement retains the same type and data, with the individual traces below the median.

## Start with one proof

From the root of a checkout, use Python 3.12 or newer. The figure script works with a new output directory each time.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r scientific-plotting/requirements.txt
python scientific-plotting/scripts/figures.py time --journal nature --width-mm 89 --out first-proof
```

Open `first-proof/figure.pdf`. Compare `times.csv` and `gaps.csv` against the [input](../../../scientific-plotting/templates/plates/inputs/time.csv). Edit a copy of the [settings](../../../scientific-plotting/templates/plates/inputs/time.json) to work on your own study. Use `--data` and `--settings` together. The [R interface](../../../scientific-plotting/scripts/figures.R) can send an R data frame or a table path to the same renderer.

The prebuilt figures can be opened directly. To regenerate the atlas, keep the repository’s [50 source trees](../../phylogenomic-data/gene_trees/) and [partition definitions](../../concatenation-phylogeny/output/partitions.nex) in place. The atlas checks each split against path lengths in the source tree and each alignment length against the partition file. A single example built with `figures.py` needs only the installed skill.

For the interactive gallery, run `python examples/scientific-plotting/atlas/render.py my-atlas` and open `my-atlas/index.html`. The offline page includes both widths, downloadable proof files and a searchable record key. Try `gene26` and change the width. The selection follows the same record. Check printed dimensions in the actual PDF.

Choose **Download editable project** for the current layout and width or **Get all editable projects** for one ZIP. Each folder starts with `START-HERE.txt`, an example request for a coding assistant and a `paper.json` recipe. The data examples include the normalized CSV and settings. The calibration file travels with the spatial example. The drawing library includes an editable SVG and its landmarks. Open a copy of the project with the skill available. A starting request is

> Rebuild this example from paper.json. Show me how to trace one exception from the table to the PDF, then explain which columns, measurement assumptions and labels I need to change to adapt it to my study.

The simulated records, the manuscript recipe and the displayed version must stay consistent. Keep the example intact and work on a copy. Use [Replace the example](../../../scientific-plotting/references/figure-starters.md#replace-the-example) before drawing study conclusions.

## Build the offline starter kit

From a Git checkout with [the renderer dependencies](../../../scientific-plotting/requirements.txt) installed, run

```sh
python examples/scientific-plotting/atlas/package_studio.py Scientific-plotting-starter-kit.zip
```

Unzip the archive and open `Scientific-plotting/Start-here.html`. The kit includes the gallery, a three-figure manuscript, a composition comparison, the simulation sources, the scientific-plotting skill and the benchmark cases. The HTML previews work without a server. Rendering new figures requires the Python dependencies. Use a new filename on each build.

The builder uses the current committed versions of `scientific-plotting`, `examples/scientific-plotting`, the 50 gene trees and the partition file. It omits uncommitted edits and local study directories. Inspect the contents of a modified fork before distributing it. The builder checks the downloadable projects, manuscript files and source keys before creating the ZIP. It also verifies the iris and leaf figures linked from the start page.

## Six figure families

| Question | Working examples | Editable inputs |
|---|---|---|
| Which trees or taxa agree? | [50 gene trees](proofs/quartet-183.pdf) · [Tip-aligned traits](proofs/traits-183.pdf) | [Quartets](../../../scientific-plotting/templates/plates/inputs/quartet.csv) · [Traits](../../../scientific-plotting/templates/plates/inputs/traits.csv) |
| Where do structural changes and measurements coincide? | [Directional blocks and signal](proofs/genome-183.pdf) · [Protein domains](#one-locus-two-coordinate-systems) | [Genomic tracks](../../../scientific-plotting/templates/plates/inputs/genome.csv) · [Alternate domain example](../../../scientific-plotting/templates/plates/inputs/protein.csv) |
| What changed within an independent unit? | [Nested measurements and changes](proofs/paired-89.pdf) | [Paired observations](../../../scientific-plotting/templates/plates/inputs/paired.csv) |
| Which observations distinguish two models? | [Proposed states and individual outcomes](#which-model-fits-the-control) | [Predictions and data](../../../scientific-plotting/templates/plates/inputs/mechanism.csv) |
| Which image regions contributed to the measurements? | [Calibrated field, crop and regions](proofs/spatial-89.pdf) | [Pixel centers](../../../scientific-plotting/templates/plates/inputs/spatial.csv) · [Calibration](../../../scientific-plotting/templates/plates/inputs/spatial.json) |
| What does the summary hide over time? | [Stages, medians and individual trajectories](proofs/time-183.pdf) | [Timed observations](../../../scientific-plotting/templates/plates/inputs/time.csv) |

### Which model fits the control?

![Three receptor sketches align with individual responses. Two predictions coincide in the first two rows. In the capped row, seven responses lie between 8 and 32 percent, closer to 10 than 80.](proofs/mechanism-integrated-183.png)

**Simulated example.** With no ligand or an open site, the models agree. The capped site separates them. The seven observations average 16.86%, closer to the docking prediction of 10% than to the exposure prediction of 80%. Record S24 is missing. Agreement with a prediction alone cannot establish occupancy or mechanism.

[183 mm PDF](proofs/mechanism-integrated-183.pdf) · [89 mm PDF](proofs/mechanism-integrated-89.pdf) · [Editable SVG](proofs/mechanism-integrated-183.svg) · [Data](../../../scientific-plotting/templates/plates/inputs/mechanism.csv) · [Settings](../../../scientific-plotting/templates/plates/inputs/mechanism.json) · [Caption](proofs/mechanism-integrated-183.caption.txt) · [Alt text](proofs/mechanism-integrated-183.alt.txt)

```sh
python scientific-plotting/scripts/figures.py mechanism --design integrated \
  --journal nature --width-mm 183 --out receptor-example
```

### One locus, two coordinate systems

![Form A contains exon 2 where signal peaks at position 460. Form B omits this exon. Signal at 639 is unmeasured. Two protein isoforms below have domain tracks on an amino-acid scale.](proofs/protein-183.png)

**Simulated example.** Follow the gold interval from exon 2 down to the peak at 460 bp. The signal there is 18 arbitrary units. The next measurement at 520 is at the **excluded** end of the interval `[430, 520)`. At 639, **NA** means unmeasured. Isoform X contains T2 and isoform Y lacks it. The protein rulers use amino acids. The example supplies no mapping from exon 2 to T2.

[183 mm PDF](proofs/protein-183.pdf) · [Editable SVG](proofs/protein-183.svg) · [Data](../../../scientific-plotting/templates/plates/inputs/protein.csv) · [Settings](../../../scientific-plotting/templates/plates/inputs/protein.json) · [Caption](proofs/protein-183.caption.txt) · [Alt text](proofs/protein-183.alt.txt)

```sh
P=scientific-plotting/templates/plates/inputs
python scientific-plotting/scripts/figures.py genome \
  --data "$P/protein.csv" --settings "$P/protein.json" \
  --journal nature --width-mm 183 --out protein-example
```

### One tree, two placements

![Fifty labeled trees under three alternative splits, grouped by alignment length.](proofs/quartet-183.png)

Gene 26 has 250 sites and supports the split IJ|KL in the simulated input. At full width the three splits head the columns. In the [single-column drawing](proofs/quartet-89.pdf) they head the rows. The 21, 15 and 14 counts describe the supplied gene trees. They are not probabilities of a species relationship. [Independent PDF reading](read_quartets.py) obtains the partitions and splits directly from simulation files, recovers the taxon pairs from the diagrams and checks every gene against its plotted row and column.

### Anatomy, data and uncertainty

| Paired study | Spatial study |
|---|---|
| ![Eight plants with individual values. Seven contribute to the paired change.](proofs/paired-89.png) | ![Synthetic field with six outlined regions, a calibrated crop and mean values.](proofs/spatial-89.png) |
| Plant P7 has one observed condition. The mean change of +2.81 mm gives every complete plant equal weight. | The two scale bars have the same printed length and represent different distances. R3 has the highest mean intensity. |

For the spatial example, the field is a deterministic numerical test target. The exported pixels, ROI means and scale bars are independently checked. Retain actual acquisition files and imaging metadata for real studies.

### Choose a reading order

| [Mechanism first](proofs/mechanism-mechanism-89.pdf) | [Measurements first](proofs/mechanism-evidence-89.pdf) | [Integrated](proofs/mechanism-integrated-89.pdf) |
|---|---|---|
| ![Receptor drawings sit above corresponding groups of observations.](proofs/mechanism-mechanism-89.png) | ![Individual outcomes and rival predictions precede the drawing key.](proofs/mechanism-evidence-89.png) | ![Each state and its measurements share a row.](proofs/mechanism-integrated-89.png) |

The example asks which condition separates the predictions. Both models predict the same response in the first two states. They differ by 70 percentage points in the capped state. The integrated view keeps the capped receptor, 7/8 count and predictions in one row. For a different question, such as explaining the proposed binding arrangements, another composition may work better. [Read the design decision](../../../scientific-plotting/references/art-direction.md) or create an independent reading exercise.

```sh
python scientific-plotting/scripts/compose.py --journal nature --width-mm 89 --readers --out design-review
```

### Reuse landmarks

![Cell and organelle, surface binding, developing leaves, gills and pores, chromosome and domain views, and topology alternatives.](proofs/library-183.png)

[Editable SVG](proofs/library-183.svg) · [Print PDF](proofs/library-183.pdf) · [Drawing functions](../../../scientific-plotting/templates/plates/art.py) · [Leaf measurement SVG](proofs/blade.svg) · [Runnable landmark example](../../../scientific-plotting/templates/plates/landmarks.py)

An illustration can define a measured chord, explain a state or identify a location. Keep the landmarks that contribute to the interpretation. For a different organism, redraw the distinguishing anatomy from appropriate references.

## Make a consistent set

```sh
python scientific-plotting/scripts/paper.py init study
python scientific-plotting/scripts/paper.py build study/paper.json --out review
python scientific-plotting/scripts/paper.py audit review --project study/paper.json
```

The starter coordinates names and measurement ranges across three examples. The manuscript reviewer reads associated files from the proof folder. Keep that folder together. For private studies, check disclosure and permissions before sharing any records or provenance.

## Run the checks

```sh
A=examples/scientific-plotting/atlas
python "$A/test_density.py"
Rscript "$A/test_density.R"
python "$A/test_native.py"
python "$A/test_atlas.py"
python "$A/render.py" print-check --all-profiles
python "$A/check_projects.py" print-check
```

The full run covers 11 layouts at 11 placements, including two general widths. These templates cover widths from 85 to 195 mm within the specified profile. Science’s narrower 57 mm placement needs a custom design. Cell dimensions are provisional. The build also runs [independent checks](read_proofs.py) at 89 and 183 mm. To check fallback type, use `--font "DejaVu Sans"` with a new output directory. Native R packing requires ggplot2 and ggpubfigs. Both packing tests check 800 seeded examples and a separate exact-tie case. The native R export test also checks seven rendered cases, including a dense input and repeated exact ties. R’s PDF device rounds page dimensions to whole points. Use the recorded placement instead of assuming exact decimal millimetres.

The project check extracts the 22 individual downloads, compares them with the combined archive, rebuilds every project on the same system and checks the marks, caption, accessible text and rendered PDF pixels. Use the default font for this comparison.

A clean build does not establish biological accuracy, reader comprehension, artwork permission or journal acceptance. See [independent evaluation](../../../scientific-plotting/references/independent-evaluation.md) and [journal checks](../../../scientific-plotting/references/journals.md). The figures use [ggpubfigs and pypubfigs](https://doi.org/10.1128/MRA.00871-21). The template code, reference drawings and tests were developed with OpenAI Codex assistance. See the [citations](../../../scientific-plotting/references.bib) and record the actual tools and contributions for a study.
