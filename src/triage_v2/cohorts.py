"""Build harmonised cohort tables for MIMIC-IV-ED (development) and Yale
(external validation).

Outputs are row-level and therefore written ONLY to work_dir (outside the
repository). Functions return an aggregate `flow` dict (counts only) that is
safe to commit as part of the TRIPOD+AI participant flow.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import harmonise as h

COHORT_COLUMNS = [
    "patient_id", "site", "esi", "heart_rate", "sbp", "dbp", "resp_rate", "spo2",
    "temperature", "pain", "age", "sex_male", "arrival", "cc", "cc_v1",
    "med_anticoagulant", "med_antidiabetic", "race_group", "admitted",
]


def _race_group(s: pd.Series) -> pd.Series:
    v = s.astype("string").str.upper().fillna("UNKNOWN")
    out = np.select(
        [v.str.contains("WHITE"), v.str.contains("BLACK"), v.str.contains("HISPANIC|LATINO"),
         v.str.contains("ASIAN"), v.str.contains("UNKNOWN|DECLINED|REFUSED|UNABLE")],
        ["white", "black", "hispanic", "asian", "unknown"],
        default="other",
    )
    return pd.Series(out, index=s.index, dtype="category")


def build_mimic(ed_dir: Path, patients_path: Path | None) -> tuple[pd.DataFrame, dict]:
    flow: dict = {}
    tri = pd.read_csv(ed_dir / "triage.csv")
    flow["triage_rows"] = int(len(tri))
    stays = pd.read_csv(
        ed_dir / "edstays.csv",
        usecols=["subject_id", "stay_id", "intime", "gender", "race", "arrival_transport", "disposition"],
    )
    df = tri.merge(stays.drop(columns="subject_id"), on="stay_id", how="left")

    df["esi"] = pd.to_numeric(df["acuity"], errors="coerce")
    flow["excluded_missing_or_invalid_esi"] = int((~df["esi"].isin(h.ESI_LEVELS)).sum())
    df = df[df["esi"].isin(h.ESI_LEVELS)].copy()
    df["esi"] = df["esi"].astype(int)

    # Home medications from medication reconciliation (stay level).
    med = pd.read_csv(ed_dir / "medrecon.csv", usecols=["stay_id", "etcdescription"])
    med["ac"] = h.is_anticoagulant(med["etcdescription"])
    med["dm"] = h.is_antidiabetic(med["etcdescription"])
    per_stay = med.groupby("stay_id")[["ac", "dm"]].any()
    df["medrecon_recorded"] = df["stay_id"].isin(per_stay.index)
    df = df.join(per_stay, on="stay_id")
    df["med_anticoagulant"] = df["ac"].fillna(False).astype(float)
    df["med_antidiabetic"] = df["dm"].fillna(False).astype(float)
    flow["stays_with_medrecon"] = int(df["medrecon_recorded"].sum())

    # Age at visit from MIMIC-IV hosp/patients (anchor_age at anchor_year).
    if patients_path is not None and Path(patients_path).exists():
        pat = pd.read_csv(patients_path, usecols=["subject_id", "anchor_age", "anchor_year"])
        df = df.merge(pat, on="subject_id", how="left")
        year = pd.to_datetime(df["intime"]).dt.year
        df["age"] = h.clean_numeric(df["anchor_age"] + (year - df["anchor_year"]), "age")
        flow["age_source"] = "mimic-iv hosp/patients.csv"
    else:
        df["age"] = np.nan
        flow["age_source"] = "unavailable (patients.csv not provided)"
    flow["age_missing"] = int(df["age"].isna().sum())

    out = pd.DataFrame({
        "patient_id": df["subject_id"].astype("int64"),
        "site": "mimic",
        "esi": df["esi"],
        "heart_rate": h.clean_numeric(df["heartrate"], "heart_rate"),
        "sbp": h.clean_numeric(df["sbp"], "sbp"),
        "dbp": h.clean_numeric(df["dbp"], "dbp"),
        "resp_rate": h.clean_numeric(df["resprate"], "resp_rate"),
        "spo2": h.clean_numeric(df["o2sat"], "spo2"),
        "temperature": h.clean_numeric(h.fahrenheit_to_celsius(df["temperature"]), "temperature"),
        "pain": h.clean_numeric(df["pain"], "pain"),
        "age": df["age"],
        "sex_male": h.sex_male(df["gender"]),
        "arrival": h.arrival(df["arrival_transport"]),
        "cc": h.cc_from_text_series(df["chiefcomplaint"]),
        "cc_v1": h.cc_v1(df["chiefcomplaint"]),
        "med_anticoagulant": df["med_anticoagulant"],
        "med_antidiabetic": df["med_antidiabetic"],
        "race_group": _race_group(df["race"]),
        # Secondary outcome: 1 admitted, 0 discharged home, missing for other
        # dispositions (transfer, left, expired, other) so both sites compare
        # admitted against discharged.
        "admitted": df["disposition"].astype("string").str.upper().map({"ADMITTED": 1.0, "HOME": 0.0}),
    }).reset_index(drop=True)
    flow["final_rows"] = int(len(out))
    flow["patients"] = int(out["patient_id"].nunique())
    return out[COHORT_COLUMNS], flow


def build_yale(rdata_path: Path) -> tuple[pd.DataFrame, dict]:
    import pyreadr

    flow: dict = {}
    raw = pyreadr.read_r(str(rdata_path))
    df = raw[list(raw.keys())[0]]
    flow["rows"] = int(len(df))
    esi = pd.to_numeric(df["esi"].astype("string"), errors="coerce")
    keep = esi.isin(h.ESI_LEVELS)
    flow["excluded_missing_or_invalid_esi"] = int((~keep).sum())
    df = df[keep].copy()

    cc_cols = [c for c in df.columns if c.startswith("cc_")]
    out = pd.DataFrame({
        # The public file has no patient identifier; each row is a visit.
        "patient_id": np.arange(len(df), dtype="int64"),
        "site": "yale_" + df["dep_name"].astype("string").fillna("unknown").str.lower(),
        "esi": esi[keep].astype(int).to_numpy(),
        "heart_rate": h.clean_numeric(df["triage_vital_hr"], "heart_rate"),
        "sbp": h.clean_numeric(df["triage_vital_sbp"], "sbp"),
        "dbp": h.clean_numeric(df["triage_vital_dbp"], "dbp"),
        "resp_rate": h.clean_numeric(df["triage_vital_rr"], "resp_rate"),
        "spo2": h.clean_numeric(df["triage_vital_o2"], "spo2"),
        "temperature": h.clean_numeric(h.fahrenheit_to_celsius(df["triage_vital_temp"]), "temperature"),
        "pain": np.nan,  # not recorded in this dataset
        "age": h.clean_numeric(df["age"].astype("string"), "age"),
        "sex_male": h.sex_male(df["gender"].astype("string")),
        "arrival": h.arrival(df["arrivalmode"]),
        "cc": h.cc_from_flags(df[cc_cols]),
        "cc_v1": pd.Categorical(["other"] * len(df), categories=h.CC_V1_LEVELS),
        "med_anticoagulant": (pd.to_numeric(df["meds_anticoagulants"], errors="coerce").fillna(0) > 0).astype(float),
        "med_antidiabetic": (pd.to_numeric(df["meds_antihyperglycemics"], errors="coerce").fillna(0) > 0).astype(float),
        "race_group": _race_group(
            df["race"].astype("string").where(df["ethnicity"].astype("string") != "Hispanic or Latino", "Hispanic")
        ),
        "admitted": df["disposition"].astype("string").map({"Admit": 1.0, "Discharge": 0.0}).to_numpy(),
    }).reset_index(drop=True)
    flow["final_rows"] = int(len(out))
    return out[COHORT_COLUMNS], flow


def describe(df: pd.DataFrame) -> dict:
    """Aggregate description of a cohort (safe to commit)."""
    num = ["heart_rate", "sbp", "dbp", "resp_rate", "spo2", "temperature", "pain", "age"]
    d = {
        "n": int(len(df)),
        "esi_distribution": {int(k): round(float(v), 4) for k, v in df["esi"].value_counts(normalize=True).sort_index().items()},
        "missing_fraction": {c: round(float(df[c].isna().mean()), 4) for c in num + ["sex_male"]},
        "median": {c: (None if df[c].isna().all() else round(float(df[c].median()), 2)) for c in num},
        "sex_male_fraction": round(float(df["sex_male"].mean()), 4),
        "arrival": {k: round(float(v), 4) for k, v in df["arrival"].value_counts(normalize=True).items()},
        "cc": {k: round(float(v), 4) for k, v in df["cc"].value_counts(normalize=True).items()},
        "med_anticoagulant_fraction": round(float(df["med_anticoagulant"].mean()), 4),
        "med_antidiabetic_fraction": round(float(df["med_antidiabetic"].mean()), 4),
        "race_group": {k: round(float(v), 4) for k, v in df["race_group"].value_counts(normalize=True).items()},
        "admitted_fraction_of_admit_or_home": (None if df["admitted"].isna().all() else round(float(df["admitted"].mean()), 4)),
        "admit_or_home_fraction": round(float(df["admitted"].notna().mean()), 4),
    }
    return d
