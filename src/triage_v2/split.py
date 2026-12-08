"""Deterministic patient-level split.

A patient's partition depends only on (salt, patient id), never on row order,
so the split is identical on every machine and every run, and no patient
appears in more than one partition.
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd


def _unit_interval(salt: str, pid: object) -> float:
    h = hashlib.sha256(f"{salt}:{pid}".encode()).digest()
    return int.from_bytes(h[:8], "big") / 2**64


def assign_partition(patient_ids: pd.Series, salt: str, train: float, validation: float) -> pd.Series:
    if not 0 < train < 1 or not 0 < validation < 1 or train + validation >= 1:
        raise ValueError("fractions must be in (0,1) and train+validation < 1")
    uniq = pd.Series(patient_ids.unique())
    u = uniq.map(lambda p: _unit_interval(salt, p)).to_numpy()
    part = np.where(u < train, "train", np.where(u < train + validation, "validation", "test"))
    lookup = dict(zip(uniq, part))
    return patient_ids.map(lookup).astype("category")
