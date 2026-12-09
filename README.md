# TriageAI v2

[![tests](https://github.com/AgentS10/TriageAI-v2/actions/workflows/tests.yml/badge.svg)](https://github.com/AgentS10/TriageAI-v2/actions/workflows/tests.yml)

Development and external validation of a machine-learning model that predicts
the Emergency Severity Index (ESI) assigned at emergency department triage.
The model is trained on MIMIC-IV-ED (Beth Israel Deaconess Medical Center,
Boston). It is validated, without retraining, on 558,029 visits from three
EDs of the Yale New Haven Health System. The study asks where external
performance is lost, and whether the model is equally reliable across
patient groups.

This is the research follow-up to my BSc dissertation project,
[TriageAI](https://github.com/AgentS10/TriageAI). v1 built a full clinical
decision-support application. v2 focuses on whether the model can be trusted
outside the hospital it was trained in. Full write-up, reported following
TRIPOD+AI: **[reports/REPORT.md](reports/REPORT.md)**.

## Main results

| | MIMIC-IV-ED test (n = 62,666) | Yale external (n = 558,029) |
|---|---|---|
| Weighted one-vs-rest AUC | 0.792 (95% CI 0.789 to 0.795) | 0.729 (0.728 to 0.730) |
| High-acuity AUC (ESI 1-2) | 0.829 (0.826 to 0.832) | 0.779 (0.778 to 0.780) |
| Top-label calibration error | 0.005 | 0.263 |

v1 reported 0.709 internally and 0.639 externally. Those figures came from a
pipeline with constant features, a split by visit and oversampling. See
[PLAN.md](PLAN.md) for what was fixed.

1. **Missing vital signs mean different things at the two sites.** At MIMIC,
   2% of visits have no triage vitals, and 70% of those are ESI 1. At Yale,
   29% have none, and 2.8% of those are ESI 1. The model therefore predicted
   ESI 1 for 24% of Yale visits, against 0.9% in reality.
2. **Training with the target site's missingness patterns fixes most of
   this, without using any Yale outcomes.** External AUC rose to 0.753, the
   ESI 1 prediction rate fell to 2.4%, and internal performance was
   unchanged.
3. **Recalibration on development data cannot detect this.** Label-shift
   correction that assumes stable features made calibration worse.
4. **Triage practice itself differs.** A model trained at Yale with the same
   features reached 0.838 there.
5. **Critical under-triage is uneven.** At both sites, high-acuity women,
   younger adults and walk-in patients are missed more often, even after
   adjusting for case mix. The gap sits within the same complaints, and
   missed patients have normal vitals, so the coarse complaint categories are
   the clearest limit. The raw differences by race and ethnicity at Yale
   disappear after adjustment.
6. **A safety threshold transfers in the safe direction.** A rule set on
   MIMIC for 90% sensitivity to ESI 1-2 kept at least 90% sensitivity at
   every Yale ED, with more alerts.

Details: [calibration](reports/calibration/calibration_summary.md),
[shift analysis](reports/shift/shift_summary.md),
[subgroups](reports/fairness/fairness_summary.md),
[baseline and comparison models](reports/baseline/baseline_summary.md),
[thresholds, adjusted subgroups and admission check](reports/followup/followup_summary.md),
[error analysis](reports/error_analysis/error_analysis_summary.md),
[model card](docs/MODEL_CARD.md),
[TRIPOD+AI checklist](docs/TRIPOD-AI.md).

## Repository layout

```
config/            experiment.yaml (model, split; hashed into results), analysis.yaml, local paths
src/triage_v2/     harmonise, cohorts, split, model, metrics, calibration, shift, fairness, followup
scripts/           build_cohorts.py, run_baseline.py, run_calibration.py, run_shift.py, run_fairness.py, run_followup.py,
                   run_error_analysis.py
tests/             unit tests, plus guards that stop data or models being committed
reports/           aggregate results only, and REPORT.md
docs/              data sources and licences, model card, TRIPOD+AI checklist
```

## Reproducing

Requires Python 3.11 or later, credentialed PhysioNet access to MIMIC-IV-ED
v2.2 and MIMIC-IV v2.2 (`hosp/patients.csv.gz` only), and the Yale data file.
See [docs/DATA.md](docs/DATA.md).

```
python -m venv .venv
.venv\Scripts\activate            # Windows; use source .venv/bin/activate elsewhere
pip install -r requirements.txt
copy config\paths.example.yaml config\paths.local.yaml   # then edit the paths
python -m pytest
python scripts/build_cohorts.py
python scripts/run_baseline.py
python scripts/run_calibration.py
python scripts/run_shift.py
python scripts/run_fairness.py
python scripts/run_followup.py
python scripts/run_error_analysis.py
```

All row-level outputs and trained models are written to `work_dir`, which
must be outside the repository. The code refuses to run otherwise. The full
run takes one to two hours on a 16-core desktop, mostly for bootstrap
intervals.

## Data

No data or trained models are included or will be published here. MIMIC-IV
and MIMIC-IV-ED are under the PhysioNet Credentialed Health Data License,
and models derived from them are treated as sensitive. The Yale dataset is
described in Hong et al., PLoS ONE 2018, which anyone using it must cite.

## Limitations

- The outcome is the ESI assigned by the triage nurse. That is a record of
  practice, not of true urgency, and the model inherits any bias in it.
- Case-mix adjustment covers only the recorded covariates.
- Both sites are large US health systems. Results say nothing about other
  countries or ED types.
- Research code. Not for clinical use.

## Citing

See [CITATION.cff](CITATION.cff). Please also cite MIMIC-IV, MIMIC-IV-ED and
Hong et al. 2018 for the data.

## Licence

Code: MIT (see [LICENSE](LICENSE)). The licence does not cover any dataset.
