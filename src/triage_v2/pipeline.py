"""Shared loading helpers for the analysis scripts."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from xgboost import XGBClassifier

from .config import CONFIG_DIR, load_experiment, load_paths
from .model import feature_frame


def load_analysis() -> dict:
    return yaml.safe_load((CONFIG_DIR / "analysis.yaml").read_text(encoding="utf-8"))


def load_cohorts() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    paths = load_paths()
    cdir = paths["work_dir"] / "cohorts"
    return pd.read_parquet(cdir / "mimic.parquet"), pd.read_parquet(cdir / "yale.parquet"), paths


def load_model(paths: dict, name: str) -> tuple[XGBClassifier, list[str]]:
    clf = XGBClassifier()
    clf.load_model(Path(paths["work_dir"]) / "models" / f"{name}.ubj")
    return clf, list(clf.get_booster().feature_names)


def predict(clf: XGBClassifier, df: pd.DataFrame, features: list[str]) -> np.ndarray:
    return clf.predict_proba(feature_frame(df, features))


def feature_set(name: str) -> list[str]:
    return load_experiment()["feature_sets"][name]
