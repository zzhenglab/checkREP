# checkREP

![checkREP, cross-checks the main text, supporting information and data](docs/cover.svg)

Check whether a reader can recover a chemical comparison from the evidence supplied with a paper. The local checker reports missing records, inconsistent assignments and unsupported calculations. It writes a separate release and rechecks the resulting table. Original files stay unchanged.

## Try the cover example

Run `python crosscheck.py` from this folder. It compares two DIAD oxidation conditions across [the article and SI](demo/Lam/SOURCE.md) using a [four-row transcription](demo/Lam/comparison.csv). At −35 °C both report 78% yield and 91% ee. At +10 °C the pairs differ. Neither comparison establishes a common batch. The CSV describes the two sources, not an independent measurement. This worked example does not add a study to the benchmark.

## Use an agent

Give a file-capable agent this instruction and attach the manuscript, SI and supporting tables.

> Use https://github.com/zzhenglab/checkREP and follow SKILL.md. Cross-check the main text, SI and data for chemical consistency. Match each sample, condition, unit and reported value to its source. Trace each value to its source, run the calculation, and tell me which missing record or conflicting assignment could change the choice. Preserve the originals and provide the report.

The agent prepares one declared table at a time. The Python checker accepts that table and its scope. It cannot certify a whole paper, establish experimental provenance from numbers alone or execute authors’ programs.

## Run a two-step example

With Python 3.11 or later, run these commands from a terminal.

```sh
git clone https://github.com/zzhenglab/checkREP.git
cd checkREP
python -m pip install -r requirements.txt
python presubmit.py demo/Missing --out initial
python presubmit.py demo/Missing --protected demo/Protected/article.xml --out verified
```

Open initial/report.html and verified/report.html. The first run deliberately returns exit code 2. One measurement from [Table 3 of the Congo red adsorption study](demo/Missing/SOURCE.md) was removed for this demonstration. Only the second run can retrieve the original value of 32.63% and refit the response surface. The reported and recalculated predictions remain separate.

## Check your own comparison

Copy a suitable example into a new directory. Replace the example article.xml and scope.json with your own records. Follow [the input guide](SKILL.md). Run `python presubmit.py my_paper --out audit`. Choose a new output directory for every run.

For a check against an independent CSV, try `python presubmit.py demo/Molecules --map demo/molecule_map.json --out linked`. The illustrative data are synthetic. Match by sample identifier, even if row order differs. A discrepancy with the source blocks a supported release.

Read report.html for alerts and report.json for calculation details. Exit codes 0, 1 and 2 indicate a completed calculation, unsupported input and an unresolved check, respectively. A completed calculation can still have scientific limitations. The default run is offline and requires no API key. The agent guide and CSV cross-check are deployment aids and were not evaluated as interventions in the paper.

## Reproduce three published-table examples

Run `python tests/verify.py` to check all three examples and the benchmark counts offline. The omissions were introduced in copies for these tests.

| Study | Check | Expected result |
| --- | --- | --- |
| [Congo red adsorption](https://doi.org/10.1038/s41598-026-50411-7) | Retrieve a missing measurement and refit the response surface | 32.63% restored from [Table 3](demo/Missing/SOURCE.md) |
| [Asymmetric oxidation](https://doi.org/10.1021/jacs.4c13919) | Replay the archived request for entry 6 | Estimated major yield changes from 49.14% to 74.49% in [Table 1](demo/Lam/SOURCE.md) |
| [UiO-66 derivatives](https://doi.org/10.1039/d5ra02802g) | Compare two sample assignments | The order depends on which assignment is used. [Source terms](demo/UiO66/SOURCE.md) restrict reuse of this excerpt to non-commercial purposes. |

```sh
python oxidation.py --out oxidation
python presubmit.py demo/UiO66 --out porous
```

## Study data

[GitHub resources for the 314 selected papers](docs/repositories.md) · [Paper list](data/selected.csv) · [Repository links](data/repositories.csv)

Of 314 papers assigned to paired evaluation, 126 cited 179 distinct GitHub projects outside their reference lists. The index separates study materials from previously published tools and datasets. Among the 305 papers with complete assessments, 123 cited a GitHub project.

[Design and endpoints](docs/design.md) · [10,797 screened DOIs](data/screening.csv) · [5,084 eligible DOIs](data/eligible.csv) · [180 controlled challenges](data/main.csv) · [48 held-out studies](data/holdout.csv)

The tests aggregate archived outcomes. Screening a paper does not imply that an agent attempted to reproduce it. Each demonstration retains its source and reuse terms.
