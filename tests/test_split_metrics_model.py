import numpy as np
import pandas as pd
import pytest

from triage_v2 import metrics, model
from triage_v2.split import assign_partition


def test_split_is_patient_level_and_deterministic():
    ids = pd.Series(np.repeat(np.arange(2000), 3))
    a = assign_partition(ids, "salt", 0.7, 0.15)
    b = assign_partition(ids.sample(frac=1, random_state=1), "salt", 0.7, 0.15)
    assert (a.groupby(ids, observed=True).nunique() == 1).all()          # no patient spans partitions
    assert (a == b.sort_index()).all()                                    # independent of row order
    share = a.value_counts(normalize=True)
    assert share["train"] == pytest.approx(0.70, abs=0.04)
    assert share["test"] == pytest.approx(0.15, abs=0.04)


def test_split_rejects_bad_fractions():
    with pytest.raises(ValueError):
        assign_partition(pd.Series([1, 2]), "s", 0.9, 0.2)


def test_perfect_predictions():
    y = np.repeat(np.arange(5), 20)
    prob = np.eye(5)[y]
    m = metrics.point_metrics(y, prob)
    assert m["auc_ovr_weighted"] == pytest.approx(1.0)
    assert m["under_triage_rate"] == 0.0
    assert m["ece_top_label"] == pytest.approx(0.0)
    assert m["brier_multiclass"] == pytest.approx(0.0)


def test_under_triage_direction():
    y = np.array([0, 1, 2])                 # ESI 1, 2, 3
    prob = np.eye(5)[[2, 2, 2]]             # always predicts ESI 3
    m = metrics.point_metrics(np.concatenate([y, [3, 4]]), np.vstack([prob, np.eye(5)[[3, 4]]]))
    assert m["under_triage_rate"] == pytest.approx(2 / 5)
    assert m["critical_under_triage_rate"] == pytest.approx(1.0)


def test_ece_uniform_prior_is_calibrated():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 5, 5000)
    prob = np.full((5000, 5), 0.2)
    assert metrics.classwise_ece(y, prob) < 0.02


def test_bootstrap_ci_contains_point():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 5, 3000)
    logits = np.eye(5)[y] * 1.5 + rng.normal(size=(3000, 5))
    prob = np.exp(logits) / np.exp(logits).sum(1, keepdims=True)
    point = metrics.point_metrics(y, prob)["auc_ovr_weighted"]
    ci = metrics.bootstrap_ci(y, prob, reps=50, seed=0)["auc_ovr_weighted"]
    assert ci["lo"] <= point <= ci["hi"]


def _toy(n=3000, seed=0):
    rng = np.random.default_rng(seed)
    esi = rng.integers(1, 6, n)
    return pd.DataFrame({
        "esi": esi,
        "heart_rate": 140 - 12 * esi + rng.normal(0, 10, n),
        "spo2": np.where(rng.random(n) < 0.2, np.nan, 90 + esi + rng.normal(0, 2, n)),
        "age": np.nan,
        "constant": 1.0,
        "cc": pd.Categorical(np.where(esi <= 2, "chest_pain", "other"), categories=model.CATEGORY_LEVELS["cc"]),
    })


def test_usable_features_drops_constant_and_empty():
    keep, dropped = model.usable_features(_toy(), ["heart_rate", "age", "constant", "cc"])
    assert keep == ["heart_rate", "cc"] and dropped == ["age", "constant"]


def test_model_trains_with_missing_and_categorical():
    df = _toy()
    params = dict(n_estimators=50, early_stopping_rounds=5, learning_rate=0.3, max_depth=3, tree_method="hist")
    clf = model.fit(df.iloc[:2000], df.iloc[2000:2500], ["heart_rate", "spo2", "cc"], params, seed=0)
    prob = model.predict_proba(clf, df.iloc[2500:], ["heart_rate", "spo2", "cc"])
    assert prob.shape == (500, 5)
    assert np.allclose(prob.sum(1), 1, atol=1e-5)
    assert metrics.point_metrics(model.labels(df.iloc[2500:]), prob)["auc_ovr_macro"] > 0.8
