# Calibration (milestone 2)

Generated 2026-12-08T15:03:38+00:00. Recalibration fitted on the MIMIC validation partition only. 95% bootstrap intervals (200 resamples internal, 100 external). AUCs are point estimates (see baseline for their intervals). 'Oracle prior' uses the true Yale ESI mix and is a reference, not a deployable method.

## harmonised_no_meds

Temperature T = 1.001. Training ESI mix [0.0569, 0.3329, 0.5392, 0.0683, 0.0026]; Yale true [0.0094, 0.2931, 0.4233, 0.224, 0.0502]; Yale estimated by EM without labels [0.3705, 0.0657, 0.4242, 0.0525, 0.0871].

| Data | Method | ECE top-label | ECE classwise | Brier | Log loss | AUC weighted | Under-triage | Critical under-triage | Predicted ESI 1 share |
|---|---|---|---|---|---|---|---|---|---|
| MIMIC test | uncalibrated | 0.005 (0.004 to 0.009) | 0.004 | 0.446 (0.443 to 0.450) | 0.755 | 0.792 | 0.164 (0.161 to 0.167) | 0.370 (0.365 to 0.376) | 0.050 |
| MIMIC test | temperature | 0.005 (0.004 to 0.009) | 0.004 | 0.446 (0.443 to 0.450) | 0.755 | 0.792 | 0.164 (0.161 to 0.167) | 0.370 (0.365 to 0.376) | 0.050 |
| MIMIC test | isotonic | 0.006 (0.005 to 0.011) | 0.004 | 0.446 (0.444 to 0.450) | 0.756 | 0.792 | 0.164 (0.161 to 0.167) | 0.368 (0.363 to 0.374) | 0.050 |
| Yale | uncalibrated | 0.263 (0.262 to 0.264) | 0.121 | 0.761 (0.759 to 0.762) | 1.487 | 0.729 | 0.085 (0.084 to 0.085) | 0.275 (0.273 to 0.277) | 0.238 |
| Yale | temperature | 0.263 (0.262 to 0.264) | 0.121 | 0.760 (0.759 to 0.761) | 1.486 | 0.729 | 0.085 (0.084 to 0.085) | 0.275 (0.273 to 0.277) | 0.238 |
| Yale | isotonic | 0.264 (0.263 to 0.265) | 0.122 | 0.766 (0.765 to 0.767) | 1.506 | 0.728 | 0.084 (0.084 to 0.085) | 0.273 (0.271 to 0.275) | 0.234 |
| Yale | temperature+EM prior | 0.422 (0.421 to 0.423) | 0.202 | 1.025 (1.023 to 1.027) | 2.193 | 0.687 | 0.170 (0.169 to 0.171) | 0.387 (0.385 to 0.389) | 0.364 |
| Yale | temperature+oracle prior | 0.037 (0.036 to 0.039) | 0.053 | 0.578 (0.577 to 0.579) | 1.066 | 0.769 | 0.154 (0.153 to 0.155) | 0.275 (0.273 to 0.277) | 0.019 |

![internal](reliability_harmonised_no_meds_internal.png)

![external](reliability_harmonised_no_meds_external.png)

## harmonised

Temperature T = 0.998. Training ESI mix [0.0569, 0.3329, 0.5392, 0.0683, 0.0026]; Yale true [0.0094, 0.2931, 0.4233, 0.224, 0.0502]; Yale estimated by EM without labels [0.3722, 0.0595, 0.4216, 0.0554, 0.0913].

| Data | Method | ECE top-label | ECE classwise | Brier | Log loss | AUC weighted | Under-triage | Critical under-triage | Predicted ESI 1 share |
|---|---|---|---|---|---|---|---|---|---|
| MIMIC test | uncalibrated | 0.007 (0.004 to 0.010) | 0.003 | 0.445 (0.442 to 0.449) | 0.754 | 0.793 | 0.164 (0.161 to 0.166) | 0.369 (0.363 to 0.375) | 0.050 |
| MIMIC test | temperature | 0.007 (0.004 to 0.011) | 0.004 | 0.445 (0.442 to 0.449) | 0.754 | 0.793 | 0.164 (0.161 to 0.166) | 0.369 (0.363 to 0.375) | 0.050 |
| MIMIC test | isotonic | 0.007 (0.005 to 0.011) | 0.004 | 0.445 (0.443 to 0.449) | 0.755 | 0.793 | 0.165 (0.162 to 0.168) | 0.373 (0.367 to 0.379) | 0.050 |
| Yale | uncalibrated | 0.263 (0.261 to 0.264) | 0.120 | 0.758 (0.757 to 0.759) | 1.474 | 0.731 | 0.085 (0.085 to 0.086) | 0.277 (0.275 to 0.279) | 0.241 |
| Yale | temperature | 0.263 (0.262 to 0.264) | 0.120 | 0.759 (0.757 to 0.760) | 1.476 | 0.731 | 0.085 (0.085 to 0.086) | 0.277 (0.275 to 0.279) | 0.241 |
| Yale | isotonic | 0.266 (0.265 to 0.267) | 0.121 | 0.764 (0.763 to 0.765) | 1.503 | 0.731 | 0.086 (0.085 to 0.087) | 0.279 (0.277 to 0.281) | 0.240 |
| Yale | temperature+EM prior | 0.426 (0.424 to 0.427) | 0.204 | 1.027 (1.025 to 1.029) | 2.206 | 0.690 | 0.179 (0.178 to 0.180) | 0.397 (0.395 to 0.399) | 0.364 |
| Yale | temperature+oracle prior | 0.032 (0.031 to 0.034) | 0.051 | 0.574 (0.573 to 0.575) | 1.058 | 0.772 | 0.156 (0.155 to 0.157) | 0.276 (0.274 to 0.278) | 0.020 |

![internal](reliability_harmonised_internal.png)

![external](reliability_harmonised_external.png)

