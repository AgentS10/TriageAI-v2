# Transporting an emergency triage model between US hospital systems: calibration, missing-data shift and subgroup reliability

M.S.M. Sajidh. Working report, 8 December 2026. Reported following
TRIPOD+AI (Collins et al., BMJ 2024;385:e078378). Checklist mapping:
`docs/TRIPOD-AI.md`.

## Summary

**Objective.** Develop a model that predicts the Emergency Severity Index
(ESI) assigned at emergency department (ED) triage. Validate it externally at
a different hospital system, and explain where the external performance goes.

**Data.** Development: MIMIC-IV-ED v2.2 (Beth Israel Deaconess Medical Center,
Boston, 2011 to 2019), 418,100 visits from 201,252 adult patients, split by
patient into 70% training, 15% validation and 15% test. External: 558,029
adult visits to one academic and two community EDs of the Yale New Haven
Health System (March 2014 to July 2017; Hong et al. 2018).

**Model.** Gradient-boosted trees on features recorded at triage at both
sites: six vital signs, age, sex, arrival mode, and chief complaint in 21
harmonised categories.

**Results.**
- Internal test: weighted one-vs-rest AUC 0.792 (95% CI 0.789 to 0.795),
  well calibrated (top-label ECE 0.005).
- Yale, without retraining: AUC 0.729 (0.728 to 0.730), ECE 0.263. The model
  predicted ESI 1 for 24% of Yale visits, against a true rate of 0.9%.
- The main cause was a change in what missing vitals mean. In MIMIC, 2% of
  visits had no triage vitals, and 70% of those were ESI 1. At Yale, 29% of
  visits had no triage vitals, and 2.8% of those were ESI 1.
- Retraining with Yale's missingness patterns imposed on the MIMIC training
  data (no Yale outcomes used) raised Yale AUC to 0.753 (0.750 to 0.755 on a
  held-out Yale split) and cut the ESI 1 prediction rate to 2.4%. It left
  internal performance almost unchanged (0.789).
- A model trained on Yale itself, with the same features, reached 0.838
  (0.837 to 0.840). The remaining gap reflects differences in how ESI was
  assigned at the two sites, not missing information.
- Critical under-triage (true ESI 1 to 2 predicted as 3 to 5) was higher for
  women, younger adults and walk-in patients at both sites. These differences
  remained after adjusting for case mix. The raw differences by race and
  ethnicity at Yale did not remain.
- A high-acuity threshold set on MIMIC for 90% sensitivity kept at least 90%
  sensitivity at all three Yale EDs, at the cost of more alerts.

**Conclusion.** Most of the external drop came from differences in data
recording and triage practice, not from the patients themselves. Missingness
should be treated as a site-specific variable, and checked before any
transfer. Recalibration on development data cannot fix this kind of shift.

## 1. Background

The ESI is a five-level triage scale (1 most urgent) widely used in US EDs.
Models that predict ESI from triage data are often reported from a single
hospital. Their performance elsewhere is rarely known. The author's BSc
project (TriageAI v1) trained such a model on MIMIC-IV-ED and saw its
weighted AUC fall from 0.71 to 0.64 on the Yale data. v1 had pipeline
problems (constant features, a split by visit, oversampling before
probability estimates), so the size and cause of that drop were unclear.
This study redoes the analysis so that the drop can be measured and
explained.

**Intended use.** Research only. The model predicts the nurse-assigned ESI, a
record of practice rather than a gold standard of urgency. It is not intended
for clinical decisions.

## 2. Methods

### 2.1 Data and participants
- **MIMIC-IV-ED v2.2:** `triage`, `edstays` and `medrecon` tables. Age at visit
  comes from MIMIC-IV v2.2 `hosp/patients` (anchor age plus years since the
  anchor year).
- **Yale data:** the public de-identified file from Hong et al. 2018, which
  has no patient identifier and no pain score.
- **Eligibility:** all visits with a valid ESI of 1 to 5. The Yale file
  includes only visits that ended in admission or discharge (Hong et al.
  2018). MIMIC-IV-ED includes all dispositions. This is an eligibility
  difference between the two cohorts.

Participant flow:

```
MIMIC-IV-ED triage records          425,087
  excluded: ESI missing or invalid    6,987
  analysed                          418,100 visits, 201,252 patients
    train                           292,117 visits, 140,720 patients
    validation                       63,317 visits,  30,286 patients
    test                             62,666 visits,  30,246 patients
  age unavailable                     6,427 (kept, age missing)

Yale ED visits                      560,486
  excluded: ESI missing or invalid    2,457
  analysed                          558,029
    ED A 320,033   ED B 166,335   ED C 71,661
```

### 2.2 Outcome
The ESI level recorded by the triage nurse (5 classes). The assessors were
not blinded to the predictors, because the nurses recorded both. High
acuity is defined as ESI 1 or 2.

### 2.3 Predictors
Heart rate, systolic and diastolic blood pressure, respiratory rate, SpO2,
temperature, age, sex, arrival mode (ambulance, walk-in, other, unknown) and
chief complaint (21 categories). The complaint is mapped from free text
(MIMIC) or from 200 binary complaint flags (Yale) with documented rules
(`src/triage_v2/harmonise.py`). All predictors are recorded at triage.
Values outside physiological ranges are set to missing. Missing values are
not imputed. Pain is recorded only in MIMIC, so it appears only in a
comparison model. Home-medication flags were built and tested, but left out
of the primary model. They added nothing (AUC 0.793 against 0.792), and
MIMIC medication reconciliation is often recorded after triage.

### 2.4 Model development
XGBoost (`multi:softprob`) with native handling of missing values and
categories. Settings are fixed in `config/experiment.yaml`, with early
stopping on the validation partition. No resampling. The split assigns
patients by a salted hash of the patient identifier, so it does not depend
on row order and no patient spans two partitions.

### 2.5 Evaluation
- **Discrimination:** five-class one-vs-rest AUC (weighted and macro), and AUC
  for high acuity.
- **Calibration:** top-label and classwise ECE, multiclass Brier score, and
  reliability diagrams.
- **Safety:** under-triage (predicted level less urgent than recorded) and
  critical under-triage (true ESI 1 to 2 predicted as 3 to 5), using the
  most probable class.
- **Uncertainty:** 95% percentile bootstrap intervals, with 200 resamples
  internally and 100 externally.
- **Recalibration:** temperature scaling and per-class isotonic regression,
  fitted on validation data only. Label-shift correction with the Saerens EM
  prior estimate, and with the true Yale ESI mix as a non-deployable
  reference.

### 2.6 Shift analysis
- Standardised mean differences and missingness by feature.
- Total variation distance for categorical features.
- ESI mix by missingness stratum at each site.
- A domain classifier separating the sites.
- Reweighting of the MIMIC test set to Yale's ESI mix and to Yale's
  covariates.
- A missingness-augmented model, trained on MIMIC with joint missingness
  patterns drawn from Yale's pattern frequencies. Only unlabelled Yale
  information is used.
- A model trained on a 70/15/15 row-level split of the Yale data as a local
  reference.

### 2.7 Subgroups
Sex, age band, race and ethnicity, arrival mode, and Yale ED. For each:
high-acuity AUC, under-triage, critical under-triage, and calibration-in-
the-large for high acuity (mean predicted P(ESI 1 to 2) minus observed
rate). Probabilities are temperature-scaled, with 95% bootstrap intervals.
Groups with fewer than 200 visits are suppressed.

### 2.8 Follow-up analyses
- **Decision thresholds:** thresholds on P(ESI 1)+P(ESI 2) chosen on MIMIC
  validation data for 85%, 90% and 95% sensitivity, then applied unchanged
  to the MIMIC test set and to each Yale ED. For reference, the threshold
  each target would need if refit on Yale.
- **Case-mix adjustment:** among nurse-labelled ESI 1 to 2 visits, logistic
  regression of a miss by the 90%-sensitivity rule on sex, age band, race
  and ethnicity, and arrival. Fitted unadjusted, then adjusted for each
  other plus complaint category and all-vitals-missing.
- **Admission as a second outcome:** admitted against discharged home (other
  dispositions excluded at MIMIC; Yale includes only these two). Admission
  rate in each cell of nurse-by-model agreement on high acuity, with Wilson
  intervals. AUC of the nurse ESI and of the model score for ranking
  admission. Admission is itself a care decision, so this checks the labels
  but does not replace them.

### 2.9 Sample size
For external validation, Riley et al. (Stat Med 2021) recommend at least
several hundred events, chosen so that performance measures are estimated
precisely. The smallest Yale class has 5,271
visits (ESI 1), and the smallest internal test class has well over a
hundred. Precision is reported through the confidence intervals.

## 3. Results

### 3.1 Cohorts
- **ESI mix (1 to 5):** MIMIC training 5.7%, 33.3%, 53.9%, 6.8%, 0.3%. Yale
  0.9%, 29.3%, 42.3%, 22.4%, 5.0%.
- **Vital signs:** medians are almost identical, but Yale SpO2 is lower
  (standardised mean difference 0.57). Visits missing all triage vitals:
  2.1% in MIMIC, 29.2% at Yale.
- **Other features:** the complaint and arrival mixes are similar (total
  variation 0.08 and 0.02). Full tables: `reports/cohort_summary.json`,
  `reports/shift/`.

### 3.2 Internal and external performance (primary model)

| | MIMIC test (n = 62,666) | Yale (n = 558,029) |
|---|---|---|
| Weighted AUC | 0.792 (0.789 to 0.795) | 0.729 (0.728 to 0.730) |
| Macro AUC | 0.856 (0.852 to 0.860) | 0.797 (0.796 to 0.798) |
| High-acuity AUC | 0.829 (0.826 to 0.832) | 0.779 (0.778 to 0.780) |
| Macro F1 | 0.423 (0.419 to 0.427) | 0.222 (0.221 to 0.222) |
| Top-label ECE | 0.005 (0.004 to 0.009) | 0.263 (0.262 to 0.264) |
| Under-triage | 0.164 (0.161 to 0.167) | 0.085 (0.084 to 0.085) |
| Critical under-triage | 0.370 (0.365 to 0.376) | 0.275 (0.273 to 0.277) |

The lower Yale under-triage is not a better result. The model over-triages
at Yale, mostly to ESI 1. Per Yale ED, weighted AUC was 0.761 (ED A), 0.679
(ED B) and 0.668 (ED C). Comparison models are in `reports/baseline/`: the v1-equivalent
feature set gave internal AUC 0.736, and the MIMIC-only model with pain gave
0.798.

### 3.3 Calibration
- **Internally:** already well calibrated. The fitted temperature was 1.001,
  and isotonic regression did not improve it.
- **At Yale:** recalibration on MIMIC data changed nothing (ECE 0.263). The
  EM label-shift correction made things worse (ECE 0.422). It estimated 37%
  ESI 1 at Yale, because it assumes the features keep the same meaning
  within each ESI level, which missing vitals break.
- **Reference with the true Yale ESI mix:** ECE 0.037 and AUC 0.769. Not
  deployable, but it shows how much a reliable local prevalence estimate
  would help. Reliability diagrams: `reports/calibration/`.

### 3.4 Where the external drop comes from (`reports/shift/`)

| Setting | Weighted AUC | Predicted ESI 1 | True ESI 1 |
|---|---|---|---|
| MIMIC test, primary model | 0.792 (0.789 to 0.795) | 5.0% | 6.0% |
| MIMIC test reweighted to Yale ESI mix | 0.785 | 1.7% | 1.0% |
| MIMIC test with Yale missingness imposed | 0.744 (0.741 to 0.746) | 22.7% | 6.0% |
| Yale held-out split, primary model | 0.729 (0.726 to 0.731) | 23.8% | 0.9% |
| Yale held-out split, missingness-augmented model | 0.753 (0.750 to 0.755) | 2.4% | 0.9% |
| Yale held-out split, model trained on Yale | 0.838 (0.837 to 0.840) | 0.0% | 0.9% |
| MIMIC test, model trained on Yale | 0.710 (0.707 to 0.713) | 0.0% | 6.0% |

- **Label shift alone** costs little (0.792 to 0.785).
- **Missingness:** imposing Yale's missing-data pattern on MIMIC test data
  reproduces most of the external drop and the ESI 1 over-prediction. On
  Yale visits with all vitals missing, the primary model predicted ESI 1 for
  75% (true 2.8%) and reached AUC 0.653. On visits with complete vitals it
  reached 0.751.
- **Domain classifier:** separated the sites with AUC 0.907, mostly through
  SpO2 (73% of gain). Without vital signs it reached 0.596.
- **Covariate reweighting** of the MIMIC test set gave an AUC of 0.840. That
  number is not credible as an estimate of Yale performance. The weights
  concentrate on MIMIC visits with missing vitals (effective sample size
  9,490), and covariate reweighting assumes the ESI given the features is the
  same at both sites, which the missingness result shows is false.
- **Transport is asymmetric but costly both ways:** the Yale model applied to
  MIMIC drops from 0.838 to 0.710.

### 3.5 Subgroups (`reports/fairness/`)
Internal test, temperature-scaled primary model:
- **Sex:** high-acuity AUC was similar (women 0.824, men 0.832). Critical
  under-triage was higher for women: 0.419 (0.410 to 0.426) against 0.319
  (0.310 to 0.327).
- **Age:** critical under-triage fell with age, from 0.554 at 18 to 44 to
  0.223 at 80 and over. High-acuity AUC also fell with age, from 0.827 to
  0.790.
- **Arrival:** walk-in patients had more critical under-triage than
  ambulance arrivals (0.494 against 0.270).
- **Race and ethnicity:** high-acuity AUC ranged from 0.819 (white) to 0.840
  (Hispanic). Calibration-in-the-large was +0.034 for Black and for Hispanic
  patients, and -0.016 for white patients. The model predicted high acuity
  slightly more often than nurses recorded it for Black and Hispanic
  patients, and slightly less often for white patients. Race is not a model
  input.

At Yale, the same patterns held. High-acuity AUC was lowest for ambulance
arrivals (0.612) and patients aged 80 or over (0.675). The missingness-
augmented model raised high-acuity AUC in every subgroup (overall 0.779 to
0.812). It reduced over-estimation of high acuity (0.167 to 0.063), but
raised critical under-triage (0.275 to 0.418). That is a direct safety
trade-off, and any deployment would need to set it with clinicians, for
example through a threshold on P(ESI 1 to 2).

### 3.6 Follow-up analyses (`reports/followup/`)

**Thresholds.**
- **MIMIC test:** the 90%-sensitivity threshold (0.211) gave sensitivity
  0.902 (0.898 to 0.905) and specificity 0.501, flagging 66% of visits.
- **Yale, primary model:** the same rule gave sensitivity 0.932 and
  specificity 0.432, against 0.488 if the threshold were refit at Yale.
  Sensitivity was at least 0.93 at each ED. The rule transferred in the safe
  direction, but with more alerts.
- **Yale, missingness-augmented model:** sensitivity 0.916 and specificity
  0.491, close to the refit reference.
- **Positive predictive value** depends on how common high acuity is. At
  Yale ED C it was 0.084, because only 5% of visits there are ESI 1 to 2.

**Adjusted odds of a missed high-acuity visit** (90%-sensitivity rule;
references male, age 45 to 64, white, ambulance):

| | MIMIC unadjusted | MIMIC adjusted | Yale unadjusted | Yale adjusted |
|---|---|---|---|---|
| Female | 1.59 (1.46 to 1.73) | 2.04 (1.81 to 2.31) | 1.43 (1.38 to 1.49) | 1.46 (1.39 to 1.54) |
| Age 18 to 44 | 2.60 (2.36 to 2.87) | 3.89 (3.37 to 4.48) | 2.32 (2.22 to 2.42) | 2.12 (2.00 to 2.24) |
| Age 80 and over | 0.29 (0.24 to 0.36) | 0.36 (0.27 to 0.46) | 0.30 (0.27 to 0.33) | 0.39 (0.34 to 0.44) |
| Black | 1.13 (1.02 to 1.27) | 1.09 (0.93 to 1.27) | 1.37 (1.31 to 1.43) | 1.03 (0.97 to 1.09) |
| Hispanic | 1.28 (1.09 to 1.51) | 1.00 (0.79 to 1.25) | 1.78 (1.69 to 1.87) | 1.02 (0.95 to 1.09) |
| Asian | 1.57 (1.29 to 1.91) | 1.20 (0.91 to 1.58) | 1.85 (1.55 to 2.19) | 1.33 (1.06 to 1.66) |
| Walk-in | 7.84 (6.97 to 8.81) | 17.29 (14.75 to 20.27) | 9.83 (9.32 to 10.36) | 10.98 (10.21 to 11.80) |

- **Sex and age:** the higher odds for women and younger adults stayed after
  adjustment.
- **Race and ethnicity:** the raw differences for Black and Hispanic
  patients at Yale disappeared after adjustment. They were explained by age,
  arrival mode and complaint. The adjusted odds for Asian patients at Yale
  stayed slightly raised, with a wide interval.
- **Arrival mode** was the strongest factor. A high-acuity patient who walked
  in was far more likely to be missed than one who arrived by ambulance.

**Admission.**
- **Disagreement cells:** at MIMIC, 36% of visits the model flagged as high
  acuity but the nurse did not ended in admission. That compares with 17%
  where both said low acuity and 63% where both said high. At Yale the
  figures were 25%, 10% and 58%.
- **By race and ethnicity:** the excess admission rate in the model-only
  high cell was smaller for Black and Hispanic patients than for white
  patients. At MIMIC: Black 30% against 12%, Hispanic 22% against 12%, white
  41% against 22%. So the model's extra high-acuity predictions for Black
  and Hispanic patients (section 3.5) were less often followed by admission.
  Judged by admission, there is no sign that nurses under-triaged these
  groups.
- **Ranking admission:**
  - At MIMIC the model score did better than the nurse ESI (AUC 0.727
    against 0.699).
  - At Yale the nurse ESI did better (0.768 against 0.745).
  - ESI has only five levels, so its AUC is reduced by ties.

### 3.7 Why high-acuity visits are missed (`reports/error_analysis/`)
This section uses the same 90%-sensitivity rule as 3.6. For each comparison,
a Kitagawa decomposition splits the gap in miss rate between the two groups
into two parts: a different mix of complaints, and different miss rates
within the same complaint.

| Site | Comparison | Miss rates | Gap | From complaint mix | From within-complaint rates |
|---|---|---|---|---|---|
| MIMIC | women vs men | 0.118 vs 0.078 | 0.040 | 0.003 | 0.037 |
| MIMIC | age 18 to 44 vs 45 to 64 | 0.208 vs 0.091 | 0.116 | 0.011 | 0.106 |
| MIMIC | walk-in vs ambulance | 0.182 vs 0.028 | 0.154 | 0.001 | 0.153 |
| Yale | women vs men | 0.080 vs 0.057 | 0.023 | 0.001 | 0.022 |
| Yale | age 18 to 44 vs 45 to 64 | 0.130 vs 0.061 | 0.070 | 0.014 | 0.056 |
| Yale | walk-in vs ambulance | 0.147 vs 0.017 | 0.130 | 0.006 | 0.124 |

- **Within-complaint rates explain almost all of each gap.** The model scores
  the same complaint as less urgent in these groups, so the gap is not a
  matter of complaint mix.
- **Main contributors:**
  - the broad "other" complaint category;
  - abdominal pain (walk-in high-acuity abdominal pain was missed 66% of
    the time at MIMIC and 52% at Yale, against 18% and 6% by ambulance);
  - headache and gastrointestinal symptoms in younger adults;
  - trauma in walk-in patients.
- **Missed high-acuity visits have ordinary triage vitals** (median heart
  rate 84 at MIMIC and 85 at Yale), almost never with all vitals missing.
  The nurse's ESI 1 to 2 decision in these cases rests on information the
  model does not have: the complaint in detail, history, pain, and how the
  patient looks.

## 4. Discussion

**Main findings.**
1. Once v1's pipeline problems were removed, the model performed better at
   both sites (internal 0.79, external 0.73).
2. The largest single cause of the external drop was the meaning of missing
   vital signs. At MIMIC, missing triage vitals mark the sickest patients. At
   Yale they are common and mostly unremarkable. A model that learns the
   MIMIC meaning over-triages badly at Yale.
3. Recalibration on development data cannot detect or fix this. Label-shift
   correction that assumes stable features makes it worse.
4. With the same features, a model trained at Yale does far better at Yale.
   Triage practice itself differs between the sites.
5. High-acuity women, younger adults and walk-in patients are missed more
   often at both sites, after adjustment for case mix. Arrival mode is the
   largest factor. The gap sits within the same complaints, and missed
   patients have normal vitals. The coarse complaint categories cannot
   express what made the nurse call these patients high acuity.

**Implications.** Before moving a triage model, compare missingness patterns
and their relation to the outcome between sites. Train with missingness
patterns that match the target site, or with explicit missingness
indicators whose meaning is checked locally. Calibration and subgroup safety
(critical under-triage) should be monitored locally, not inferred from
development results.

**Limitations.**
- The outcome is nurse-assigned ESI, so the model inherits any bias in it.
  The subgroup differences may reflect nurse practice, case mix or model
  error, and the results here cannot separate these.
- The section 3.5 subgroup results are unadjusted. The adjusted analysis
  (section 3.6) covers only misses of high-acuity visits, and only the
  recorded covariates.
- Admission depends on bed availability, local policy and the clinicians'
  own judgement, which may share the same biases as triage.
- The Yale public file has no patient identifier. The Yale local model's
  split is by visit, so repeat patients may appear on both sides, which
  could flatter that model.
- Pain is missing at Yale. Complaint harmonisation uses hand-written rules.
- The arg-max decision rule is not a clinical threshold.
- Both sites are large US health systems, one academic and one with an
  academic and two community EDs. Nothing here speaks to other countries
  or health systems.

**Next steps.**
- Explicit missingness indicators, checked for their meaning at each site.
- Choose the high-acuity threshold with clinicians, weighing missed cases
  against alert load (section 3.6 gives the trade-off at three sensitivity
  levels).
- Richer complaint information: finer categories or text representations
  of the free-text complaint at MIMIC, checked against Yale's complaint
  flags. Start with abdominal pain and the "other" category.
- Clinician review of a sample of missed walk-in high-acuity visits.
- Use outcomes less tied to care decisions than admission, such as critical
  interventions, ICU admission or death, where the data allow.

## 5. Other information
- **Funding:** none.
- **Conflicts of interest:** none.
- **Patient and public involvement:** none in this analysis.
- **Ethics:** secondary analysis of de-identified data, with no contact
  with patients or new data collection. MIMIC-IV and MIMIC-IV-ED were used
  under the PhysioNet Credentialed Health Data License and Data Use
  Agreement, and the Yale data under the citation terms of its authors.
  The original BSc project, which used the same two datasets, was covered
  by a university ethics application for student projects. This follow-up
  analysis was done independently of a degree programme, and no further
  approval was sought.
- **Protocol:** `PLAN.md`, agreed before milestones 2 to 4 were run. Not
  registered.
- **Code:** this repository. Data and trained models are not shared (see
  `docs/DATA.md`).

## References
- Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement. BMJ 2024;385:e078378.
- Hong WS, Haimovich AD, Taylor RA. Predicting hospital admission at emergency department triage using machine learning. PLoS ONE 2018;13(7):e0201016.
- Johnson A, Bulgarelli L, Pollard T, et al. MIMIC-IV-ED (version 2.2). PhysioNet 2023.
- Johnson A, Bulgarelli L, Pollard T, et al. MIMIC-IV (version 2.2). PhysioNet 2023.
- Riley RD, Debray TPA, Collins GS, et al. Minimum sample size for external validation of a clinical prediction model with a binary outcome. Stat Med 2021;40:4230-4251.
- Saerens M, Latinne P, Decaestecker C. Adjusting the outputs of a classifier to new a priori probabilities. Neural Computation 2002;14:21-41.
- Mitchell M, Wu S, Zaldivar A, et al. Model cards for model reporting. FAT* 2019.
