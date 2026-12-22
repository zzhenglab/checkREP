# checkREP

Check whether a reader can recover a chemical comparison from the evidence supplied with a paper. The local checker reports missing records, inconsistent assignments and unsupported calculations. It writes a separate release and rechecks the resulting table. Original files stay unchanged.

## Use an agent

Give a file-capable agent this instruction and attach the manuscript, SI and supporting tables.

> Use https://github.com/zzhenglab/checkREP and follow SKILL.md. Check the central chemical comparison against the supplied evidence. Trace each value to its source, run the calculation, and tell me which missing record or conflicting assignment could change the choice. Preserve the originals and provide the report.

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
