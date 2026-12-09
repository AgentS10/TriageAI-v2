"""Follow-up analyses after milestone 5.

A. Decision thresholds for high acuity (ESI 1-2). Choose thresholds on
   P(ESI 1)+P(ESI 2) that reach a target sensitivity on the MIMIC validation
   partition, then see what that rule does on the MIMIC test set and at Yale
   (and per Yale ED). Compare with the threshold Yale would need locally.
B. Case-mix-adjusted subgroup differences. Among nurse-labelled ESI 1-2
   visits, model the chance that the 90%-sensitivity rule misses the visit,
   by sex, age band, race and ethnicity and arrival, unadjusted and adjusted
   for each other plus complaint and missing vitals (logistic regression).
C. Admission as a second outcome. Where nurse and model disagree about high
   acuity, how often was the patient admitted? And how well do the nurse's
   ESI and the model's score each rank admission, overall and by race and
   ethnicity? Admission is itself a care decision, so it is a check on the
   labels, not a gold standard.

Usage:  python scripts/run_followup.py
"""
from __future__ import annotations

import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from triage_v2 import calibration as cal  # noqa: E402
from triage_v2 import fairness, followup, shift  # noqa: E402
from triage_v2.config import REPORTS_DIR  # noqa: E402
from triage_v2.model import labels  # noqa: E402
from triage_v2.pipeline import load_analysis, load_cohorts, load_model, predict  # noqa: E402

TARGETS = [0.85, 0.90, 0.95]


def high_score(clf, feats, df, t):
    p = cal.apply_temperature(predict(clf, df, feats), t)
    return p[:, 0] + p[:, 1]


def logit_or(df: pd.DataFrame, formula: str, terms: list[str]) -> dict:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = smf.logit(formula, data=df).fit(disp=0, maxiter=200)
    ci = fit.conf_int()
    out = {}
    for name in fit.params.index:
        if any(name.startswith(f"C({t}") for t in terms):
            out[name] = {"or": float(np.exp(fit.params[name])), "ci95": [float(np.exp(ci.loc[name, 0])), float(np.exp(ci.loc[name, 1]))],
                         "p": float(fit.pvalues[name])}
    return out


def main() -> None:
    cfg = load_analysis()
    seed = cfg["seed"]
    reps = cfg["bootstrap_reps_external"]
    mimic, yale, paths = load_cohorts()
    val = mimic[mimic["partition"] == "validation"]
    test = mimic[mimic["partition"] == "test"]
    out_dir = REPORTS_DIR / "followup"
    out_dir.mkdir(parents=True, exist_ok=True)
    R: dict = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}

    # ---- A. Thresholds --------------------------------------------------------
    A = {}
    scores = {}
    for name in [cfg["primary_model"], f"{cfg['primary_model']}_missaug"]:
        clf, feats = load_model(paths, name)
        t = cal.fit_temperature(labels(val), predict(clf, val, feats))
        sv, st, sy = high_score(clf, feats, val, t), high_score(clf, feats, test, t), high_score(clf, feats, yale, t)
        scores[name] = {"test": st, "yale": sy}
        hv, ht, hy = labels(val) <= 1, labels(test) <= 1, labels(yale) <= 1
        rows = []
        for target in TARGETS:
            thr = followup.threshold_for_sensitivity(hv, sv, target)
            row = {"target_sensitivity": target, "threshold_from_mimic_validation": thr}
            for lab, y, s in [("mimic_test", ht, st), ("yale", hy, sy)]:
                row[lab] = followup.binary_at_threshold(y, s, thr)
                row[lab]["ci95"] = followup.bootstrap_binary(y, s, thr, reps, seed)
            row["yale_by_ed"] = {site: followup.binary_at_threshold(hy[m], sy[m], thr)
                                 for site in sorted(yale["site"].unique()) for m in [(yale["site"] == site).to_numpy()]}
            local_thr = followup.threshold_for_sensitivity(hy, sy, target)
            row["yale_local_threshold"] = {"threshold": local_thr, **followup.binary_at_threshold(hy, sy, local_thr)}
            rows.append(row)
        A[name] = rows
        print(f"A {name} done", flush=True)
    R["A_thresholds"] = A

    # ---- B. Adjusted odds of a missed high-acuity visit -------------------------
    name = cfg["primary_model"]
    clf, feats = load_model(paths, name)
    t90 = [r for r in A[name] if r["target_sensitivity"] == 0.90][0]["threshold_from_mimic_validation"]
    B = {"threshold": t90, "outcome": "nurse ESI 1-2 visit scored below the 90%-sensitivity threshold"}
    terms = ["sex", "age_band", "race", "arrival"]
    for lab, df, s in [("mimic_test", test, scores[name]["test"]), ("yale", yale, scores[name]["yale"])]:
        hi = (labels(df) <= 1)
        d = pd.DataFrame({
            "miss": (s < t90)[hi].astype(int),
            "sex": df["sex_male"].map({1.0: "male", 0.0: "female"}).to_numpy()[hi],
            "age_band": fairness.age_band(df["age"]).to_numpy()[hi],
            "race": df["race_group"].astype("string").to_numpy()[hi],
            "arrival": df["arrival"].astype("string").to_numpy()[hi],
            "cc": df["cc"].astype("string").to_numpy()[hi],
            "vitals_all_missing": df[shift.VITALS].isna().all(axis=1).astype(int).to_numpy()[hi],
        }).dropna(subset=["sex"])
        refs = {"sex": "male", "age_band": "45-64", "race": "white", "arrival": "ambulance"}
        ref = {k: f"C({k}, Treatment(reference='{v}'))" for k, v in refs.items()}
        unadj = {}
        for k in refs:
            unadj.update(logit_or(d, f"miss ~ {ref[k]}", [k]))
        adj = logit_or(d, "miss ~ " + " + ".join(ref.values()) + " + C(cc) + vitals_all_missing", terms)
        B[lab] = {"n": int(len(d)), "miss_rate": float(d["miss"].mean()), "unadjusted": unadj, "adjusted": adj}
        print(f"B {lab} done", flush=True)
    R["B_adjusted_odds"] = B

    # ---- C. Admission check -------------------------------------------------------
    C = {"threshold": t90}
    for lab, df, s in [("mimic_test", test, scores[name]["test"]), ("yale", yale, scores[name]["yale"])]:
        y = labels(df)
        adm = df["admitted"].to_numpy(dtype=float)
        cells = followup.disagreement_cells(y <= 1, s >= t90)
        known = ~np.isnan(adm)
        race = df["race_group"].astype("string").reset_index(drop=True)
        auc_rows = {}
        for g in ["all"] + sorted(race[known].unique()):
            m = known & ((race == g).to_numpy() if g != "all" else True)
            if m.sum() < 500 or len(np.unique(adm[m])) < 2:
                continue
            auc_rows[g] = {"n": int(m.sum()),
                           "auc_nurse_esi": float(roc_auc_score(adm[m], -y[m])),
                           "auc_model_score": float(roc_auc_score(adm[m], s[m]))}
        C[lab] = {
            "admitted_known": int(known.sum()),
            "cells": followup.admission_table(cells, adm),
            "cells_by_race": followup.admission_table(cells, adm, race, min_n=100),
            "admission_auc": auc_rows,
        }
        print(f"C {lab} done", flush=True)
    R["C_admission"] = C

    (out_dir / "followup_metrics.json").write_text(json.dumps(R, indent=2), encoding="utf-8")
    (out_dir / "followup_summary.md").write_text(render(R), encoding="utf-8")
    print("Wrote reports/followup/")


def _ci(m, k):
    ci = m.get("ci95", {}).get(k)
    return f"{m[k]:.3f} ({ci[0]:.3f} to {ci[1]:.3f})" if ci else f"{m[k]:.3f}"


def render(R: dict) -> str:
    L = ["# Follow-up analyses", "", f"Generated {R['generated_utc']}.", "",
         "## A. High-acuity decision thresholds", "",
         "Threshold on P(ESI 1)+P(ESI 2), chosen on MIMIC validation data for a target sensitivity, then applied unchanged.", ""]
    for name, rows in R["A_thresholds"].items():
        L += [f"### {name}", "", "| Target | Data | Sensitivity | Specificity | PPV | Flagged |", "|---|---|---|---|---|---|"]
        for r in rows:
            for lab in ["mimic_test", "yale"]:
                m = r[lab]
                L.append(f"| {r['target_sensitivity']:.2f} | {lab} | {_ci(m, 'sensitivity')} | {_ci(m, 'specificity')} | {_ci(m, 'ppv')} | {m['flagged_fraction']:.3f} |")
            for site, m in r["yale_by_ed"].items():
                L.append(f"| {r['target_sensitivity']:.2f} | {site} | {m['sensitivity']:.3f} | {m['specificity']:.3f} | {m['ppv']:.3f} | {m['flagged_fraction']:.3f} |")
            loc = r["yale_local_threshold"]
            L.append(f"| {r['target_sensitivity']:.2f} | yale, threshold refit at Yale (reference) | {loc['sensitivity']:.3f} | {loc['specificity']:.3f} | {loc['ppv']:.3f} | {loc['flagged_fraction']:.3f} |")
        L.append("")
    B = R["B_adjusted_odds"]
    L += ["## B. Odds of a missed high-acuity visit, unadjusted and adjusted", "",
          f"Outcome: {B['outcome']} (threshold {B['threshold']:.3f}). Adjusted models include sex, age band, race and ethnicity, "
          "arrival, complaint category and all-vitals-missing. References: male, 45-64, white, ambulance.", ""]
    for lab in ["mimic_test", "yale"]:
        b = B[lab]
        L += [f"### {lab} (n = {b['n']:,} ESI 1-2 visits, miss rate {b['miss_rate']:.3f})", "",
              "| Term | Unadjusted OR (95% CI) | Adjusted OR (95% CI) |", "|---|---|---|"]
        for k, v in b["unadjusted"].items():
            a = b["adjusted"].get(k)
            label = k.split("[T.")[-1].rstrip("]")
            group = k.split(",")[0].replace("C(", "")
            adj = f"{a['or']:.2f} ({a['ci95'][0]:.2f} to {a['ci95'][1]:.2f})" if a else "n/a"
            L.append(f"| {group}: {label} | {v['or']:.2f} ({v['ci95'][0]:.2f} to {v['ci95'][1]:.2f}) | {adj} |")
        L.append("")
    C = R["C_admission"]
    L += ["## C. Admission where nurse and model disagree", "",
          f"High acuity by the nurse = ESI 1-2. High acuity by the model = score at or above {C['threshold']:.3f} (90% sensitivity rule). "
          "Admission rate among visits ending in admission or discharge home, with Wilson 95% intervals.", ""]
    for lab in ["mimic_test", "yale"]:
        c = C[lab]
        L += [f"### {lab}", "", "| Group | Cell | n | Admitted |", "|---|---|---|---|"]
        for r in c["cells"] + c["cells_by_race"]:
            if "note" in r:
                continue
            L.append(f"| {r['group']} | {r['cell']} | {r['n']:,} | {r['admitted_rate']:.3f} ({r['ci95'][0]:.3f} to {r['ci95'][1]:.3f}) |")
        L += ["", "| Group | n | AUC for admission: nurse ESI | AUC for admission: model score |", "|---|---|---|---|"]
        for g, a in c["admission_auc"].items():
            L.append(f"| {g} | {a['n']:,} | {a['auc_nurse_esi']:.3f} | {a['auc_model_score']:.3f} |")
        L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
