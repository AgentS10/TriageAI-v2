# Complaint-level error analysis of missed high-acuity visits

Generated 2026-12-09T10:39:26+00:00. Miss = nurse ESI 1-2 visit with P(ESI 1)+P(ESI 2) below 0.211 (90%-sensitivity rule from MIMIC validation). Cells under 50 visits are suppressed. 'Excess per 100' = extra misses in the first group from that complaint, per 100 high-acuity visits in that group.

## mimic_test (24,846 ESI 1-2 visits, miss rate 0.098)

### female vs male

Miss rate 0.118 (n = 12,650) vs 0.078 (n = 12,196). Gap 0.040: complaint mix 0.003, within-complaint rates 0.037.

| Complaint | n female | n male | Miss female | Miss male | Excess per 100 |
|---|---|---|---|---|---|
| other | 2,136 | 2,112 | 0.119 | 0.053 | 1.12 |
| abdominal_pain | 931 | 663 | 0.496 | 0.383 | 0.83 |
| headache | 379 | 195 | 0.203 | 0.108 | 0.29 |
| limb_pain | 221 | 248 | 0.706 | 0.544 | 0.28 |
| back_pain | 153 | 126 | 0.680 | 0.452 | 0.27 |
| fever_infection | 328 | 338 | 0.235 | 0.139 | 0.25 |
| dizziness_syncope | 744 | 601 | 0.048 | 0.007 | 0.25 |
| fall | 655 | 544 | 0.069 | 0.040 | 0.15 |

### 18-44 vs 45-64

Miss rate 0.208 (n = 6,234) vs 0.091 (n = 7,822). Gap 0.116: complaint mix 0.011, within-complaint rates 0.106.

| Complaint | n 18-44 | n 45-64 | Miss 18-44 | Miss 45-64 | Excess per 100 |
|---|---|---|---|---|---|
| other | 1,075 | 1,343 | 0.308 | 0.027 | 4.85 |
| abdominal_pain | 501 | 552 | 0.679 | 0.433 | 1.97 |
| headache | 217 | 219 | 0.424 | 0.027 | 1.38 |
| gi_symptoms | 154 | 303 | 0.403 | 0.033 | 0.91 |
| dizziness_syncope | 256 | 405 | 0.156 | 0.000 | 0.64 |
| fall | 113 | 227 | 0.248 | 0.101 | 0.27 |
| back_pain | 70 | 111 | 0.686 | 0.541 | 0.16 |
| fever_infection | 156 | 205 | 0.308 | 0.244 | 0.16 |

### walk_in vs ambulance

Miss rate 0.182 (n = 11,061) vs 0.028 (n = 12,583). Gap 0.154: complaint mix 0.001, within-complaint rates 0.153.

| Complaint | n walk_in | n ambulance | Miss walk_in | Miss ambulance | Excess per 100 |
|---|---|---|---|---|---|
| abdominal_pain | 875 | 646 | 0.657 | 0.175 | 3.81 |
| other | 1,718 | 2,219 | 0.210 | 0.000 | 3.26 |
| trauma_injury | 283 | 576 | 0.859 | 0.026 | 2.13 |
| fever_infection | 368 | 271 | 0.302 | 0.030 | 0.91 |
| headache | 370 | 192 | 0.259 | 0.000 | 0.87 |
| back_pain | 156 | 116 | 0.801 | 0.276 | 0.74 |
| limb_pain | 241 | 213 | 0.780 | 0.451 | 0.72 |
| gu_obgyn | 197 | 79 | 0.396 | 0.038 | 0.64 |

Median triage vitals, missed vs caught: heart_rate 84.0 vs 85.0; sbp 132.0 vs 133.0; dbp 78.0 vs 76.0; resp_rate 18.0 vs 18.0; spo2 100.0 vs 98.0; temperature 36.7 vs 36.7.
All vitals missing: 0.000 of missed vs 0.059 of caught.

## yale (168,805 ESI 1-2 visits, miss rate 0.068)

### female vs male

Miss rate 0.080 (n = 82,089) vs 0.057 (n = 86,716). Gap 0.023: complaint mix 0.001, within-complaint rates 0.022.

| Complaint | n female | n male | Miss female | Miss male | Excess per 100 |
|---|---|---|---|---|---|
| abdominal_pain | 5,423 | 3,655 | 0.437 | 0.290 | 0.98 |
| other | 13,387 | 13,673 | 0.097 | 0.058 | 0.65 |
| gu_obgyn | 1,158 | 1,011 | 0.358 | 0.230 | 0.18 |
| headache | 1,837 | 968 | 0.127 | 0.064 | 0.14 |
| trauma_injury | 1,891 | 3,579 | 0.152 | 0.111 | 0.09 |
| gi_symptoms | 2,268 | 1,926 | 0.071 | 0.037 | 0.09 |
| limb_pain | 1,128 | 926 | 0.512 | 0.450 | 0.09 |
| fever_infection | 1,991 | 1,854 | 0.127 | 0.098 | 0.07 |

### 18-44 vs 45-64

Miss rate 0.130 (n = 49,025) vs 0.061 (n = 58,495). Gap 0.070: complaint mix 0.014, within-complaint rates 0.056.

| Complaint | n 18-44 | n 45-64 | Miss 18-44 | Miss 45-64 | Excess per 100 |
|---|---|---|---|---|---|
| other | 8,684 | 8,459 | 0.227 | 0.014 | 3.77 |
| abdominal_pain | 3,232 | 3,187 | 0.580 | 0.329 | 1.65 |
| headache | 1,032 | 1,125 | 0.275 | 0.010 | 0.56 |
| gi_symptoms | 696 | 1,284 | 0.280 | 0.029 | 0.36 |
| fever_infection | 690 | 1,211 | 0.251 | 0.116 | 0.19 |
| fall | 565 | 1,182 | 0.223 | 0.091 | 0.15 |
| dizziness_syncope | 1,044 | 2,181 | 0.067 | 0.000 | 0.14 |
| gu_obgyn | 1,077 | 410 | 0.302 | 0.244 | 0.13 |

### walk_in vs ambulance

Miss rate 0.147 (n = 65,689) vs 0.017 (n = 98,673). Gap 0.130: complaint mix 0.006, within-complaint rates 0.124.

| Complaint | n walk_in | n ambulance | Miss walk_in | Miss ambulance | Excess per 100 |
|---|---|---|---|---|---|
| abdominal_pain | 6,182 | 2,728 | 0.523 | 0.060 | 4.35 |
| other | 12,498 | 13,617 | 0.167 | 0.000 | 3.18 |
| trauma_injury | 1,182 | 3,884 | 0.540 | 0.001 | 0.97 |
| limb_pain | 1,269 | 732 | 0.660 | 0.186 | 0.92 |
| gu_obgyn | 1,692 | 442 | 0.369 | 0.045 | 0.83 |
| fever_infection | 2,042 | 1,700 | 0.204 | 0.005 | 0.62 |
| intoxication_substance | 1,990 | 16,592 | 0.245 | 0.080 | 0.50 |
| headache | 1,939 | 798 | 0.152 | 0.000 | 0.45 |

Median triage vitals, missed vs caught: heart_rate 85.0 vs 87.0; sbp 129.0 vs 132.0; dbp 79.0 vs 80.0; resp_rate 18.0 vs 18.0; spo2 98.0 vs 97.0; temperature 36.7 vs 36.7.
All vitals missing: 0.002 of missed vs 0.439 of caught.

