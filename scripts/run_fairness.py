"""Milestone 4: subgroup and fairness checks.

For each subgroup (sex, age band, race and ethnicity, arrival mode, and Yale
ED), report high-acuity AUC (ESI 1-2 against 3-5), under-triage, critical
under-triage (true ESI 1-2 predicted 3-5) and calibration-in-the-large for
high acuity, each with 95% bootstrap intervals. Probabilities are
temperature-scaled (fitted on the MIMIC validation partition). Groups with
fewer than 200 visits are suppressed.

Run after run_shift.py if the missingness-augmented model should be included.

Usage:  python scripts/run_fairness.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from triage_v2 import calibration as cal  # noqa: E402
from triage_v2 import fairness  # noqa: E402
from triage_v2.config import REPORTS_DIR  # noqa: E402
from triage_v2.model import labels  # noqa: E402
from triage_v2.pipeline import load_analysis, load_cohorts, load_model, predict  # noqa: E402

LABELS = {"sex": "Sex", "age_band": "Age band", "race_group": "Race and ethnicity", "arrival": "Arrival", "site": "Yale ED"}


def groupings(df: pd.DataFrame, with_site: bool) -> dict[str, pd.Series]:
    g = {
        "sex": df["sex_male"].map({1.0: "male", 0.0: "female"}).fillna("missing"),
        "age_band": fairness.age_band(df["age"]),
        "race_group": df["race_group"].astype("string"),
        "arrival": df["arrival"].astype("string"),
    }
    if with_site:
        g["site"] = df["site"].astype("string")
    return g


def main() -> None:
    cfg = load_analysis()
    seed = cfg["seed"]
    mimic, yale, paths = load_cohorts()
    val = mimic[mimic["partition"] == "validation"]
    test = mimic[mimic["partition"] == "test"]
    out_dir = REPORTS_DIR / "fairness"
    out_dir.mkdir(parents=True, exist_ok=True)
    R = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "results": {}}

    models = [cfg["primary_model"]]
    if (Path(paths["work_dir"]) / "models" / f"{cfg['primary_model']}_missaug.ubj").exists():
        models.append(f"{cfg['primary_model']}_missaug")

    for name in models:
        clf, feats = load_model(paths, name)
        t = cal.fit_temperature(labels(val), predict(clf, val, feats))
        sets = [("yale", yale, cfg["bootstrap_reps_external"], True)]
        if not name.endswith("_missaug"):
            sets.insert(0, ("mimic_test", test, cfg["bootstrap_reps_internal"], False))
        for data_name, df, reps, with_site in sets:
            y = labels(df)
            p = cal.apply_temperature(predict(clf, df, feats), t)
            key = f"{name}|{data_name}"
            R["results"][key] = {"temperature": t, "overall": fairness.subgroup_table(y, p, pd.Series(["all"] * len(df)), reps, seed)[0],
                                 "groups": {g: fairness.subgroup_table(y, p, s, reps, seed) for g, s in groupings(df, with_site).items()}}
            print(f"done {key}", flush=True)

    (out_dir / "fairness_metrics.json").write_text(json.dumps(R, indent=2), encoding="utf-8")
    (out_dir / "fairness_summary.md").write_text(render(R), encoding="utf-8")
    print("Wrote reports/fairness/")


def _ci(row, k):
    v = row.get(k)
    if v is None:
        return "n/a"
    ci = row.get(f"{k}_ci95")
    return f"{v:.3f} ({ci[0]:.3f} to {ci[1]:.3f})" if ci else f"{v:.3f}"


def render(R: dict) -> str:
    L = ["# Subgroup and fairness checks (milestone 4)", "",
         f"Generated {R['generated_utc']}. Temperature-scaled probabilities. High acuity = ESI 1-2. "
         "Calibration-in-the-large = mean predicted P(ESI 1-2) minus observed rate (positive means over-estimation). "
         "95% bootstrap intervals. Groups under 200 visits are not reported.", ""]
    for key, e in R["results"].items():
        L += [f"## {key}", "", "| Group | n | n ESI 1-2 | High-acuity AUC | Under-triage | Critical under-triage | Calibration-in-the-large |",
              "|---|---|---|---|---|---|---|"]
        o = e["overall"]
        L.append(f"| all | {o['n']:,} | {o['n_high_acuity']:,} | {_ci(o, 'auc_high_acuity')} | {_ci(o, 'under_triage_rate')} | "
                 f"{_ci(o, 'critical_under_triage_rate')} | {_ci(o, 'calibration_in_the_large')} |")
        for g, rows in e["groups"].items():
            for r in rows:
                if "note" in r:
                    L.append(f"| {LABELS[g]}: {r['group']} | {r['n']:,} | | {r['note']} | | | |")
                    continue
                L.append(f"| {LABELS[g]}: {r['group']} | {r['n']:,} | {r['n_high_acuity']:,} | {_ci(r, 'auc_high_acuity')} | "
                         f"{_ci(r, 'under_triage_rate')} | {_ci(r, 'critical_under_triage_rate')} | {_ci(r, 'calibration_in_the_large')} |")
        L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
