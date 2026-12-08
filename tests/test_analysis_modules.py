import numpy as np
import pandas as pd
import pytest

from triage_v2 import calibration as cal
from triage_v2 import fairness, metrics, shift


def _overconfident(n=20000, seed=0):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 5, n)
    logits = np.eye(5)[y] * 1.0 + rng.normal(size=(n, 5))
    prob = np.exp(3 * logits) / np.exp(3 * logits).sum(1, keepdims=True)   # too sharp
    return y, prob


def test_temperature_reduces_overconfidence():
    y, p = _overconfident()
    t = cal.fit_temperature(y, p)
    assert t > 1.5
    assert metrics.expected_calibration_error(y, cal.apply_temperature(p, t)) < metrics.expected_calibration_error(y, p)


def test_temperature_preserves_ranking_and_sums():
    y, p = _overconfident(2000)
    q = cal.apply_temperature(p, 2.0)
    assert np.allclose(q.sum(1), 1)
    assert (q.argmax(1) == p.argmax(1)).all()


def test_isotonic_rows_sum_to_one_and_calibrate():
    y, p = _overconfident()
    iso = cal.IsotonicOvR().fit(y[:10000], p[:10000])
    q = iso.transform(p[10000:])
    assert np.allclose(q.sum(1), 1)
    assert metrics.classwise_ece(y[10000:], q) < metrics.classwise_ece(y[10000:], p[10000:])


def test_prior_shift_identity_and_direction():
    p = np.array([[0.2, 0.2, 0.2, 0.2, 0.2]])
    src = np.full(5, 0.2)
    assert np.allclose(cal.prior_shift(p, src, src), p)
    tgt = np.array([0.6, 0.1, 0.1, 0.1, 0.1])
    assert cal.prior_shift(p, src, tgt)[0, 0] == pytest.approx(0.6)


def test_em_recovers_target_prior():
    rng = np.random.default_rng(3)
    src = np.full(5, 0.2)
    tgt = np.array([0.05, 0.25, 0.4, 0.2, 0.1])
    y = rng.choice(5, 30000, p=tgt)
    logits = np.eye(5)[y] * 2.0 + rng.normal(size=(30000, 5))
    # With unit-variance noise around 2*e_y, the exact posterior under a
    # uniform prior is softmax(2 * logits).
    p = np.exp(2 * logits) / np.exp(2 * logits).sum(1, keepdims=True)
    est = cal.em_target_prior(p, src)
    assert np.abs(est - tgt).max() < 0.05


def test_smd_and_tv():
    a = pd.Series([0.0, 1.0, 2.0, 3.0])
    assert shift.smd(a, a) == 0.0
    assert shift.smd(a + 10, a) > 5
    assert shift.total_variation(pd.Series(list("aab")), pd.Series(list("aab"))) == 0.0
    assert shift.total_variation(pd.Series(list("aaa")), pd.Series(list("bbb"))) == 1.0


def test_missingness_augmentation_imposes_patterns():
    df = pd.DataFrame({c: np.arange(10000, dtype=float) for c in shift.VITALS})
    pats = pd.Series({"000000": 0.7, "111111": 0.3})
    out = shift.augment_missingness(df, pats, seed=0)
    allm = out[shift.VITALS].isna().all(axis=1).mean()
    assert allm == pytest.approx(0.3, abs=0.02)
    assert not df.isna().any().any()            # input untouched
    assert set(shift.missing_pattern_freq(out).index) <= {"000000", "111111"}


def test_effective_sample_size():
    assert shift.effective_sample_size(np.ones(100)) == pytest.approx(100)
    assert shift.effective_sample_size(np.r_[np.ones(99), 100.0]) < 10


def test_age_band():
    s = fairness.age_band(pd.Series([18, 44, 45, 70, 85, np.nan]))
    assert list(s) == ["18-44", "18-44", "45-64", "65-79", "80+", "missing"]


def test_subgroup_table_small_groups_suppressed():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 5, 3000)
    p = np.full((3000, 5), 0.2)
    groups = pd.Series(["a"] * 2900 + ["b"] * 100)
    rows = fairness.subgroup_table(y, p, groups, reps=20, seed=0)
    b = [r for r in rows if r["group"] == "b"][0]
    assert "note" in b and "auc_high_acuity" not in b
    a = [r for r in rows if r["group"] == "a"][0]
    assert a["auc_high_acuity"] == pytest.approx(0.5)
    assert a["calibration_in_the_large"] == pytest.approx(0.4 - a["observed_high_acuity"])
