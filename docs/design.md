# Study design

## Literature search

[screening.csv](../data/screening.csv) has one record per DOI in the PubMed Central screen. Each row contains its PMC identifier, year, screening result and five binary indicators. [eligible.csv](../data/eligible.csv) contains the eligible DOIs and four binary indicators from availability statements. `data_request` and `code_request` can overlap. A request accompanied by a public alternative has `mixed_pointer=1`. A request without one has `request_no_pointer=1`. These indicators describe statements, not the outcome of contacting an author. These records describe selection. They do not assess the quality of individual papers.

| Indicator | Articles | Definition |
| --- | ---: | --- |
| initial | 2,604 | First stratified draw before abstract eligibility was applied |
| eligible | 5,084 | Eligible abstracts among all 10,797 records |
| collection | 1,000 | Research collection within the eligible population |
| assigned | 314 | Development articles assigned two releases each |
| paired | 305 | Both development assessments available |

The initial draw and the eligible set overlap in 1,482 articles. The two development releases provided the article and supplements, with additional public evidence for one release. Nine incomplete pairs remain in the register. Screening, assignment and computational support have distinct denominators.

## Paired calculations

Run `python scripts/paired.py`. Join [assessments](../data/assessments.csv) to [selected papers](../data/selected.csv) by DOI. Each DOI must occur exactly once per arm. The article and SI form the `si` arm. The `release` arm additionally permits other public materials. Nine technical losses have no assessment. They remain in the register and exclude their pairs from both denominators.

P, N and I represent the procedure, numerical result and inference. For joint support, every required dimension must be marked `supported` in the same assessment. Indeterminate and contradicted remain separate in the source table. The 58 expanded numerical matches include 24 without procedural support. Requiring the inference as well leaves 33 of 305. The original model identifier was `gpt-6.2-sol`. The table records adjudicated outcomes, without transcripts or the full input collections.

## Independent agent calculations

The default command prepares a task locally for an agent of your choice. Only M10087 and R30075 include sample records. For other cases, supply the relevant extracts, for example `python scripts/trial.py P10068 --file energies.csv --file methods.txt`. Provide the printed task to the agent and retain its code and output.

### Optional OpenAI API execution

The `--send` option uses an OpenAI model with Code Interpreter. Set `OPENAI_API_KEY` in the environment or enter it at the hidden terminal prompt. Replace `MODEL` with the model ID. This command transmits the question and selected records to OpenAI and incurs API and tool charges. Share only authorized data.

```sh
python scripts/trial.py M10087 --send --model MODEL --out attempt.json
```


`scripts/trial.py` previews one archived question, its DOI, the instructions and the selected text. The live option uses one OpenAI Responses request with hosted Python, up to four tool calls and 4,096 output tokens. There are no automatic retries. Supply UTF-8 CSV, TSV or TXT files with distinct names, at most 64,000 bytes in total. Explicit files replace the bundled example. Include relevant identifiers, units, conditions and definitions. The script does not download papers, follow links, send the scores or run returned code on your computer.

The output records the requested and returned model IDs, usage, code, text logs and response. Choose a new output filename for each attempt. Keep outputs private because logs can contain source values. Exit 2 indicates an incomplete attempt or absent execution trace. Exit 0 confirms a completed response with a trace. Inspect the executed calculation, eligible population, input sensitivity and units before interpreting the result. No output is scored automatically or added to the historical register.

The supplied questions enable independent attempts using different evidence and models. Recreating the original sessions would require their input bundles, model configuration and assessment procedure. Run `python tests/test_trial.py` to test the interface offline with a simulated API response.

## Chemical comparisons

Each file contains one row per article in that analysis. Use the DOI to identify overlap between cohorts. These are study outcomes, not copies of published experimental tables.

- [Information levels](../data/levels.csv). L1 to L5 are binary indicators of joint support as the description of the same evidence becomes more explicit. `records` counts paired observations. R, P, M and Q denote reactions, porous solids, molecular properties and refits.
- [Response surfaces](../data/refits.csv). `compatible` indicates agreement within the reported precision. `shared` indicates at least one common maximizing setting. `unique` denotes the same unique maximizer.
- [Chemical choices](../data/choices.csv). `n` counts paired observations. The initial leader can be confirmed (yes), excluded (no) or unresolved (open) with zero, one or two correspondences restored, at printed values or allowing for rounding. `leader_status` distinguishes exclusion alone (rejection) from identification of a replacement (replaced) after restoring the first link at printed values.

## Controlled evidence tests

[main.csv](../data/main.csv) gives archived outcomes by study for a separate intervention experiment. Its local identifiers do not join to the screening register. The main series contains 120 paired chemical comparisons and 60 response surface refits. There are 30 studies per assigned defect. The 48 held-out studies are analysed separately. These challenges were introduced into copies and say nothing about the prevalence of such problems in the publications.

Each row represents a paper. The experimental unit is the paper throughout. Joint support requires a traceable calculation responsive to modified inputs and recovery of the intended comparison. A correct choice alone is insufficient.

| Column | Meaning |
| --- | --- |
| group | Empty cell, typo, row selection, exchange, scale or setting, or generated substitution |
| intact, damaged | Binary support on source and altered copies |
| agent_auto, rules_auto | Support after automatic editing |
| agent_request, rules_request | Support with at most one request to a simulated author, including automatic edits |
| agent_cells, rules_cells | Total cells returned for that paper |
| agent_single, rules_single | Secondary analysis retaining only existing single-cell requests and reverting other cases to automatic editing |
| *_intact_alert, *_intact_edit | Alert or edit on an unaltered control in the main series |

The six defect comparisons use only calculations supported on intact inputs and lost after alteration. This leaves 158 of 180 studies. The agent and rules recovered 2 and 10 automatically, rising to 85 and 56 with a request. Rules recovered more numerical substitutions. A request could return several cells. The two methods received 241 and 131 cells and their difference narrowed when replies were restricted. The experiment does not isolate a model advantage under equal information. [intact.csv](../data/intact.csv) reports alerts and edits. An intact control has no injected defect, but can contain unrelated ambiguities.

## Recalculate validation

The [reported rerun](../data/holdout_rerun.csv) recovered 26 of 48 comparisons (54.2%) with one request to the simulated author. Only the aggregate is available for this run. The archived run has individual records and supports 23 of 48 comparisons. Its case assignments cannot establish which studies changed in the rerun.

Run `python scripts/rescore.py` to compute the archived held-out endpoints. Add `--out validation.csv` to write a new paper-level table. [Scoring inputs](../data/holdout_inputs.jsonl) contain reference pairs, derived quantities, archived calculation outputs and changed-input checks. No pass flags are supplied. An identical release shared by several arms has one read. A and B are intact and damaged. R and C allow automatic editing by Core and Core with the agent, respectively. S and D add one evidence request to R and C.

Every original and modified pair must match its four source coordinates and both values. The original calculation must also recover the derived series, mean, a maximizing record and whether the initial preference was retained. Tolerances are 1e−12 absolute and 1e−8 relative. The single-cell comparison falls back to the automatic result for a reply containing multiple cells. Rescoring uses archived calculations and makes no model calls.

## Offline verification

Run `python tests/verify.py` with assertions enabled. The tests use temporary output folders and require no account. They recompute the three worked examples and aggregate released study outcomes. They do not launch the original agent sessions or regrade the papers.

The reaction example uses the publication’s NMR yield and the enantiomeric excess determined on a derivative. Assuming two enantiomers, the estimated major yield is Y × (100 + |ee|) / 200. The alternative UiO-66 order is a sensitivity analysis. Sample identity cannot be inferred from the arithmetic. For the Congo red example the missing response is retrieved from the complete source and the quadratic fit is repeated on the observed settings.
