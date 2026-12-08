"""XGBoost model on harmonised features.

No resampling (SMOTE): it distorts predicted probabilities, which we need to
be calibrated. Missing values are left as NaN and handled natively by XGBoost
instead of median imputation. Categorical features use XGBoost's native
categorical support with fixed category lists shared by both sites.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from xgboost import XGBClassifier

from . import harmonise as h

CATEGORY_LEVELS = {"arrival": h.ARRIVAL_LEVELS, "cc": h.CC_LEVELS, "cc_v1": h.CC_V1_LEVELS}


def feature_frame(df: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    for f in features:
        if f in CATEGORY_LEVELS:
            X[f] = pd.Categorical(df[f].astype("string"), categories=CATEGORY_LEVELS[f])
        else:
            X[f] = pd.to_numeric(df[f], errors="coerce").astype(float)
    return X


def usable_features(df: pd.DataFrame, features: list[str]) -> tuple[list[str], list[str]]:
    """Drop features that carry no information in the development data
    (all missing or constant). v1 kept such features as fixed constants."""
    keep, dropped = [], []
    for f in features:
        s = df[f]
        if s.isna().all() or s.nunique(dropna=True) <= 1:
            dropped.append(f)
        else:
            keep.append(f)
    return keep, dropped


def labels(df: pd.DataFrame) -> np.ndarray:
    return df["esi"].to_numpy().astype(int) - 1


def fit(train: pd.DataFrame, val: pd.DataFrame, features: list[str], params: dict, seed: int) -> XGBClassifier:
    p = dict(params)
    n_est = p.pop("n_estimators")
    es = p.pop("early_stopping_rounds")
    clf = XGBClassifier(
        objective="multi:softprob",
        num_class=5,
        n_estimators=n_est,
        early_stopping_rounds=es,
        enable_categorical=True,
        eval_metric="mlogloss",
        random_state=seed,
        n_jobs=-1,
        **p,
    )
    clf.fit(
        feature_frame(train, features), labels(train),
        eval_set=[(feature_frame(val, features), labels(val))],
        verbose=False,
    )
    return clf


def predict_proba(clf: XGBClassifier, df: pd.DataFrame, features: list[str]) -> np.ndarray:
    return clf.predict_proba(feature_frame(df, features))
