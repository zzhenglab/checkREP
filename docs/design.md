# Study design

## Literature search

[screening.csv](../data/screening.csv) has one record per DOI in the PubMed Central screen. Each row contains its PMC identifier, year, screening result and five binary indicators. [eligible.csv](../data/eligible.csv) is the DOI-only list passing the abstract screen. These records describe selection. They do not assess the quality of individual papers.

| Indicator | Articles | Definition |
| --- | ---: | --- |
| initial | 2,604 | First stratified draw before abstract eligibility was applied |
| eligible | 5,084 | Eligible abstracts among all 10,797 records |
| collection | 1,000 | Research collection within the eligible population |
| assigned | 314 | Development articles assigned two releases each |
| paired | 305 | Both development assessments available |

The initial draw and the eligible set overlap in 1,482 articles. The two development releases provided the article and supplements, with additional public evidence for one release. Nine incomplete pairs remain in the register. Screening, assignment and computational support have distinct denominators.

## Controlled evidence tests

[main.csv](../data/main.csv) and [holdout.csv](../data/holdout.csv) give archived outcomes by study. They constitute a separate intervention experiment. Their local identifiers do not join to the screening register. The main series contains 120 paired chemical comparisons and 60 response surface refits. There are 30 studies per assigned defect. The 48 held-out studies are analysed separately. These challenges were introduced into copies and say nothing about the prevalence of such problems in the publications.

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

## Offline verification

Run `python tests/verify.py` with assertions enabled. The tests use temporary output folders and require no account. They recompute the three worked examples and aggregate released study outcomes. They do not launch the original agent sessions or regrade the papers.

The reaction example uses the publication’s NMR yield and the enantiomeric excess determined on a derivative. Assuming two enantiomers, the estimated major yield is Y × (100 + |ee|) / 200. The alternative UiO-66 order is a sensitivity analysis. Sample identity cannot be inferred from the arithmetic. For the Congo red example the missing response is retrieved from the complete source and the quadratic fit is repeated on the observed settings.
