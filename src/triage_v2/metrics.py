"""Discrimination, calibration and safety metrics with bootstrap CIs.

Labels are ESI 1..5 encoded as 0..4. Probabilities have shape (n, 5).
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import f1_score, log_loss, roc_auc_score

N_CLASSES = 5


def expected_calibration_error(y: np.ndarray, prob: np.ndarray, n_bins: int = 15) -> float:
    """Top-label ECE: |confidence - accuracy| averaged over equal-width bins."""
    conf = prob.max(axis=1)
    correct = (prob.argmax(axis=1) == y).astype(float)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    idx = np.clip(np.digitize(conf, edges[1:-1], right=True), 0, n_bins - 1)
    ece = 0.0
    for b in range(n_bins):
        m = idx == b
        if m.any():
            ece += m.mean() * abs(conf[m].mean() - correct[m].mean())
    return float(ece)


def classwise_ece(y: np.ndarray, prob: np.ndarray, n_bins: int = 15) -> float:
    """Mean over classes of the one-vs-rest calibration error."""
    out = []
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    for k in range(prob.shape[1]):
        p = prob[:, k]
        t = (y == k).astype(float)
        idx = np.clip(np.digitize(p, edges[1:-1], right=True), 0, n_bins - 1)
        e = 0.0
        for b in range(n_bins):
            m = idx == b
            if m.any():
                e += m.mean() * abs(p[m].mean() - t[m].mean())
        out.append(e)
    return float(np.mean(out))


def multiclass_brier(y: np.ndarray, prob: np.ndarray) -> float:
    onehot = np.eye(prob.shape[1])[y]
    return float(np.mean(np.sum((prob - onehot) ** 2, axis=1)))


def point_metrics(y: np.ndarray, prob: np.ndarray, n_bins: int = 15) -> dict:
    pred = prob.argmax(axis=1)
    present = np.unique(y)
    per_class_auc = {}
    for k in range(prob.shape[1]):
        t = (y == k)
        per_class_auc[f"ESI-{k + 1}"] = float(roc_auc_score(t, prob[:, k])) if 0 < t.sum() < len(t) else None
    recall = {f"ESI-{k + 1}": (float((pred[y == k] == k).mean()) if (y == k).any() else None) for k in range(N_CLASSES)}
    pred_dist = {f"ESI-{k + 1}": float((pred == k).mean()) for k in range(N_CLASSES)}
    return {
        "n": int(len(y)),
        "auc_ovr_weighted": float(roc_auc_score(y, prob, multi_class="ovr", average="weighted", labels=list(range(N_CLASSES)))) if len(present) == N_CLASSES else None,
        "auc_ovr_macro": float(roc_auc_score(y, prob, multi_class="ovr", average="macro", labels=list(range(N_CLASSES)))) if len(present) == N_CLASSES else None,
        "auc_per_class": per_class_auc,
        "accuracy": float((pred == y).mean()),
        "f1_macro": float(f1_score(y, pred, average="macro", labels=list(range(N_CLASSES)), zero_division=0)),
        "f1_weighted": float(f1_score(y, pred, average="weighted", labels=list(range(N_CLASSES)), zero_division=0)),
        "recall_per_class": recall,
        "predicted_distribution": pred_dist,
        # Safety: under-triage = predicted LESS urgent (higher ESI) than the
        # nurse-assigned label; over-triage = predicted MORE urgent.
        "under_triage_rate": float((pred > y).mean()),
        "over_triage_rate": float((pred < y).mean()),
        # Critical under-triage: true ESI 1-2 predicted as ESI 3-5.
        "critical_under_triage_rate": float((pred[y <= 1] >= 2).mean()) if (y <= 1).any() else None,
        "log_loss": float(log_loss(y, np.clip(prob, 1e-12, 1), labels=list(range(N_CLASSES)))),
        "brier_multiclass": multiclass_brier(y, prob),
        "ece_top_label": expected_calibration_error(y, prob, n_bins),
        "ece_classwise": classwise_ece(y, prob, n_bins),
    }


BOOTSTRAP_KEYS = ["auc_ovr_weighted", "auc_ovr_macro", "f1_macro", "under_triage_rate",
                  "critical_under_triage_rate", "brier_multiclass", "ece_top_label"]


def _fast(y: np.ndarray, prob: np.ndarray, n_bins: int, keys: list[str] | None = None) -> dict:
    pred = prob.argmax(axis=1)
    labels = list(range(N_CLASSES))
    fns = {
        "auc_ovr_weighted": lambda: roc_auc_score(y, prob, multi_class="ovr", average="weighted", labels=labels),
        "auc_ovr_macro": lambda: roc_auc_score(y, prob, multi_class="ovr", average="macro", labels=labels),
        "f1_macro": lambda: f1_score(y, pred, average="macro", labels=labels, zero_division=0),
        "under_triage_rate": lambda: (pred > y).mean(),
        "critical_under_triage_rate": lambda: (pred[y <= 1] >= 2).mean(),
        "brier_multiclass": lambda: multiclass_brier(y, prob),
        "ece_top_label": lambda: expected_calibration_error(y, prob, n_bins),
    }
    return {k: fns[k]() for k in (keys or BOOTSTRAP_KEYS)}


CHEAP_KEYS = ["f1_macro", "under_triage_rate", "critical_under_triage_rate", "brier_multiclass", "ece_top_label"]


def bootstrap_ci(y: np.ndarray, prob: np.ndarray, reps: int, seed: int, n_bins: int = 15,
                 alpha: float = 0.05, keys: list[str] | None = None) -> dict:
    """Percentile bootstrap CIs (resampling visits with replacement).
    `keys` limits the metrics (AUC on very large sets is slow)."""
    rng = np.random.default_rng(seed)
    n = len(y)
    keys = keys or BOOTSTRAP_KEYS
    draws = {k: [] for k in keys}
    for _ in range(reps):
        i = rng.integers(0, n, n)
        yi = y[i]
        if len(np.unique(yi)) < N_CLASSES:
            continue
        for k, v in _fast(yi, prob[i], n_bins, keys).items():
            draws[k].append(float(v))
    return {
        k: {"lo": float(np.quantile(v, alpha / 2)), "hi": float(np.quantile(v, 1 - alpha / 2)), "reps": len(v)}
        for k, v in draws.items() if v
    }
