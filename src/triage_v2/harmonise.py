"""Map site-specific fields onto one shared (harmonised) schema.

Everything here is pure and works on small in-memory frames, so it is
unit-tested without any real data.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

ESI_LEVELS = [1, 2, 3, 4, 5]

# ---------------------------------------------------------------------------
# Vital signs: physiologically plausible ranges. Values outside become NaN
# (treated as missing), instead of v1's 1st-99th percentile clipping, which
# silently rewrote real extreme values.
# ---------------------------------------------------------------------------
PLAUSIBLE = {
    "heart_rate": (20, 250),
    "sbp": (40, 300),
    "dbp": (20, 200),
    "resp_rate": (4, 70),
    "spo2": (50, 100),
    "temperature": (30.0, 44.0),  # Celsius
    "pain": (0, 10),
    "age": (18, 91),  # MIMIC groups ages above 89 at 91
}


def fahrenheit_to_celsius(f: pd.Series) -> pd.Series:
    return (pd.to_numeric(f, errors="coerce") - 32.0) * 5.0 / 9.0


def clean_numeric(s: pd.Series, name: str) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce").astype(float)
    lo, hi = PLAUSIBLE[name]
    return s.where((s >= lo) & (s <= hi))


def sex_male(s: pd.Series) -> pd.Series:
    v = s.astype(str).str.strip().str.upper().str[0]
    return v.map({"M": 1.0, "F": 0.0})  # anything else -> NaN


# ---------------------------------------------------------------------------
# Arrival mode
# ---------------------------------------------------------------------------
ARRIVAL_LEVELS = ["ambulance", "walk_in", "other", "unknown"]

_ARRIVAL_MAP = {
    # MIMIC-IV-ED edstays.arrival_transport
    "AMBULANCE": "ambulance",
    "HELICOPTER": "ambulance",
    "WALK IN": "walk_in",
    "OTHER": "other",
    "UNKNOWN": "unknown",
    # Yale arrivalmode
    "CAR": "walk_in",
    "WALK-IN": "walk_in",
    "PUBLIC TRANSPORTATION": "walk_in",
    "WHEELCHAIR": "walk_in",
    "POLICE": "other",
}


def arrival(s: pd.Series) -> pd.Series:
    v = s.astype("string").str.strip().str.upper().map(_ARRIVAL_MAP)
    return pd.Categorical(v.fillna("unknown"), categories=ARRIVAL_LEVELS)


# ---------------------------------------------------------------------------
# Chief complaint
#
# MIMIC-IV-ED records free text; Yale records ~200 binary cc_* flags. Both are
# mapped to the same coarse categories. Order is priority: the first matching
# category wins when a visit has several complaints.
# Each entry: (category, MIMIC free-text regex, Yale column-name regex)
# ---------------------------------------------------------------------------
CC_RULES: list[tuple[str, str, str]] = [
    ("seizure", r"seiz|convuls", r"seizure"),
    ("chest_pain", r"chest|\bcp\b", r"chestpain"),
    ("dyspnoea", r"\bsob\b|short(ness)? of breath|dyspn|breath|\bdoe\b|wheez|resp(iratory)? distress",
     r"shortnessofbreath|breathingdifficulty|dyspnea|wheez|respiratorydistress|breathingproblem"),
    ("altered_mental_status", r"\bams\b|altered|confus|unresponsive|letharg|mental status",
     r"alteredmentalstatus|unresponsive|confusion|lethargy"),
    ("weakness_neuro", r"weak|numb|stroke|\bcva\b|facial droop|slurred|aphasia|\bneuro",
     r"weakness|numbness|neurologicproblem|stroke|facialdroop|tingling"),
    ("dizziness_syncope", r"dizz|syncop|light ?headed|faint|vertigo",
     r"dizziness|syncope|lightheaded|vertigo"),
    ("headache", r"headache|\bha\b|migraine", r"headache|migraine"),
    ("psychiatric", r"\bsi\b|suicid|psych|depress|anxi|\bhi\b|halluc|agitat|panic|bizarre",
     r"suicid|psychiatric|anxiety|depression|hallucination|homicidal|agitation|panic|behavior"),
    ("intoxication_substance", r"etoh|alcohol|intox|overdose|\bod\b|withdraw|ingest|drug",
     r"alcohol|intoxication|drug|overdose|withdrawal|ingestion|detox|substance"),
    ("fall", r"fall|\bfell\b", r"fall"),
    ("trauma_injury", r"\bmvc\b|\bmva\b|motor vehicle|assault|lacerat|injur|trauma|\bfx\b|fractur|burn|bite|stab|\bgsw\b|wound",
     r"motorvehiclecrash|assault|laceration|injury|trauma|fracture|burn|bite|stab|gunshot|wound|puncture"),
    ("abdominal_pain", r"abd|flank|epigast|\b[rl][ul]q\b", r"abdominal|flankpain|epigastric"),
    ("gi_symptoms", r"n/v|nausea|vomit|emesis|diarr|brbpr|melena|gi bleed|hematemesis|constipat|rectal bleed",
     r"emesis|nausea|vomit|diarrhea|gibleeding|rectalbleeding|constipation|melena|hematemesis"),
    ("gu_obgyn", r"vag|pregnan|pelvic|testic|scrot|penile|urinary retention|hematuria",
     r"vaginal|pregnan|femaleguproblem|maleguproblem|pelvic|testic|scrot|urinaryretention|hematuria"),
    ("back_pain", r"back", r"backpain"),
    ("limb_pain", r"\bleg\b|knee|foot|ankle|\bhip\b|shoulder|\barm\b|hand|wrist|elbow|finger|toe\b|extremit",
     r"legpain|kneepain|footpain|anklepain|hippain|shoulderpain|armpain|handpain|wristpain|elbowpain|fingerpain|toepain|extremity|legswelling"),
    ("allergic_reaction", r"allerg|anaphyl|hives", r"allergic|anaphyl|hives"),
    ("skin", r"rash|itch|skin|cellulitis|abscess", r"rash|itching|skin|cellulitis|abscess"),
    ("cardiac_other", r"palpit|\bhtn\b|hypertens|tachy|brady|a ?fib", r"palpitations|hypertension|tachycardia|bradycardia|irregularheart|atrialfib"),
    ("fever_infection", r"fever|cough|sore throat|\buri\b|\bcold\b|\bflu\b|\buti\b|dysuria|infect|sepsis",
     r"fever|cough|sorethroat|coldlike|urinarytractinfection|upperrespiratory|influenza|dysuria|infection|sepsis"),
]
CC_LEVELS = [c for c, _, _ in CC_RULES] + ["other"]

_CC_MIMIC = [(c, re.compile(p, re.IGNORECASE)) for c, p, _ in CC_RULES]


def cc_from_text(text: object) -> str:
    """Map one free-text chief complaint to a category."""
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return "other"
    t = str(text)
    for cat, rx in _CC_MIMIC:
        if rx.search(t):
            return cat
    return "other"


def cc_from_text_series(s: pd.Series) -> pd.Categorical:
    return pd.Categorical(s.map(cc_from_text), categories=CC_LEVELS)


def yale_cc_columns(columns: list[str]) -> dict[str, list[str]]:
    """Group Yale cc_* flag columns by category (first matching rule wins)."""
    groups: dict[str, list[str]] = {c: [] for c in CC_LEVELS}
    for col in columns:
        if not col.startswith("cc_"):
            continue
        name = col[3:].lower()
        for cat, _, yale_rx in CC_RULES:
            if re.search(yale_rx, name):
                groups[cat].append(col)
                break
        else:
            groups["other"].append(col)
    return groups


def cc_from_flags(df: pd.DataFrame) -> pd.Categorical:
    """Pick the highest-priority category among the flagged cc_* columns."""
    groups = yale_cc_columns(list(df.columns))
    out = pd.Series(pd.NA, index=df.index, dtype="object")
    for cat in CC_LEVELS:
        cols = groups[cat]
        if not cols or cat == "other":
            continue
        hit = (df[cols].fillna(0) > 0).any(axis=1) & out.isna()
        out[hit] = cat
    return pd.Categorical(out.fillna("other"), categories=CC_LEVELS)


# v1's keyword map, kept only to reproduce the v1-equivalent baseline.
_V1_KEYWORDS = [
    ("chest", "chest_pain"), ("breath", "shortness_of_breath"), ("dyspnea", "shortness_of_breath"),
    ("abdom", "abdominal_pain"), ("head", "headache"), ("fever", "fever"),
    ("trauma", "trauma_injury"), ("fall", "trauma_injury"), ("lacerat", "trauma_injury"),
    ("dizz", "dizziness_syncope"), ("syncope", "dizziness_syncope"), ("faint", "dizziness_syncope"),
    ("weak", "weakness_numbness"), ("numb", "weakness_numbness"), ("back", "back_pain"),
    ("mental", "altered_mental_status"), ("confus", "altered_mental_status"),
    ("seizure", "seizure"), ("convuls", "seizure"), ("allerg", "allergic_reaction"),
    ("anaphyl", "allergic_reaction"),
]
CC_V1_LEVELS = sorted({c for _, c in _V1_KEYWORDS}) + ["other"]


def cc_v1(s: pd.Series) -> pd.Categorical:
    def one(x: object) -> str:
        if x is None or (isinstance(x, float) and np.isnan(x)):
            return "other"
        t = str(x).lower()
        for k, c in _V1_KEYWORDS:
            if k in t:
                return c
        return "other"

    return pd.Categorical(s.map(one), categories=CC_V1_LEVELS)


# ---------------------------------------------------------------------------
# Home-medication classes (MIMIC-IV-ED medrecon.etcdescription)
# ---------------------------------------------------------------------------
ANTICOAGULANT_RX = re.compile(
    r"^(?:anticoagulants - coumarin|direct factor xa inhibitors|indirect factor xa inhibitors|"
    r"low molecular weight heparins|heparins|thrombin inhibitor)",
    re.IGNORECASE,
)
ANTIDIABETIC_RX = re.compile(
    r"^(?:antihyperglycemic|insulin analogs|human insulins|insulin response enhancers)",
    re.IGNORECASE,
)


def is_anticoagulant(etc: pd.Series) -> pd.Series:
    return etc.astype("string").fillna("").str.contains(ANTICOAGULANT_RX)


def is_antidiabetic(etc: pd.Series) -> pd.Series:
    return etc.astype("string").fillna("").str.contains(ANTIDIABETIC_RX)
