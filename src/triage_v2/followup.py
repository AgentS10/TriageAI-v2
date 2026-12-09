"""Helpers for the follow-up analyses: decision thresholds, binomial intervals,
and nurse-model disagreement tables."""
from __future__ import annotations

import numpy as np
import pandas as pd


def threshold_for_sensitivity(y_true: np.ndarray, score: np.ndarray, target: float) -> float:
    """Largest threshold whose sensitivity (score >= t) is at least `target`."""
    pos = np.sort(score[y_true.astype(bool)])[::-1]
    if len(pos) == 0:
        raise ValueError("no positive cases")
    k = int(np.ceil(target * len(pos))) - 1
    return float(pos[min(max(k, 0), len(pos) - 1)])


def binary_at_threshold(y_true: np.ndarray, score: np.ndarray, t: float) -> dict:
    y = y_true.astype(bool)
    flag = score >= t
    tp, fp = int((flag & y).sum()), int((flag & ~y).sum())
    fn, tn = int((~flag & y).sum()), int((~flag & ~y).sum())
    return {
        "sensitivity": tp / max(tp + fn, 1),
        "specificity": tn / max(tn + fp, 1),
        "ppv": tp / max(tp + fp, 1),
        "npv": tn / max(tn + fn, 1),
        "flagged_fraction": float(flag.mean()),
    }


def bootstrap_binary(y_true: np.ndarray, score: np.ndarray, t: float, reps: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    draws: dict[str, list[float]] = {}
    for _ in range(reps):
        i = rng.integers(0, n, n)
        for k, v in binary_at_threshold(y_true[i], score[i], t).items():
            draws.setdefault(k, []).append(v)
    return {k: [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))] for k, v in draws.items()}


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (float(centre - half), float(centre + half))


def disagreement_cells(nurse_high: np.ndarray, model_high: np.ndarray) -> np.ndarray:
    """Label each visit by nurse and model high-acuity agreement."""
    out = np.full(len(nurse_high), "both_low", dtype=object)
    out[nurse_high & model_high] = "both_high"
    out[nurse_high & ~model_high] = "nurse_high_model_low"
    out[~nurse_high & model_high] = "nurse_low_model_high"
    return out


def admission_table(cells: np.ndarray, admitted: np.ndarray, groups: pd.Series | None = None,
                    min_n: int = 100) -> list[dict]:
    """Admission rate with Wilson CI per disagreement cell (and per group)."""
    keep = ~np.isnan(admitted)
    df = pd.DataFrame({"cell": cells[keep], "adm": admitted[keep]})
    df["group"] = "all" if groups is None else groups.to_numpy()[keep]
    rows = []
    for (g, c), d in df.groupby(["group", "cell"]):
        n, k = len(d), int(d["adm"].sum())
        if n < min_n:
            rows.append({"group": g, "cell": c, "n": n, "note": f"fewer than {min_n}"})
            continue
        lo, hi = wilson(k, n)
        rows.append({"group": g, "cell": c, "n": n, "admitted_rate": k / n, "ci95": [lo, hi]})
    return rows
