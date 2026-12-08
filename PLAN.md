# TriageAI v2: research plan

Agreed 8 December 2026. This plan turns the BSc project TriageAI (v1) into a
reproducible study of how an ED triage model behaves when it is moved to a
different hospital system. The v1 repository is not changed. v2 is a new
codebase.

## Research question

How well does a model trained to predict the triage nurse's Emergency Severity
Index (ESI) at one US hospital system (MIMIC-IV-ED, Beth Israel Deaconess
Medical Center) transfer to another (Yale New Haven Health, three EDs)? How
much of any drop comes from label shift, from covariate shift, or from
differences in how the data were recorded? Is the model equally reliable
across patient subgroups?

## What was wrong in v1

| Issue in v1 | Effect | v2 response |
|---|---|---|
| Age set to 50 for every MIMIC visit | Feature carried no information. External check compared real Yale ages against a model that never learned age. | Real age at visit from MIMIC-IV `hosp/patients` (anchor age plus years since anchor year). If that file is not available, age is dropped, never imputed. |
| GCS set to 15 for every visit | No information. | Dropped. GCS is not recorded at triage in either dataset. |
| Anticoagulant and diabetic flags set to 0 | No information. | Derived from real home-medication classes (MIMIC `medrecon` drug classes; Yale outpatient medication counts). Reported with and without these flags, because medication reconciliation is often completed after triage. |
| Yale pain set to 5 for every visit | Shift artefact in external validation. | Pain is used only in a MIMIC-only model. The external models use features that both sites record. |
| Random row-level split | The same patient could appear in train and test (418,100 visits from 201,252 patients). Optimistic internal results. | Fixed patient-level split by salted hash, 70/15/15. |
| SMOTE before training | Distorts predicted probabilities. | No resampling. Calibration is assessed and corrected on the validation set. |
| Median imputation, percentile clipping | Hid missingness and rewrote real extreme values. | Implausible values set to missing. Missingness handled natively by XGBoost and reported per site. |
| External report said Yale data includes GCS and medication fields that were never used | Incorrect statement. | Corrected. All feature sources are documented in `docs/DATA.md`. |
| Results reported without uncertainty | No way to judge differences. | 95% bootstrap intervals on every headline metric. |

## Milestones

1. **Honest features and baseline re-run** (done, `reports/baseline/`)
   - Harmonised cohort tables for both sites, with an aggregate participant flow.
   - Patient-level split, fixed in `config/experiment.yaml`.
   - Four models: v1-equivalent, harmonised, harmonised without medication
     flags, MIMIC-only with pain.
   - Internal test and external (Yale) metrics with bootstrap CIs.
2. **Calibration** (done, `reports/calibration/`)
   - Reliability diagrams per class, classwise and top-label ECE, Brier score.
   - Recalibration fitted on the validation partition only (temperature
     scaling and per-class isotonic regression, compared).
   - External calibration before and after recalibration, and calibration-in-
     the-large after a prior (label-shift) correction.
3. **External validation and shift analysis** (done, `reports/shift/`)
   - Per-site results (Yale EDs A, B, C).
   - Decomposition of the drop: label shift (ESI mix), covariate shift
     (vitals, age, complaint mix, arrival), missingness shift (vitals missing
     at about 30% in Yale against about 3% in MIMIC), and concept shift (same
     features, different ESI assigned).
   - Methods: domain classifier to show which features separate the sites,
     importance reweighting, and prior-shift adjustment of the outputs.
4. **Subgroup and fairness checks** (done, `reports/fairness/`)
   - Sex, age band, race and ethnicity, and arrival mode, at both sites.
   - Per subgroup: AUC, calibration, under-triage and critical under-triage
     (true ESI 1 or 2 predicted 3 to 5), with CIs.
   - Report gaps with CIs. Make no fairness claims beyond what the CIs support.
5. **Reporting to TRIPOD+AI** (first full draft, `reports/REPORT.md`)
   - Completed checklist (`docs/TRIPOD-AI.md`), participant flow, model card.
   - A short paper-style report in `reports/`.
6. **Optional, later**: a thin inference demo that reuses the v1 confirm or
   override interface idea, using a model trained only on data that may be
   shared (not MIMIC).

## Ground rules

- MIMIC data, derived row-level data and MIMIC-trained models are never
  committed or pushed. Only code, configuration and aggregate results.
- Never print or paste row-level MIMIC data into online tools (PhysioNet
  guidance on LLMs and online services, 2025).
- Every result file records the hash of `config/experiment.yaml`.
- The primary outcome is the nurse-assigned ESI. That is a proxy for true
  urgency, and the reports say so.
