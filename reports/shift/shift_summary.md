# Dataset shift analysis (milestone 3)

Generated 2026-12-08T15:06:00+00:00. Model: harmonised_no_meds (heart_rate, sbp, dbp, resp_rate, spo2, temperature, age, sex_male, arrival, cc).

## A. What differs between the sites

| Feature | SMD (MIMIC - Yale) | Missing MIMIC | Missing Yale |
|---|---|---|---|
| heart_rate | -0.031 | 0.025 | 0.294 |
| sbp | 0.073 | 0.028 | 0.298 |
| dbp | -0.207 | 0.031 | 0.298 |
| resp_rate | -0.035 | 0.032 | 0.302 |
| spo2 | 0.568 | 0.033 | 0.483 |
| temperature | 0.004 | 0.041 | 0.325 |
| age | 0.159 | 0.015 | 0.021 |

All six vitals missing: MIMIC 0.021, Yale 0.292. Any vital missing: MIMIC 0.064, Yale 0.515.
Total variation distance: complaint 0.083, arrival 0.020, sex 0.009.
ESI mix (1 to 5): MIMIC train [0.0569, 0.3329, 0.5392, 0.0683, 0.0026], Yale [0.0094, 0.2931, 0.4233, 0.224, 0.0502].

## B. Missing vitals and ESI

| Site | Vitals | n | ESI mix (1 to 5) |
|---|---|---|---|
| mimic_train | complete | 273,384 | [0.0357, 0.3342, 0.5567, 0.0708, 0.0026] |
| mimic_train | some_missing | 12,465 | [0.2005, 0.3503, 0.4007, 0.046, 0.0025] |
| mimic_train | all_missing | 6,268 | [0.6954, 0.2427, 0.0525, 0.0061, 0.0034] |
| yale | complete | 270,812 | [0.001, 0.2518, 0.4381, 0.2651, 0.0439] |
| yale | some_missing | 124,425 | [0.0041, 0.2477, 0.4482, 0.2555, 0.0445] |
| yale | all_missing | 162,792 | [0.0276, 0.3964, 0.3797, 0.1315, 0.0648] |

Primary model on Yale, by vitals missingness:

| Vitals | n | AUC weighted | High-acuity AUC | Predicted ESI 1 | True ESI 1 | ECE |
|---|---|---|---|---|---|---|
| complete | 270,812 | 0.751 | 0.825 | 0.022 | 0.001 | 0.183 |
| some_missing | 124,425 | 0.764 | 0.839 | 0.035 | 0.004 | 0.163 |
| all_missing | 162,792 | 0.653 | 0.683 | 0.753 | 0.028 | 0.473 |

## C. Missingness-augmented model

| Model | Data | AUC weighted | High-acuity AUC | Predicted ESI 1 | True ESI 1 | ECE |
|---|---|---|---|---|---|---|
| primary | mimic_test | 0.792 | 0.829 | 0.050 | 0.060 | 0.005 |
| primary | mimic_test_with_yale_missingness | 0.744 | 0.771 | 0.227 | 0.060 | 0.092 |
| primary | yale | 0.729 | 0.779 | 0.238 | 0.009 | 0.263 |
| augmented | mimic_test | 0.789 | 0.825 | 0.032 | 0.060 | 0.005 |
| augmented | mimic_test_with_yale_missingness | 0.779 | 0.816 | 0.027 | 0.060 | 0.004 |
| augmented | yale | 0.753 | 0.812 | 0.024 | 0.009 | 0.155 |

## D. Domain classifier (MIMIC vs Yale)

- all_features: AUC 0.907. Largest gain shares: spo2 0.73, arrival 0.08, temperature 0.04, age 0.03, resp_rate 0.03.
- after_missingness_augmentation: AUC 0.793. Largest gain shares: spo2 0.52, arrival 0.14, temperature 0.06, age 0.06, resp_rate 0.05.
- without_vitals: AUC 0.596. Largest gain shares: cc 0.35, age 0.28, arrival 0.26, sex_male 0.11.

## E. Decomposition of the performance drop

Effective sample size of covariate weights: 9,490.2.

| Setting | n | AUC weighted (95% CI) | AUC macro | High-acuity AUC | Predicted ESI 1 | True ESI 1 |
|---|---|---|---|---|---|---|
| 1_mimic_test_internal | 62,666 | 0.792 (0.789 to 0.795) | 0.856 | 0.829 | 0.050 | 0.060 |
| 2_mimic_test_reweighted_to_yale_esi_mix | 62,666 | 0.785 | 0.840 | 0.847 | 0.017 | 0.010 |
| 3_mimic_test_reweighted_to_yale_covariates | 62,666 | 0.840 | 0.866 | 0.889 | 0.225 | 0.183 |
| 4_mimic_test_with_yale_missingness | 62,666 | 0.744 (0.741 to 0.746) | 0.816 | 0.771 | 0.227 | 0.060 |
| 5_yale_test_split_transported_model | 83,740 | 0.729 (0.726 to 0.731) | 0.796 | 0.780 | 0.238 | 0.009 |
| 6_yale_test_split_augmented_model | 83,740 | 0.753 (0.750 to 0.755) | 0.811 | 0.812 | 0.024 | 0.009 |
| 7_yale_test_split_local_model | 83,740 | 0.838 (0.837 to 0.840) | 0.877 | 0.867 | 0.000 | 0.009 |
| 8_mimic_test_yale_local_model_reverse | 62,666 | 0.710 (0.707 to 0.713) | 0.802 | 0.785 | 0.000 | 0.060 |
