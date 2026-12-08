import numpy as np
import pandas as pd
import pytest

from triage_v2 import harmonise as h


@pytest.mark.parametrize("text,expected", [
    ("Chest pain", "chest_pain"),
    ("SOB", "dyspnoea"),
    ("Abd pain", "abdominal_pain"),
    ("s/p Fall", "fall"),
    ("ETOH", "intoxication_substance"),
    ("SI", "psychiatric"),
    ("Seizure, Fall", "seizure"),          # priority order: seizure first
    ("N/V", "gi_symptoms"),
    ("Dizziness", "dizziness_syncope"),
    ("L Knee pain", "limb_pain"),
    ("Fever", "fever_infection"),
    ("Rash", "skin"),
    ("Transfer", "other"),
    (None, "other"),
    (float("nan"), "other"),
])
def test_cc_from_text(text, expected):
    assert h.cc_from_text(text) == expected


def test_headache_does_not_capture_head_injury():
    assert h.cc_from_text("Head injury") == "trauma_injury"
    assert h.cc_from_text("Headache") == "headache"


def test_yale_flag_grouping_and_priority():
    df = pd.DataFrame({
        "cc_chestpain": [1, 0, 0, 1],
        "cc_shortnessofbreath": [0, 1, 0, 1],
        "cc_dentalpain": [0, 0, 1, 0],
    })
    groups = h.yale_cc_columns(list(df.columns))
    assert groups["chest_pain"] == ["cc_chestpain"]
    assert groups["other"] == ["cc_dentalpain"]
    out = list(h.cc_from_flags(df))
    assert out == ["chest_pain", "dyspnoea", "other", "chest_pain"]


def test_cc_levels_match_between_sites():
    a = h.cc_from_text_series(pd.Series(["Chest pain"]))
    b = h.cc_from_flags(pd.DataFrame({"cc_chestpain": [1]}))
    assert list(a.categories) == list(b.categories) == h.CC_LEVELS


def test_arrival_harmonised():
    s = pd.Series(["AMBULANCE", "WALK IN", "Car", "ambulance", "Walk-in", "Police", None, "UNKNOWN", "HELICOPTER"])
    assert list(h.arrival(s)) == ["ambulance", "walk_in", "walk_in", "ambulance", "walk_in", "other",
                                  "unknown", "unknown", "ambulance"]


def test_plausible_ranges_set_missing_not_clipped():
    s = h.clean_numeric(pd.Series([0, 80, 400, "abc"]), "heart_rate")
    assert np.isnan(s[0]) and s[1] == 80 and np.isnan(s[2]) and np.isnan(s[3])


def test_temperature_conversion():
    assert h.fahrenheit_to_celsius(pd.Series([98.6]))[0] == pytest.approx(37.0)


def test_sex_mapping():
    assert list(h.sex_male(pd.Series(["M", "F", "Male", "Female"]))) == [1.0, 0.0, 1.0, 0.0]
    assert np.isnan(h.sex_male(pd.Series(["U"]))[0])


def test_medication_classes():
    etc = pd.Series([
        "Anticoagulants - Coumarin", "Direct Factor Xa Inhibitors", "Heparin Flush Formulations",
        "Insulin Analogs - Long Acting", "Antihyperglycemic - Sulfonylurea Derivatives",
        "Agents to treat Hypoglycemia (Hyperglycemics)", "Antiseptic - Biguanides",
        "Medical Supplies and DME - Insulin Needles-Syringes and Admin Supplies", None,
    ])
    assert list(h.is_anticoagulant(etc)) == [True, True, False, False, False, False, False, False, False]
    assert list(h.is_antidiabetic(etc)) == [False, False, False, True, True, False, False, False, False]


def test_race_group_non_hispanic_is_not_hispanic():
    from triage_v2.cohorts import _race_group
    race = pd.Series(["White or Caucasian", "Black or African American", "White or Caucasian"])
    eth = pd.Series(["Non-Hispanic", "Non-Hispanic", "Hispanic or Latino"])
    combined = race.where(eth != "Hispanic or Latino", "Hispanic")
    assert list(_race_group(combined)) == ["white", "black", "hispanic"]
