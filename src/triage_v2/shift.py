"""Describe and probe dataset shift between development and external data."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from xgboost import XGBClassifier

from .model import feature_frame

VITALS = ["heart_rate", "sbp", "dbp", "resp_rate", "spo2", "temperature"]


def smd(a: pd.Series, b: pd.Series) -> float:
    """Standardised mean difference (pooled SD), ignoring missing values."""
    a, b = pd.to_numeric(a, errors="coerce").dropna(), pd.to_numeric(b, errors="coerce").dropna()
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    sd = np.sqrt((a.var() + b.var()) / 2)
    return float((a.mean() - b.mean()) / sd) if sd > 0 else 0.0


def total_variation(a: pd.Series, b: pd.Series) -> float:
    pa = a.astype("string").fillna("NA").value_counts(normalize=True)
    pb = b.astype("string").fillna("NA").value_counts(normalize=True)
    idx = pa.index.union(pb.index)
    return float(0.5 * (pa.reindex(idx, fill_value=0) - pb.reindex(idx, fill_value=0)).abs().sum())


def missing_pattern_freq(df: pd.DataFrame, cols: list[str] = VITALS) -> pd.Series:
    """Frequency of each joint missingness pattern of the given columns."""
    pat = df[cols].isna().astype(int).astype(str).agg("".join, axis=1)
    return pat.value_counts(normalize=True)


def augment_missingness(df: pd.DataFrame, patterns: pd.Series, seed: int,
                        cols: list[str] = VITALS) -> pd.DataFrame:
    """Impose missingness patterns drawn from `patterns` (frequencies of
    '0/1' strings over `cols`) on a copy of df. Existing missing values stay
    missing. Uses only unlabelled pattern frequencies of the target data."""
    rng = np.random.default_rng(seed)
    draw = rng.choice(patterns.index.to_numpy(), size=len(df), p=patterns.to_numpy())
    mask = np.array([[c == "1" for c in s] for s in draw])
    out = df.copy()
    for j, c in enumerate(cols):
        out.loc[mask[:, j], c] = np.nan
    return out


def domain_classifier(src: pd.DataFrame, tgt: pd.DataFrame, features: list[str], seed: int,
                      n_per_domain: int = 100_000) -> tuple[XGBClassifier, dict]:
    """Classifier separating source (0) from target (1). AUC near 0.5 means
    the feature distributions are hard to tell apart."""
    rng = np.random.default_rng(seed)
    s = src.iloc[rng.choice(len(src), min(n_per_domain, len(src)), replace=False)]
    t = tgt.iloc[rng.choice(len(tgt), min(n_per_domain, len(tgt)), replace=False)]
    X = pd.concat([feature_frame(s, features), feature_frame(t, features)], ignore_index=True)
    y = np.r_[np.zeros(len(s)), np.ones(len(t))]
    perm = rng.permutation(len(y))
    cut = int(0.7 * len(y))
    tr, te = perm[:cut], perm[cut:]
    clf = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, subsample=0.8,
                        colsample_bytree=0.8, enable_categorical=True, tree_method="hist",
                        random_state=seed, n_jobs=-1)
    clf.fit(X.iloc[tr], y[tr])
    auc = roc_auc_score(y[te], clf.predict_proba(X.iloc[te])[:, 1])
    gain = clf.get_booster().get_score(importance_type="gain")
    total = sum(gain.values()) or 1.0
    return clf, {"auc": float(auc), "n_per_domain": int(len(s)),
                 "gain_share": {k: round(v / total, 4) for k, v in sorted(gain.items(), key=lambda kv: -kv[1])}}


def importance_weights(clf: XGBClassifier, df: pd.DataFrame, features: list[str],
                       clip_quantile: float = 0.99) -> np.ndarray:
    """Density-ratio weights p(target|x)/p(source|x) for source rows, clipped
    and normalised to mean 1 (classifier trained on balanced samples)."""
    p = clf.predict_proba(feature_frame(df, features))[:, 1]
    w = p / np.clip(1 - p, 1e-6, None)
    w = np.minimum(w, np.quantile(w, clip_quantile))
    return w / w.mean()


def effective_sample_size(w: np.ndarray) -> float:
    return float(w.sum() ** 2 / np.sum(w ** 2))
