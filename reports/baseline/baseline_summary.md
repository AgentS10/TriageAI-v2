# Baseline re-run (milestone 1)

Generated 2026-12-08T14:36:48+00:00, experiment config hash `77b637f0bbff`.
MIMIC-IV-ED patient-level split: train 292,117, validation 63,317, test 62,666 visits. External: Yale 558,029 visits.

Uncalibrated XGBoost. Values are point estimates with 95% bootstrap intervals (200 resamples of visits).

| Model | Data | AUC weighted | AUC macro | Macro F1 | Under-triage | Critical under-triage (ESI 1-2 to 3-5) | Brier | ECE |
|---|---|---|---|---|---|---|---|---|
| v1_equivalent | MIMIC test | 0.736 (0.732 to 0.739) | 0.797 (0.791 to 0.802) | 0.378 (0.375 to 0.381) | 0.212 (0.209 to 0.215) | 0.506 (0.500 to 0.512) | 0.490 (0.487 to 0.493) | 0.004 (0.003 to 0.008) |
| harmonised | MIMIC test | 0.793 (0.791 to 0.796) | 0.857 (0.853 to 0.861) | 0.423 (0.420 to 0.427) | 0.164 (0.161 to 0.166) | 0.369 (0.363 to 0.375) | 0.445 (0.442 to 0.449) | 0.007 (0.004 to 0.010) |
| harmonised | Yale external | 0.731 (0.730 to 0.732) | 0.799 (0.798 to 0.800) | 0.222 (0.221 to 0.223) | 0.085 (0.085 to 0.086) | 0.277 (0.275 to 0.279) | 0.758 (0.757 to 0.760) | 0.263 (0.261 to 0.264) |
| harmonised_no_meds | MIMIC test | 0.792 (0.790 to 0.795) | 0.856 (0.852 to 0.860) | 0.423 (0.419 to 0.427) | 0.164 (0.161 to 0.167) | 0.370 (0.365 to 0.376) | 0.446 (0.443 to 0.450) | 0.005 (0.004 to 0.009) |
| harmonised_no_meds | Yale external | 0.729 (0.728 to 0.730) | 0.797 (0.796 to 0.798) | 0.222 (0.221 to 0.222) | 0.085 (0.084 to 0.085) | 0.275 (0.273 to 0.277) | 0.761 (0.759 to 0.762) | 0.263 (0.262 to 0.265) |
| harmonised_no_age | MIMIC test | 0.784 (0.782 to 0.787) | 0.850 (0.846 to 0.854) | 0.406 (0.402 to 0.409) | 0.170 (0.167 to 0.173) | 0.391 (0.386 to 0.397) | 0.453 (0.450 to 0.457) | 0.007 (0.005 to 0.011) |
| harmonised_no_age | Yale external | 0.717 (0.716 to 0.718) | 0.789 (0.788 to 0.790) | 0.211 (0.210 to 0.212) | 0.085 (0.084 to 0.085) | 0.277 (0.275 to 0.279) | 0.771 (0.770 to 0.773) | 0.268 (0.267 to 0.269) |
| mimic_full | MIMIC test | 0.798 (0.795 to 0.801) | 0.863 (0.859 to 0.867) | 0.435 (0.431 to 0.439) | 0.161 (0.158 to 0.164) | 0.358 (0.352 to 0.364) | 0.441 (0.438 to 0.444) | 0.006 (0.005 to 0.010) |

## Features used

- **v1_equivalent**: heart_rate, sbp, dbp, resp_rate, spo2, temperature, pain, sex_male, cc_v1. Dropped (no information in training data): none.
- **harmonised**: heart_rate, sbp, dbp, resp_rate, spo2, temperature, age, sex_male, arrival, cc, med_anticoagulant, med_antidiabetic. Dropped (no information in training data): none.
- **harmonised_no_meds**: heart_rate, sbp, dbp, resp_rate, spo2, temperature, age, sex_male, arrival, cc. Dropped (no information in training data): none.
- **harmonised_no_age**: heart_rate, sbp, dbp, resp_rate, spo2, temperature, sex_male, arrival, cc, med_anticoagulant, med_antidiabetic. Dropped (no information in training data): none.
- **mimic_full**: heart_rate, sbp, dbp, resp_rate, spo2, temperature, pain, age, sex_male, arrival, cc, med_anticoagulant, med_antidiabetic. Dropped (no information in training data): none.

## Predicted class distribution vs recall (ESI 1 to 5)

- v1_equivalent, MIMIC test: recall 0.63 / 0.40 / 0.86 / 0.00 / 0.00; share predicted 0.05 / 0.22 / 0.72 / 0.00 / 0.00
- harmonised, MIMIC test: recall 0.62 / 0.56 / 0.82 / 0.05 / 0.00; share predicted 0.05 / 0.29 / 0.65 / 0.01 / 0.00
- harmonised, Yale external: recall 0.89 / 0.36 / 0.65 / 0.02 / 0.00; share predicted 0.24 / 0.18 / 0.57 / 0.01 / 0.00
- harmonised_no_meds, MIMIC test: recall 0.62 / 0.56 / 0.82 / 0.05 / 0.00; share predicted 0.05 / 0.29 / 0.65 / 0.01 / 0.00
- harmonised_no_meds, Yale external: recall 0.89 / 0.37 / 0.65 / 0.02 / 0.00; share predicted 0.24 / 0.18 / 0.57 / 0.01 / 0.00
- harmonised_no_age, MIMIC test: recall 0.62 / 0.53 / 0.83 / 0.01 / 0.00; share predicted 0.05 / 0.28 / 0.67 / 0.00 / 0.00
- harmonised_no_age, Yale external: recall 0.89 / 0.37 / 0.63 / 0.00 / 0.00; share predicted 0.24 / 0.19 / 0.57 / 0.00 / 0.00
- mimic_full, MIMIC test: recall 0.63 / 0.57 / 0.82 / 0.08 / 0.00; share predicted 0.05 / 0.30 / 0.64 / 0.01 / 0.00
