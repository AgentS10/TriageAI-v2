# TriageAI v2

Development and external validation of a machine-learning model that predicts
the Emergency Severity Index (ESI) assigned at emergency department triage.
The model is trained on MIMIC-IV-ED (Beth Israel Deaconess Medical Center,
Boston). It is validated, without retraining, on 558,029 visits from three EDs
of the Yale New Haven Health System.

This is the research-grade follow-up to my BSc dissertation project,
[TriageAI](https://github.com/AgentS10/TriageAI). v1 built a full clinical
decision-support application. v2 focuses on whether the model itself can be
trusted outside the hospital it was trained in, covering calibration, dataset
shift and subgroup performance. It is reported against TRIPOD+AI.

Status: milestone 1 of 5 (honest features and baseline re-run). See
[PLAN.md](PLAN.md) for the agreed plan and the list of v1 issues being fixed.

## Why a v2

In v1, external validation on the Yale data dropped the weighted AUC from
0.71 to 0.64, and the model almost never predicted ESI 4 or 5. Reviewing the
pipeline showed several causes that had nothing to do with the hospitals
themselves. Four features were constants. Pain was a constant at the external
site. The split was by visit rather than by patient. SMOTE was applied before
probabilities were used. v2 removes these problems first, so that the
remaining gap can be attributed to real differences between sites.

## Repository layout

```
config/            experiment settings (hashed into every result) and local paths
src/triage_v2/     harmonisation, cohort building, split, model, metrics
scripts/           build_cohorts.py, run_baseline.py
tests/             unit tests, plus guards that stop data or models being committed
reports/           aggregate results only (counts, metrics, summaries)
docs/              data sources and licences, TRIPOD+AI checklist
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
```

All row-level outputs and trained models are written to `work_dir`, which
must be outside the repository. The code refuses to run otherwise.

## Data

No data or trained models are included or will be published here. MIMIC-IV
and MIMIC-IV-ED are under the PhysioNet Credentialed Health Data License.
Models derived from them are treated as sensitive. The Yale dataset is
described in Hong et al., PLoS ONE 2018, which must be cited by anyone using
it.

## Limitations to keep in mind

- The outcome is the ESI assigned by the triage nurse. That is a measure of
  practice, not of true patient urgency.
- Both sites are large US academic systems. Results say nothing yet about
  other countries or ED types.

## Licence

Code: MIT (see [LICENSE](LICENSE)). The licence does not cover any dataset.
