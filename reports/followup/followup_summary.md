# Follow-up analyses

Generated 2026-12-09T10:33:53+00:00.

## A. High-acuity decision thresholds

Threshold on P(ESI 1)+P(ESI 2), chosen on MIMIC validation data for a target sensitivity, then applied unchanged.

### harmonised_no_meds

| Target | Data | Sensitivity | Specificity | PPV | Flagged |
|---|---|---|---|---|---|
| 0.85 | mimic_test | 0.854 (0.849 to 0.858) | 0.608 (0.605 to 0.613) | 0.589 (0.585 to 0.594) | 0.575 |
| 0.85 | yale | 0.881 (0.880 to 0.883) | 0.517 (0.515 to 0.518) | 0.442 (0.440 to 0.443) | 0.604 |
| 0.85 | yale_a | 0.872 | 0.526 | 0.544 | 0.630 |
| 0.85 | yale_b | 0.909 | 0.501 | 0.359 | 0.596 |
| 0.85 | yale_c | 0.900 | 0.519 | 0.094 | 0.503 |
| 0.85 | yale, threshold refit at Yale (reference) | 0.850 | 0.566 | 0.459 | 0.560 |
| 0.90 | mimic_test | 0.902 (0.898 to 0.905) | 0.501 (0.497 to 0.505) | 0.543 (0.538 to 0.547) | 0.659 |
| 0.90 | yale | 0.932 (0.931 to 0.933) | 0.432 (0.430 to 0.433) | 0.416 (0.414 to 0.417) | 0.678 |
| 0.90 | yale_a | 0.930 | 0.433 | 0.515 | 0.710 |
| 0.90 | yale_b | 0.938 | 0.425 | 0.335 | 0.660 |
| 0.90 | yale_c | 0.934 | 0.441 | 0.084 | 0.579 |
| 0.90 | yale, threshold refit at Yale (reference) | 0.900 | 0.488 | 0.433 | 0.629 |
| 0.95 | mimic_test | 0.951 (0.949 to 0.954) | 0.354 (0.351 to 0.360) | 0.492 (0.488 to 0.496) | 0.767 |
| 0.95 | yale | 0.971 (0.970 to 0.972) | 0.312 (0.311 to 0.314) | 0.380 (0.379 to 0.381) | 0.773 |
| 0.95 | yale_a | 0.972 | 0.309 | 0.477 | 0.802 |
| 0.95 | yale_b | 0.970 | 0.309 | 0.302 | 0.757 |
| 0.95 | yale_c | 0.963 | 0.329 | 0.074 | 0.686 |
| 0.95 | yale, threshold refit at Yale (reference) | 0.950 | 0.389 | 0.403 | 0.714 |

### harmonised_no_meds_missaug

| Target | Data | Sensitivity | Specificity | PPV | Flagged |
|---|---|---|---|---|---|
| 0.85 | mimic_test | 0.852 (0.848 to 0.856) | 0.605 (0.601 to 0.610) | 0.586 (0.581 to 0.592) | 0.576 |
| 0.85 | yale | 0.850 (0.849 to 0.852) | 0.597 (0.595 to 0.598) | 0.478 (0.476 to 0.479) | 0.538 |
| 0.85 | yale_a | 0.841 | 0.590 | 0.571 | 0.580 |
| 0.85 | yale_b | 0.879 | 0.585 | 0.395 | 0.524 |
| 0.85 | yale_c | 0.856 | 0.638 | 0.116 | 0.388 |
| 0.85 | yale, threshold refit at Yale (reference) | 0.850 | 0.597 | 0.478 | 0.538 |
| 0.90 | mimic_test | 0.903 (0.899 to 0.906) | 0.499 (0.495 to 0.503) | 0.542 (0.537 to 0.546) | 0.660 |
| 0.90 | yale | 0.916 (0.914 to 0.917) | 0.491 (0.490 to 0.493) | 0.438 (0.437 to 0.439) | 0.632 |
| 0.90 | yale_a | 0.914 | 0.481 | 0.533 | 0.674 |
| 0.90 | yale_b | 0.923 | 0.483 | 0.355 | 0.613 |
| 0.90 | yale_c | 0.902 | 0.536 | 0.097 | 0.487 |
| 0.90 | yale, threshold refit at Yale (reference) | 0.900 | 0.519 | 0.448 | 0.608 |
| 0.95 | mimic_test | 0.952 (0.950 to 0.955) | 0.351 (0.347 to 0.356) | 0.491 (0.487 to 0.495) | 0.769 |
| 0.95 | yale | 0.964 (0.963 to 0.965) | 0.350 (0.348 to 0.351) | 0.391 (0.390 to 0.393) | 0.745 |
| 0.95 | yale_a | 0.965 | 0.337 | 0.485 | 0.782 |
| 0.95 | yale_b | 0.963 | 0.344 | 0.311 | 0.728 |
| 0.95 | yale_c | 0.949 | 0.397 | 0.080 | 0.621 |
| 0.95 | yale, threshold refit at Yale (reference) | 0.950 | 0.406 | 0.410 | 0.702 |

## B. Odds of a missed high-acuity visit, unadjusted and adjusted

Outcome: nurse ESI 1-2 visit scored below the 90%-sensitivity threshold (threshold 0.211). Adjusted models include sex, age band, race and ethnicity, arrival, complaint category and all-vitals-missing. References: male, 45-64, white, ambulance.

### mimic_test (n = 24,846 ESI 1-2 visits, miss rate 0.098)

| Term | Unadjusted OR (95% CI) | Adjusted OR (95% CI) |
|---|---|---|
| sex: female | 1.59 (1.46 to 1.73) | 2.04 (1.81 to 2.31) |
| age_band: 18-44 | 2.60 (2.36 to 2.87) | 3.89 (3.37 to 4.48) |
| age_band: 65-79 | 0.51 (0.44 to 0.58) | 0.50 (0.42 to 0.60) |
| age_band: 80+ | 0.29 (0.24 to 0.36) | 0.36 (0.27 to 0.46) |
| age_band: missing | 0.28 (0.16 to 0.48) | 0.34 (0.18 to 0.65) |
| race: asian | 1.57 (1.29 to 1.91) | 1.20 (0.91 to 1.58) |
| race: black | 1.13 (1.02 to 1.27) | 1.09 (0.93 to 1.27) |
| race: hispanic | 1.28 (1.09 to 1.51) | 1.00 (0.79 to 1.25) |
| race: other | 1.24 (1.04 to 1.48) | 1.12 (0.87 to 1.44) |
| race: unknown | 0.68 (0.49 to 0.95) | 1.23 (0.74 to 2.07) |
| arrival: other | 7.78 (4.40 to 13.74) | 6.36 (3.08 to 13.16) |
| arrival: unknown | 2.39 (1.84 to 3.11) | 3.55 (2.42 to 5.21) |
| arrival: walk_in | 7.84 (6.97 to 8.81) | 17.29 (14.75 to 20.27) |

### yale (n = 168,805 ESI 1-2 visits, miss rate 0.068)

| Term | Unadjusted OR (95% CI) | Adjusted OR (95% CI) |
|---|---|---|
| sex: female | 1.43 (1.38 to 1.49) | 1.46 (1.39 to 1.54) |
| age_band: 18-44 | 2.32 (2.22 to 2.42) | 2.12 (2.00 to 2.24) |
| age_band: 65-79 | 0.49 (0.46 to 0.53) | 0.47 (0.43 to 0.52) |
| age_band: 80+ | 0.30 (0.27 to 0.33) | 0.39 (0.34 to 0.44) |
| age_band: missing | 0.25 (0.20 to 0.31) | 0.54 (0.41 to 0.69) |
| race: asian | 1.85 (1.55 to 2.19) | 1.33 (1.06 to 1.66) |
| race: black | 1.37 (1.31 to 1.43) | 1.03 (0.97 to 1.09) |
| race: hispanic | 1.78 (1.69 to 1.87) | 1.02 (0.95 to 1.09) |
| race: other | 1.58 (1.41 to 1.78) | 0.96 (0.82 to 1.12) |
| race: unknown | 1.58 (1.24 to 2.01) | 1.12 (0.81 to 1.56) |
| arrival: other | 1.92 (1.60 to 2.32) | 2.77 (2.23 to 3.45) |
| arrival: unknown | 1.50 (0.93 to 2.39) | 1.83 (1.08 to 3.10) |
| arrival: walk_in | 9.83 (9.32 to 10.36) | 10.98 (10.21 to 11.80) |

## C. Admission where nurse and model disagree

High acuity by the nurse = ESI 1-2. High acuity by the model = score at or above 0.211 (90% sensitivity rule). Admission rate among visits ending in admission or discharge home, with Wilson 95% intervals.

### mimic_test

| Group | Cell | n | Admitted |
|---|---|---|---|
| all | both_high | 21,155 | 0.627 (0.621 to 0.634) |
| all | both_low | 18,013 | 0.169 (0.164 to 0.175) |
| all | nurse_high_model_low | 2,289 | 0.387 (0.367 to 0.407) |
| all | nurse_low_model_high | 17,631 | 0.356 (0.349 to 0.363) |
| asian | both_high | 725 | 0.572 (0.536 to 0.608) |
| asian | both_low | 1,002 | 0.116 (0.097 to 0.137) |
| asian | nurse_high_model_low | 122 | 0.270 (0.200 to 0.355) |
| asian | nurse_low_model_high | 669 | 0.271 (0.238 to 0.305) |
| black | both_high | 3,720 | 0.555 (0.539 to 0.570) |
| black | both_low | 4,331 | 0.115 (0.106 to 0.125) |
| black | nurse_high_model_low | 413 | 0.366 (0.321 to 0.413) |
| black | nurse_low_model_high | 3,981 | 0.297 (0.283 to 0.311) |
| hispanic | both_high | 1,339 | 0.487 (0.460 to 0.514) |
| hispanic | both_low | 2,010 | 0.120 (0.107 to 0.135) |
| hispanic | nurse_high_model_low | 177 | 0.277 (0.216 to 0.347) |
| hispanic | nurse_low_model_high | 1,522 | 0.215 (0.195 to 0.236) |
| other | both_high | 1,109 | 0.602 (0.573 to 0.631) |
| other | both_low | 1,291 | 0.129 (0.112 to 0.149) |
| other | nurse_high_model_low | 137 | 0.343 (0.269 to 0.426) |
| other | nurse_low_model_high | 1,082 | 0.314 (0.287 to 0.343) |
| unknown | both_high | 479 | 0.916 (0.888 to 0.938) |
| unknown | nurse_low_model_high | 114 | 0.404 (0.318 to 0.495) |
| white | both_high | 13,783 | 0.655 (0.647 to 0.663) |
| white | both_low | 9,304 | 0.215 (0.207 to 0.224) |
| white | nurse_high_model_low | 1,411 | 0.415 (0.389 to 0.441) |
| white | nurse_low_model_high | 10,263 | 0.410 (0.400 to 0.419) |

| Group | n | AUC for admission: nurse ESI | AUC for admission: model score |
|---|---|---|---|
| all | 59,088 | 0.699 | 0.727 |
| asian | 2,518 | 0.720 | 0.753 |
| black | 12,445 | 0.704 | 0.739 |
| hispanic | 5,048 | 0.697 | 0.712 |
| other | 3,619 | 0.711 | 0.743 |
| unknown | 697 | 0.854 | 0.842 |
| white | 34,761 | 0.681 | 0.709 |

### yale

| Group | Cell | n | Admitted |
|---|---|---|---|
| all | both_high | 157,306 | 0.577 (0.574 to 0.579) |
| all | both_low | 168,071 | 0.097 (0.096 to 0.098) |
| all | nurse_high_model_low | 11,499 | 0.322 (0.314 to 0.331) |
| all | nurse_low_model_high | 221,153 | 0.250 (0.248 to 0.252) |
| asian | both_high | 1,336 | 0.576 (0.550 to 0.603) |
| asian | both_low | 1,660 | 0.106 (0.092 to 0.122) |
| asian | nurse_high_model_low | 149 | 0.228 (0.168 to 0.302) |
| asian | nurse_low_model_high | 2,498 | 0.141 (0.128 to 0.156) |
| black | both_high | 37,306 | 0.523 (0.518 to 0.528) |
| black | both_low | 55,172 | 0.070 (0.068 to 0.072) |
| black | nurse_high_model_low | 3,080 | 0.300 (0.284 to 0.316) |
| black | nurse_low_model_high | 59,332 | 0.215 (0.211 to 0.218) |
| hispanic | both_high | 20,168 | 0.452 (0.445 to 0.459) |
| hispanic | both_low | 38,024 | 0.085 (0.082 to 0.087) |
| hispanic | nurse_high_model_low | 2,170 | 0.243 (0.226 to 0.262) |
| hispanic | nurse_low_model_high | 32,879 | 0.186 (0.182 to 0.191) |
| other | both_high | 3,453 | 0.495 (0.479 to 0.512) |
| other | both_low | 5,168 | 0.080 (0.073 to 0.088) |
| other | nurse_high_model_low | 330 | 0.242 (0.199 to 0.291) |
| other | nurse_low_model_high | 5,286 | 0.182 (0.172 to 0.193) |
| unknown | both_high | 756 | 0.552 (0.516 to 0.587) |
| unknown | both_low | 887 | 0.076 (0.060 to 0.095) |
| unknown | nurse_low_model_high | 1,120 | 0.192 (0.170 to 0.216) |
| white | both_high | 94,287 | 0.628 (0.625 to 0.631) |
| white | both_low | 67,160 | 0.128 (0.125 to 0.130) |
| white | nurse_high_model_low | 5,698 | 0.371 (0.359 to 0.384) |
| white | nurse_low_model_high | 120,038 | 0.291 (0.288 to 0.293) |

| Group | n | AUC for admission: nurse ESI | AUC for admission: model score |
|---|---|---|---|
| all | 558,029 | 0.768 | 0.745 |
| asian | 5,643 | 0.816 | 0.671 |
| black | 154,890 | 0.782 | 0.755 |
| hispanic | 93,241 | 0.752 | 0.728 |
| other | 14,237 | 0.770 | 0.744 |
| unknown | 2,835 | 0.785 | 0.748 |
| white | 287,183 | 0.757 | 0.729 |

