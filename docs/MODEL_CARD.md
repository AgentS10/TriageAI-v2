# Model card: TriageAI v2 primary model

Format follows Mitchell et al., "Model Cards for Model Reporting" (FAT* 2019),
shortened. Numbers are in `reports/`.

## Model details
- Gradient-boosted trees (XGBoost 3.4, `multi:softprob`, 5 classes), native
  handling of missing values and categorical features. Settings in
  `config/experiment.yaml`. Early stopping on the validation partition.
- Post-hoc temperature scaling fitted on the validation partition
  (`reports/calibration/`).
- Name in the code: `harmonised_no_meds`.
- Developer: M.S.M. Sajidh. Research prototype, version 0.2.

## Intended use
- Research into how triage models transfer between hospitals: calibration,
  dataset shift and subgroup reliability.
- **Not for clinical use.** The model has not been prospectively evaluated,
  has no regulatory clearance, and predicts what a triage nurse recorded,
  not true urgency.

## Inputs
Recorded at triage at both sites: heart rate, systolic and diastolic blood
pressure, respiratory rate, SpO2, temperature, age, sex, arrival mode, and
chief complaint (21 harmonised categories). Missing values are allowed.

## Output
Probabilities for ESI 1 to 5. The arg-max is used as the predicted level in
the reports. A deployment would need its own decision rule, for example a
threshold on P(ESI 1-2) chosen with clinicians.

## Training data
MIMIC-IV-ED v2.2, Beth Israel Deaconess Medical Center, Boston: 292,117
visits (140,720 patients) for training and 63,317 for validation. See
`docs/DATA.md`.

## Evaluation data
- Internal: 62,666 held-out MIMIC-IV-ED visits from 30,246 patients who do
  not appear in training.
- External: 558,029 visits from three EDs of the Yale New Haven Health System
  (Hong et al. 2018). No Yale data were used to fit the primary model.

## Metrics
Five-class one-vs-rest AUC (weighted and macro), high-acuity AUC (ESI 1-2
against 3-5), macro F1, under-triage and critical under-triage rates,
multiclass Brier score, top-label and classwise ECE. All with 95% bootstrap
intervals.

## Ethical considerations
- The label reflects nurse practice, which can itself differ by patient
  group. A model that copies it can copy those differences. Subgroup results
  are in `reports/fairness/`.
- Under-triage (predicting a less urgent level) is the more harmful error
  and is reported separately.
- MIMIC-derived models are treated as sensitive. The trained model is not
  distributed.

## Known failure modes
- Over-triage to ESI 1 when triage vitals are missing at a site where
  missing vitals are routine (`reports/shift/`).
- High-acuity patients with normal vitals are missed more often, especially
  walk-in patients, women and younger adults, mostly with abdominal pain or
  complaints in the broad "other" category (`reports/error_analysis/`).

## Caveats
- Both sites are large US health systems (Yale includes two community EDs).
- Yale data have no patient identifier and no pain score. Triage vitals are
  missing far more often in the Yale data than in MIMIC (see
  `reports/shift/`).
