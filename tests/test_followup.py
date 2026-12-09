import numpy as np
import pandas as pd
import pytest

from triage_v2 import followup as f


def test_threshold_hits_target_sensitivity():
    rng = np.random.default_rng(0)
    y = rng.random(5000) < 0.3
    score = y * 0.3 + rng.random(5000)
    for target in (0.8, 0.9, 0.95):
        t = f.threshold_for_sensitivity(y, score, target)
        sens = f.binary_at_threshold(y, score, t)["sensitivity"]
        assert target <= sens < target + 0.01


def test_binary_counts():
    y = np.array([1, 1, 0, 0], dtype=bool)
    s = np.array([0.9, 0.2, 0.8, 0.1])
    m = f.binary_at_threshold(y, s, 0.5)
    assert m == {"sensitivity": 0.5, "specificity": 0.5, "ppv": 0.5, "npv": 0.5, "flagged_fraction": 0.5}


def test_wilson_known_value():
    lo, hi = f.wilson(50, 100)
    assert lo == pytest.approx(0.4038, abs=1e-3) and hi == pytest.approx(0.5962, abs=1e-3)
    assert np.isnan(f.wilson(0, 0)[0])


def test_disagreement_cells_and_admission_table():
    nurse = np.array([True, True, False, False] * 50)
    model = np.array([True, False, True, False] * 50)
    cells = f.disagreement_cells(nurse, model)
    assert list(cells[:4]) == ["both_high", "nurse_high_model_low", "nurse_low_model_high", "both_low"]
    adm = np.array([1.0, 0.0, 1.0, 0.0] * 50)
    adm[0] = np.nan
    rows = {r["cell"]: r for r in f.admission_table(cells, adm, min_n=10)}
    assert rows["both_high"]["n"] == 49 and rows["both_high"]["admitted_rate"] == 1.0
    assert rows["both_low"]["admitted_rate"] == 0.0
    small = f.admission_table(cells, adm, groups=pd.Series(["a"] * 200), min_n=100)
    assert all("note" in r for r in small)


def test_kitagawa_decomposition_adds_up():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("ea", Path(__file__).resolve().parents[1] / "scripts" / "run_error_analysis.py")
    ea = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ea)
    ra = pd.Series({"x": 0.2, "y": 0.5})
    rb = pd.Series({"x": 0.1, "y": 0.5})
    ma = pd.Series({"x": 0.5, "y": 0.5})
    mb = pd.Series({"x": 0.8, "y": 0.2})
    d = ea.kitagawa(ra, ma, rb, mb)
    assert d["gap"] == pytest.approx(0.35 - 0.18)
    assert d["due_to_complaint_mix"] + d["due_to_within_complaint_rates"] == pytest.approx(d["gap"])
    same_mix = ea.kitagawa(ra, ma, rb, ma)
    assert same_mix["due_to_complaint_mix"] == pytest.approx(0.0)
