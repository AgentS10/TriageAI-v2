"""Subgroup performance with bootstrap CIs.

The main subgroup metric is binary: high acuity (ESI 1-2) against the rest,
scored by P(ESI 1) + P(ESI 2). It is defined in every subgroup, unlike the
five-class AUC, and it is the decision that matters most for safety.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

AGE_BANDS = [(18, 44, "18-44"), (45, 64, "45-64"), (65, 79, "65-79"), (80, 200, "80+")]
MIN_N = 200


def age_band(age: pd.Series) -> pd.Series:
    out = pd.Series("missing", index=age.index, dtype="object")
    for lo, hi, lab in AGE_BANDS:
        out[(age >= lo) & (age <= hi)] = lab
    return out


def _metrics(y: np.ndarray, prob: np.ndarray) -> dict:
    hi_true = y <= 1
    hi_score = prob[:, 0] + prob[:, 1]
    pred = prob.argmax(axis=1)
    return {
        "auc_high_acuity": roc_auc_score(hi_true, hi_score) if 0 < hi_true.sum() < len(y) else np.nan,
        "under_triage_rate": float((pred > y).mean()),
        "critical_under_triage_rate": float((pred[hi_true] >= 2).mean()) if hi_true.any() else np.nan,
        "observed_high_acuity": float(hi_true.mean()),
        "predicted_high_acuity": float(hi_score.mean()),
        "calibration_in_the_large": float(hi_score.mean() - hi_true.mean()),
    }


CI_KEYS = ["auc_high_acuity", "under_triage_rate", "critical_under_triage_rate", "calibration_in_the_large"]


def subgroup_table(y: np.ndarray, prob: np.ndarray, groups: pd.Series, reps: int, seed: int) -> list[dict]:
    rng = np.random.default_rng(seed)
    groups = groups.reset_index(drop=True).astype("string").fillna("missing")
    rows = []
    for g in sorted(groups.unique()):
        idx = np.flatnonzero((groups == g).to_numpy())
        if len(idx) < MIN_N:
            rows.append({"group": g, "n": int(len(idx)), "note": f"fewer than {MIN_N} visits, not reported"})
            continue
        yi, pi = y[idx], prob[idx]
        point = _metrics(yi, pi)
        draws = {k: [] for k in CI_KEYS}
        for _ in range(reps):
            b = rng.integers(0, len(idx), len(idx))
            m = _metrics(yi[b], pi[b])
            for k in CI_KEYS:
                if not np.isnan(m[k]):
                    draws[k].append(m[k])
        row = {"group": g, "n": int(len(idx)), "n_high_acuity": int((yi <= 1).sum())}
        for k, v in point.items():
            row[k] = None if (isinstance(v, float) and np.isnan(v)) else float(v)
        for k in CI_KEYS:
            if draws[k]:
                row[f"{k}_ci95"] = [float(np.quantile(draws[k], 0.025)), float(np.quantile(draws[k], 0.975))]
        rows.append(row)
    return rows
