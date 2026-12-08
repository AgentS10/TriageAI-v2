# Milestone 1: reading the baseline (preliminary)

These are first observations, to be tested in milestones 2 to 4. Numbers are
from `baseline_summary.md` (config hash `77b637f0bbff`).

## Compared with v1

| | v1 (dissertation) | v2 harmonised |
|---|---|---|
| Internal weighted AUC | 0.709 (row-level split, SMOTE, 4 constant features) | 0.793 (95% CI 0.791 to 0.796), patient-level split |
| External (Yale) weighted AUC | 0.639 | 0.731 (0.730 to 0.732) |
| Internal minus external | 0.070 | 0.062 |

The v1 numbers are not directly comparable, because the split, preprocessing
and resampling all changed. The v1-equivalent feature set retrained in this
pipeline gets an internal AUC of 0.736 (0.732 to 0.739).

## What helped

- Arrival mode, the finer complaint categories and real age added most of
  the gain over the v1-equivalent features.
- Real age: internal AUC 0.793 with age against 0.784 without; external 0.731
  against 0.717.
- Medication flags: almost no effect (0.793 against 0.792 internal, 0.731
  against 0.729 external). Given the timing concern with medication
  reconciliation, the model without them is the safer primary candidate.
- Pain (MIMIC only): small further gain internally (0.798).

## What goes wrong externally

- Label shift: ESI 4 and 5 are 7% of MIMIC visits but 27% of Yale visits. The
  model almost never predicts ESI 4 or 5 at either site (recall about 0.02
  and 0.00 externally).
- Over-triage to ESI 1: the model predicts ESI 1 for 24% of Yale visits, but
  only 0.9% are ESI 1. Calibration collapses (top-label ECE 0.263 against
  0.007 internally).
- Working hypothesis, since confirmed in `reports/shift/` (milestone 3): missingness shift. In MIMIC, triage
  vitals are missing for about 3% of visits, often the most critical patients
  who go straight to resuscitation. In Yale, vitals are missing for about 30%
  of all visits. A model that learned "missing vitals means ESI 1" will
  over-triage at Yale. Milestone 3 will test this directly, for example by
  comparing predictions with and without a missingness-aware model and by
  stratifying Yale results by whether vitals were recorded.
- External under-triage (8.5%) looks better than internal (16.4%), but only
  because of the over-triage above. It must not be reported as an
  improvement.
- Sites differ: weighted AUC is 0.764 at Yale ED A, 0.680 at B and 0.672 at C.
