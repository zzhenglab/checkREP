# Study design

## Literature search

[Screening](../data/screening.csv) tracks the initial stratified draw, abstract eligibility, collection, assignment and paired completion by DOI. The draw preceded eligibility screening. Only complete pairs enter the paired analysis.

[Availability statements](../data/eligible.csv) distinguish requests with a public alternative (`mixed_pointer`) from those without one (`request_no_pointer`). Data and code requests may overlap.

## Paired calculations

Run `python scripts/paired.py` to compare [assessments](../data/assessments.csv) by DOI. The `si` arm received the article and supplement. The `release` arm also had access to other public materials. Technical losses remain in the register.

P, N and I denote procedural, numerical and inferential support. Joint support requires all specified dimensions in the same assessment. The table contains adjudicated outcomes for `gpt-6.2-sol`, without transcripts or full input collections.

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

[main.csv](../data/main.csv) gives archived outcomes by study for a separate intervention experiment. Its local identifiers do not join to the screening register. The main series contains 120 paired chemical comparisons and 60 response surface refits. There are 30 studies per assigned defect. The held-out cohort is analysed separately. These challenges were introduced into copies and say nothing about the prevalence of such problems in the publications.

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

Recovery is assessed among calculations lost after alteration. Core alone recovered more numerical substitutions. Requests could return different amounts of information. Restricting replies to a single cell narrowed the difference between methods. [Intact controls](../data/intact.csv) measure alerts and edits without injected defects.

## Recalculate validation

The [original records](../data/holdout_inputs.jsonl) support article-level rescoring. The [rerun](../data/holdout_rerun.csv) is available only as a summary.

```sh
python scripts/rescore.py --out validation.csv
```

The CSV contains scores from the original run. Identical releases share a reading. A and B denote intact and altered inputs. R and C apply automatic edits with Core and Core plus the agent, respectively. S and D also allow a request to the simulated author.

Scoring checks source coordinates and paired values before and after input changes. It also checks the derived series, mean, maximizer and retention of the initial choice. Absolute and relative tolerances are 1e−12 and 1e−8. The single-cell analysis uses the automatic result for multi-cell replies.

## Offline verification

Run `python tests/verify.py` with assertions enabled. The tests use temporary output folders and require no account. They recompute the three worked examples and aggregate released study outcomes. They do not launch the original agent sessions or regrade the papers.

The reaction example uses the publication’s NMR yield and the enantiomeric excess determined on a derivative. Assuming two enantiomers, the estimated major yield is Y × (100 + |ee|) / 200. The alternative UiO-66 order is a sensitivity analysis. Sample identity cannot be inferred from the arithmetic. For the Congo red example the missing response is retrieved from the complete source and the quadratic fit is repeated on the observed settings.
