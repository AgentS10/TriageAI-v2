"""Recalibration and label-shift adjustment of multiclass probabilities.

All recalibration maps are fitted on the MIMIC validation partition only and
then applied unchanged to the internal test set and to the external data.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.isotonic import IsotonicRegression

EPS = 1e-12


def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def _nll(y: np.ndarray, prob: np.ndarray) -> float:
    return float(-np.mean(np.log(np.clip(prob[np.arange(len(y)), y], EPS, 1.0))))


def fit_temperature(y: np.ndarray, prob: np.ndarray) -> float:
    """Single temperature T minimising validation log loss of softmax(log p / T)."""
    logp = np.log(np.clip(prob, EPS, 1.0))
    res = minimize_scalar(lambda lt: _nll(y, _softmax(logp / np.exp(lt))), bounds=(-3, 3), method="bounded")
    return float(np.exp(res.x))


def apply_temperature(prob: np.ndarray, t: float) -> np.ndarray:
    return _softmax(np.log(np.clip(prob, EPS, 1.0)) / t)


class IsotonicOvR:
    """One isotonic map per class (one-vs-rest), then rows renormalised."""

    def fit(self, y: np.ndarray, prob: np.ndarray) -> "IsotonicOvR":
        self.maps = []
        for k in range(prob.shape[1]):
            iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
            iso.fit(prob[:, k], (y == k).astype(float))
            self.maps.append(iso)
        return self

    def transform(self, prob: np.ndarray) -> np.ndarray:
        out = np.column_stack([m.predict(prob[:, k]) for k, m in enumerate(self.maps)])
        s = out.sum(axis=1, keepdims=True)
        bad = s[:, 0] <= EPS
        out[bad] = 1.0 / prob.shape[1]
        s[bad] = 1.0
        return out / s


def prior_shift(prob: np.ndarray, source_prior: np.ndarray, target_prior: np.ndarray) -> np.ndarray:
    """Bayes-rule adjustment for a change in class priors (label shift)."""
    w = np.asarray(target_prior) / np.clip(np.asarray(source_prior), EPS, None)
    p = prob * w
    return p / p.sum(axis=1, keepdims=True)


def em_target_prior(prob: np.ndarray, source_prior: np.ndarray, max_iter: int = 200,
                    tol: float = 1e-7) -> np.ndarray:
    """Estimate target class priors from unlabelled target predictions
    (Saerens, Latinne and Decaestecker, Neural Computation 2002)."""
    src = np.asarray(source_prior, dtype=float)
    pi = src.copy()
    for _ in range(max_iter):
        adj = prior_shift(prob, src, pi)
        new = adj.mean(axis=0)
        if np.max(np.abs(new - pi)) < tol:
            pi = new
            break
        pi = new
    return pi


def reliability_bins(y: np.ndarray, p: np.ndarray, n_bins: int = 15) -> list[dict]:
    """Equal-width reliability bins for one-vs-rest probabilities of one class."""
    edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1], right=True), 0, n_bins - 1)
    out = []
    for b in range(n_bins):
        m = idx == b
        if m.sum() >= 1:
            out.append({"bin_lo": float(edges[b]), "bin_hi": float(edges[b + 1]), "n": int(m.sum()),
                        "mean_predicted": float(p[m].mean()), "observed": float(y[m].mean())})
    return out
