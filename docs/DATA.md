# Data sources, licences and handling

No data are included in this repository. Each user must obtain the data
themselves.

## MIMIC-IV-ED v2.2 (development data)

- Setting: ED of Beth Israel Deaconess Medical Center, Boston, 2011 to 2019.

- Source: PhysioNet, https://physionet.org/content/mimic-iv-ed/2.2/
- Licence: PhysioNet Credentialed Health Data License 1.5.0, with the Data Use
  Agreement. You need credentialed access and the required training.
- Files used: `ed/triage.csv`, `ed/edstays.csv`, `ed/medrecon.csv`.
- Age: from MIMIC-IV v2.2 `hosp/patients.csv.gz` (same credentialed access).
  Age at visit = `anchor_age + (year(intime) - anchor_year)`. Ages above 89
  are grouped by MIMIC.
- Handling rules:
  - Raw files, derived row-level tables and trained models stay outside the
    repository (`work_dir` in `config/paths.local.yaml`).
  - PhysioNet asks that derived datasets and models be treated as sensitive
    and shared only through PhysioNet under the same agreement.
  - Row-level data must not be sent to online services, including LLM tools
    (PhysioNet guidance, September 2025). Scripts print aggregates only.

## Yale ED triage dataset (external validation data)

- Source: Hong WS, Haimovich AD, Taylor RA. Predicting hospital admission at
  emergency department triage using machine learning. PLoS ONE 2018;13(7):
  e0201016. Data file `5v_cleandf.RData` from
  https://github.com/yaleemmlc/admissionprediction (also mirrored on Kaggle as
  "Hospital Triage and Patient History Data").
- 560,486 adult ED visits, March 2014 to July 2017, from one academic and
  two community EDs of the Yale New Haven Health System, with 972
  de-identified columns. Only visits that ended in admission or discharge are
  included (Hong et al. 2018).
- Licence: no licence is stated in the GitHub repository. The authors ask
  that research using the data cites the paper above. The Kaggle mirror lists
  its licence as "Unknown" (checked 9 December 2026). The data are therefore
  not redistributed here, and users should obtain them from the source.

## Feature mapping

| Harmonised feature | MIMIC-IV-ED | Yale |
|---|---|---|
| heart_rate, sbp, dbp, resp_rate, spo2 | `triage.*` | `triage_vital_*` |
| temperature (Celsius) | `triage.temperature` (F) | `triage_vital_temp` (F) |
| pain (0-10) | `triage.pain` (text, coerced) | not recorded |
| age | `hosp/patients` anchor age | `age` |
| sex_male | `edstays.gender` | `gender` |
| arrival | `edstays.arrival_transport` | `arrivalmode` |
| cc (21 categories) | free-text `chiefcomplaint`, regex rules | 200 `cc_*` flags, grouped by name |
| med_anticoagulant | `medrecon.etcdescription` anticoagulant classes | `meds_anticoagulants > 0` |
| med_antidiabetic | `medrecon.etcdescription` insulin and antihyperglycaemic classes | `meds_antihyperglycemics > 0` |

Values outside plausible physiological ranges are set to missing (see
`src/triage_v2/harmonise.py`).

Known differences that are part of the shift analysis:

- MIMIC medication flags come from ED medication reconciliation, which covers
  about 73% of stays and is often completed after triage. A stay without
  reconciliation is coded as "no medication", which cannot be told apart from
  "not recorded". Yale counts come from outpatient medication records.
- Yale triage vitals are missing for about 30% of visits (MIMIC about 3%).
- The Yale public file has no patient identifier, so repeat visits cannot be
  grouped. This does not matter for external validation, where no Yale data
  are used for training.
