# TRIPOD+AI reporting checklist

Reference: Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement:
updated guidance for reporting clinical prediction models that use regression
or machine learning methods. BMJ 2024;385:e078378.

Item wording is paraphrased and grouped by topic. Before any submission,
check against the published checklist and its item numbers. "Report" means
`reports/REPORT.md`.

Status: `done`, `partial`, `todo`.

| Section | Topic | Where | Status |
|---|---|---|---|
| Title | Development and external validation, population, outcome | Report title | done |
| Abstract | Structured summary | Report, Summary | done |
| Introduction | Clinical context and rationale, including known shortcomings of existing models | Report 1 | done |
| Introduction | Intended use, users and setting | Report 1, docs/MODEL_CARD.md | done |
| Introduction | Objectives | Report Summary, PLAN.md | done |
| Methods: data | Sources, settings, dates; why chosen | Report 2.1, docs/DATA.md | done |
| Methods: participants | Eligibility, including differences between datasets | Report 2.1 | done |
| Methods: data preparation | Cleaning, harmonisation, plausible ranges | Report 2.3, src/triage_v2/harmonise.py | done |
| Methods: outcome | Definition, how and when assessed, blinding | Report 2.2 | done |
| Methods: predictors | Definition, timing, measurement; why chosen | Report 2.3, docs/DATA.md | done |
| Methods: sample size | Justification | Report 2.9 | done |
| Methods: missing data | Amount and handling | Report 2.3, 3.1; reports/shift/ | done |
| Methods: analysis | Model type, tuning, internal validation approach | Report 2.4, config/experiment.yaml | done |
| Methods: performance measures | Discrimination, calibration, clinical safety measures with CIs | Report 2.5 | done |
| Methods: class imbalance | Approach and rationale | Report 2.4 (no resampling) | done |
| Methods: fairness | Subgroups and measures | Report 2.7 | done |
| Methods: model output | Probabilities and decision rule, including sensitivity-based thresholds | Report 2.5, 2.8, docs/MODEL_CARD.md | done |
| Methods: development vs evaluation | Differences in setting, eligibility, outcome, predictors | Report 2.1, 3.1, 3.4 | done |
| Methods: model updating | Recalibration and missingness augmentation | Report 2.5, 2.6 | done |
| Methods: ethics | Approval or exemption, data agreements | Report 5 | done |
| Open science | Funding, conflicts of interest | Report 5 | done |
| Open science | Protocol and registration | Report 5 (PLAN.md, not registered) | done |
| Open science | Data availability | docs/DATA.md | done |
| Open science | Code availability | This repository | done |
| Patient and public involvement | Statement | Report 5 (none) | done |
| Results: participants | Flow, numbers, characteristics per dataset | Report 2.1, 3.1; reports/cohort_summary.json | done |
| Results: model | Full specification or how to access it | config/, src/ give the full specification and training code; the fitted model is withheld because PhysioNet treats MIMIC-derived models as sensitive | done |
| Results: performance | Discrimination and calibration with CIs, plots | Report 3.2, 3.3; reports/calibration/ | done |
| Results: subgroups | Performance by group with CIs, unadjusted and adjusted for case mix | Report 3.5, 3.6; reports/fairness/, reports/followup/ | done |
| Results: updating | Results of recalibration and augmentation | Report 3.3, 3.4 | done |
| Results: error analysis | Where and why the model fails | Report 3.7; reports/error_analysis/ | done |
| Discussion | Interpretation, limitations, usability, next steps | Report 4 | done |
