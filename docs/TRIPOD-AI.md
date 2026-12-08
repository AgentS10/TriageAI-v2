# TRIPOD+AI reporting checklist (working copy)

Reference: Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement:
updated guidance for reporting clinical prediction models that use regression
or machine learning methods. BMJ 2024;385:e078378.

Status: `done`, `partial`, `todo`. Item wording is paraphrased. Check the
final version against the published checklist and its item numbers.

| Section | Topic | Where | Status |
|---|---|---|---|
| Title | Identify the study as developing and externally validating a prediction model, with population and outcome | README | partial |
| Abstract | Structured summary | reports/ (milestone 5) | todo |
| Introduction | Clinical context, rationale, intended use and users | README, PLAN.md | partial |
| Introduction | Objectives, including development and validation | PLAN.md | done |
| Methods: data | Data sources, dates, settings, why chosen | docs/DATA.md | partial (MIMIC and Yale dates to add) |
| Methods: participants | Eligibility, setting, treatments | docs/DATA.md, reports/cohort_summary.json | partial |
| Methods: data preparation | Cleaning, harmonisation, plausible ranges | src/triage_v2/harmonise.py, docs/DATA.md | done |
| Methods: outcome | Outcome definition (nurse-assigned ESI) and how assessed, including blinding | PLAN.md | partial |
| Methods: predictors | Definition and timing of each predictor | docs/DATA.md | done (timing caveat for medrecon stated) |
| Methods: sample size | Justification | todo | todo |
| Methods: missing data | Handling of missing data | docs/DATA.md, src/triage_v2/model.py | done |
| Methods: analysis | Model type, tuning, internal validation, performance measures | config/experiment.yaml, src/ | done for baseline |
| Methods: class imbalance | Approach and rationale (no resampling) | PLAN.md | done |
| Methods: fairness | Methods for assessing fairness across groups | PLAN.md (milestone 4) | todo |
| Methods: model output | Predicted probabilities and how they become a class | src/triage_v2/model.py | partial |
| Methods: development vs evaluation data | Differences in setting, eligibility, outcome and predictors | docs/DATA.md, reports/cohort_summary.json | partial |
| Methods: ethics | Ethical approval or exemption; data use agreements | docs/DATA.md | partial |
| Open science | Funding, conflicts of interest | README | todo |
| Open science | Protocol, registration | PLAN.md (not registered) | partial |
| Open science | Data availability | docs/DATA.md | done |
| Open science | Code availability | this repository | done |
| Patient and public involvement | Details or statement of none | README | todo |
| Results: participants | Flow, numbers with and without outcome, characteristics per dataset | reports/cohort_summary.json | partial (flow diagram todo) |
| Results: model | Full model specification or access | reports/baseline/ (features, settings); model files kept private | partial |
| Results: performance | Discrimination and calibration with CIs, per subgroup | reports/baseline/ | partial (calibration plots and subgroups todo) |
| Results: model updating | Results of any recalibration | milestone 2 | todo |
| Discussion | Interpretation, limitations, usability, next steps | milestone 5 | todo |
