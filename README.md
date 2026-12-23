# checkREP

![checkREP compares UiO-66 sample assignments in the article text and Table 1](docs/cover.svg)

Check whether a chemical comparison follows from the records supplied with a paper. checkREP flags missing observations and conflicting sample assignments, writes a separate release and recalculates the comparison. Original files stay unchanged.

## Quick start

Download the [source ZIP](https://github.com/zzhenglab/checkREP/archive/refs/heads/main.zip) or clone the repository. Open a terminal in the extracted folder. With Python 3.11 or later, the following commands work offline without installing packages.

```sh
python scripts/porosity.py
python scripts/paired.py
python scripts/examples.py
```

| Command | What it checks |
| --- | --- |
| `scripts/porosity.py` | Compare pore volumes in the [UiO-66 study](demo/UiO66/SOURCE.md). Two sample assignments differ between the text and Table 1. The preferred derivative by pore volume per BET area depends on the assignment. |
| `scripts/paired.py` | Recalculate procedural, numerical and inferential support from [individual assessments](data/assessments.csv), pairing by DOI. |
| `scripts/examples.py` | Calculate a partition coefficient prediction error and a stereochemical barrier difference from [source values](demo/paired/SOURCE.md). |

## Installation and verification

Use a fresh Python environment. The checker needs only lxml and a CPU. Run the commands below once the environment is active.

```sh
python -m pip install -r requirements.txt
python tests/verify.py
python scripts/oxidation.py --out oxidation
```

Open `oxidation/comparison.json` and `oxidation/release.xml`. The missing record changes the selected entry from 4 to 6 and the estimated major yield from 49.14% to 74.49%. This replays a saved request against a preserved original. Withholding that original or changing the neighbouring record blocks recovery.

The offline tests also recompute the controlled comparison from archived scores. [Design and endpoints](docs/design.md) describes what was deliberately removed and how much evidence was returned. New model calls are optional.

Tested on Windows x64 with Python 3.11.9 and lxml 6.2.1. Creating an environment and installing the dependency took about 8 seconds on the test machine. Allow a few seconds for the offline checks. No GPU is required.

## Independent reproduction with an agent

Select one of the [305 research questions](data/questions.csv). Give the question and its source records to an agent that can read the inputs and execute code. Ask it to report the calculation, the underlying observations and the chemical conclusion.

The following commands prepare two example tasks locally. Each prints the instructions, question, DOI and records for a separate agent session. No API key is required.

```sh
python scripts/trial.py M10087
python scripts/trial.py R30075
```

For other questions, supply the relevant records with `--file`. See [input requirements and optional API execution](docs/design.md#independent-agent-calculations).

## Consistency between the article and supplementary information

Run `python scripts/crosscheck.py` from this folder. It compares two DIAD oxidation conditions across [the article and SI](demo/Lam/SOURCE.md) using a [four-row transcription](demo/Lam/comparison.csv). At −35 °C both report 78% yield and 91% ee. At +10 °C the pairs differ. Neither comparison establishes a common batch. The CSV describes the two sources, not an independent measurement. This worked example does not add a study to the benchmark.

## Agent-assisted manuscript assessment

Give a file-capable agent this instruction and attach the manuscript, SI and supporting tables.

> Use https://github.com/zzhenglab/checkREP and follow SKILL.md. Cross-check the main text, SI and data for chemical consistency. Trace each sample, condition, unit and reported value to its source. Run the calculation and identify any missing record or conflicting assignment that could change the chemical choice. Preserve the originals and provide the report.

The agent prepares one declared table at a time. The Python checker accepts that table and its scope. It cannot certify a whole paper, establish experimental provenance from numbers alone or execute authors’ programs.

## Verification before and after record recovery

From the same folder, compare an incomplete table with a release supported by an original record.

```sh
python scripts/presubmit.py demo/Missing --out initial
python scripts/presubmit.py demo/Missing --protected demo/Protected/article.xml --out verified
```

Open initial/report.html and verified/report.html. The first run deliberately returns exit code 2. One measurement from [Table 3 of the Congo red adsorption study](demo/Missing/SOURCE.md) was removed for this demonstration. Only the second run can retrieve the original value of 32.63% and refit the response surface. The reported and recalculated predictions remain separate.

## Verification of a user-supplied comparison

Copy a suitable example into a new directory. Replace the example article.xml and scope.json with your own records. Follow [the input guide](SKILL.md). Run `python scripts/presubmit.py my_paper --out audit`. Choose a new output directory for every run.

For verification against an independent CSV, run `python scripts/presubmit.py demo/Molecules --map demo/molecule_map.json --out linked`. The illustrative data are synthetic. Match by sample identifier, even if row order differs. A discrepancy with the source blocks a supported release.

Read report.html for alerts and report.json for calculation details. Exit codes 0, 1 and 2 indicate a completed calculation, unsupported input and an unresolved check, respectively. A completed calculation can still have scientific limitations. The default run is offline and requires no API key. The agent guide and CSV cross-check are deployment aids and were not evaluated as interventions in the paper.

## Reproduction of published calculations

Run `python tests/verify.py` to check all three examples and the benchmark counts offline. The omissions were introduced in copies for these tests.

| Study | Check | Expected result |
| --- | --- | --- |
| [Congo red adsorption](https://doi.org/10.1038/s41598-026-50411-7) | Retrieve a missing measurement and refit the response surface | 32.63% restored from [Table 3](demo/Missing/SOURCE.md) |
| [Asymmetric oxidation](https://doi.org/10.1021/jacs.4c13919) | Replay the archived request for entry 6 | Estimated major yield changes from 49.14% to 74.49% in [Table 1](demo/Lam/SOURCE.md) |
| [UiO-66 derivatives](https://doi.org/10.1039/d5ra02802g) | Compare two sample assignments | The order depends on which assignment is used. [Source terms](demo/UiO66/SOURCE.md) restrict reuse of this excerpt to non-commercial purposes. |

```sh
python scripts/presubmit.py demo/UiO66 --out porous
```

## Study data

[GitHub resources for the 314 selected papers](docs/repositories.md) · [Paper list](data/selected.csv) · [Repository links](data/repositories.csv)

Of 314 papers assigned to paired evaluation, 126 cited 179 distinct GitHub projects outside their reference lists. The index separates study materials from previously published tools and datasets. Among the 305 papers with complete assessments, 123 cited a GitHub project.

[Design and endpoints](docs/design.md) · [10,797 screened DOIs](data/screening.csv) · [5,084 eligible DOIs](data/eligible.csv) · [180 controlled challenges](data/main.csv) · [Recalculate validation](docs/design.md#recalculate-validation)

For the held-out [rerun](data/holdout_rerun.csv), only the aggregate result (26/48) is available. The [article-level inputs](data/holdout_inputs.jsonl) cover the original run (23/48). See [validation methods](docs/design.md#recalculate-validation) for the scoring procedure.

Screening a paper does not imply that an agent attempted to reproduce it.

## License and copyright

The original checkREP software is available under the [MIT License](LICENSE). This license does not cover article text, figures, datasets or other third-party materials. See the source notices in each example for attribution and reuse terms.
