"""Milestone 3: what changed between MIMIC-IV-ED and Yale, and how much of the
performance drop each change explains.

Parts:
  A. Descriptive shift: feature means (SMD), missingness, category mixes, ESI mix.
  B. Missingness mechanism: ESI mix by vitals missingness at each site, and the
     primary model's Yale results stratified by missingness.
  C. Missingness-augmented model: retrain on MIMIC with Yale's joint vitals
     missingness patterns imposed (pattern frequencies only, no Yale labels).
  D. Domain classifier: which features separate the sites.
  E. Decomposition: MIMIC test reweighted to Yale's ESI mix (label shift) and to
     Yale's covariates (covariate shift), against the observed Yale result and a
     model trained locally on Yale with the same features (ceiling).

Usage:  python scripts/run_shift.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from triage_v2 import metrics, model, shift  # noqa: E402
from triage_v2.config import REPORTS_DIR, load_experiment  # noqa: E402
from triage_v2.model import labels  # noqa: E402
from triage_v2.pipeline import load_analysis, load_cohorts, load_model, predict  # noqa: E402
from triage_v2.split import assign_partition  # noqa: E402

NUMERIC = ["heart_rate", "sbp", "dbp", "resp_rate", "spo2", "temperature", "age"]


def evals(y, prob, w=None, reps=0, seed=0) -> dict:
    """Key metrics, optionally weighted. Bootstrap CI for weighted AUC if reps>0."""
    lab = list(range(5))
    hi = y <= 1
    out = {
        "n": int(len(y)),
        "auc_ovr_weighted": float(roc_auc_score(y, prob, multi_class="ovr", average="weighted", labels=lab, sample_weight=w)),
        "auc_ovr_macro": float(roc_auc_score(y, prob, multi_class="ovr", average="macro", labels=lab, sample_weight=w)),
        "auc_high_acuity": float(roc_auc_score(hi, prob[:, 0] + prob[:, 1], sample_weight=w)),
        "predicted_esi1_share": float(np.average(prob.argmax(1) == 0, weights=w)),
        "true_esi1_share": float(np.average(y == 0, weights=w)),
        "mean_p_esi1": float(np.average(prob[:, 0], weights=w)),
        "under_triage_rate": float(np.average(prob.argmax(1) > y, weights=w)),
    }
    if w is None:
        out["ece_top_label"] = metrics.expected_calibration_error(y, prob)
    if reps:
        rng = np.random.default_rng(seed)
        d = []
        for _ in range(reps):
            i = rng.integers(0, len(y), len(y))
            if len(np.unique(y[i])) == 5:
                d.append(roc_auc_score(y[i], prob[i], multi_class="ovr", average="weighted", labels=lab,
                                       sample_weight=None if w is None else w[i]))
        out["auc_ovr_weighted_ci95"] = [float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))]
    return out


def esi_mix(y: np.ndarray) -> list[float]:
    return (np.bincount(y, minlength=5) / max(len(y), 1)).round(4).tolist()


def main() -> None:
    cfg = load_analysis()
    exp = load_experiment()
    seed = cfg["seed"]
    mimic, yale, paths = load_cohorts()
    out_dir = REPORTS_DIR / "shift"
    out_dir.mkdir(parents=True, exist_ok=True)
    train = mimic[mimic["partition"] == "train"]
    val = mimic[mimic["partition"] == "validation"]
    test = mimic[mimic["partition"] == "test"]
    name = cfg["primary_model"]
    clf, feats = load_model(paths, name)
    R: dict = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "model": name, "features": feats}

    # ---- A. Descriptive shift ---------------------------------------------
    R["A_descriptive"] = {
        "smd_mimic_train_minus_yale": {c: round(shift.smd(train[c], yale[c]), 3) for c in NUMERIC},
        "missing_fraction": {c: {"mimic": round(float(train[c].isna().mean()), 4), "yale": round(float(yale[c].isna().mean()), 4)}
                             for c in NUMERIC},
        "all_vitals_missing": {"mimic": round(float(train[shift.VITALS].isna().all(axis=1).mean()), 4),
                               "yale": round(float(yale[shift.VITALS].isna().all(axis=1).mean()), 4)},
        "any_vital_missing": {"mimic": round(float(train[shift.VITALS].isna().any(axis=1).mean()), 4),
                              "yale": round(float(yale[shift.VITALS].isna().any(axis=1).mean()), 4)},
        "total_variation": {c: round(shift.total_variation(train[c], yale[c]), 4) for c in ["cc", "arrival", "sex_male"]},
        "esi_mix": {"mimic_train": esi_mix(labels(train)), "yale": esi_mix(labels(yale))},
    }
    print("A done", flush=True)

    # ---- B. Missingness mechanism -------------------------------------------
    def strata(df):
        allm = df[shift.VITALS].isna().all(axis=1)
        anym = df[shift.VITALS].isna().any(axis=1)
        return {"complete": ~anym, "some_missing": anym & ~allm, "all_missing": allm}

    py = predict(clf, yale, feats)
    yy = labels(yale)
    B = {"esi_mix_by_missingness": {}, "primary_model_on_yale_by_missingness": {}}
    for site, df in [("mimic_train", train), ("yale", yale)]:
        B["esi_mix_by_missingness"][site] = {k: {"n": int(m.sum()), "esi_mix": esi_mix(labels(df[m.to_numpy()]))}
                                             for k, m in strata(df).items()}
    for k, m in strata(yale).items():
        m = m.to_numpy()
        if m.sum() > 1000:
            B["primary_model_on_yale_by_missingness"][k] = evals(yy[m], py[m])
    R["B_missingness"] = B
    print("B done", flush=True)

    # ---- C. Missingness-augmented model -------------------------------------
    patterns = shift.missing_pattern_freq(yale)
    R["C_yale_missingness_patterns_top"] = {k: round(float(v), 4) for k, v in patterns.head(8).items()}
    tr_aug = shift.augment_missingness(train, patterns, seed)
    va_aug = shift.augment_missingness(val, patterns, seed + 1)
    te_aug = shift.augment_missingness(test, patterns, seed + 2)
    clf_aug = model.fit(tr_aug, va_aug, feats, exp["model"], seed)
    clf_aug.save_model(Path(paths["work_dir"]) / "models" / f"{name}_missaug.ubj")
    pt, pt_aug_in = predict(clf, test, feats), predict(clf, te_aug, feats)
    pa_t, pa_ta, pa_y = predict(clf_aug, test, feats), predict(clf_aug, te_aug, feats), predict(clf_aug, yale, feats)
    yt = labels(test)
    R["C_missingness_augmented"] = {
        "pattern_order": shift.VITALS,
        "primary": {"mimic_test": evals(yt, pt), "mimic_test_with_yale_missingness": evals(yt, pt_aug_in), "yale": evals(yy, py)},
        "augmented": {"mimic_test": evals(yt, pa_t), "mimic_test_with_yale_missingness": evals(yt, pa_ta), "yale": evals(yy, pa_y)},
        "augmented_on_yale_by_missingness": {k: evals(yy[m.to_numpy()], pa_y[m.to_numpy()]) for k, m in strata(yale).items()
                                             if m.sum() > 1000},
    }
    print("C done", flush=True)

    # ---- D. Domain classifier -------------------------------------------------
    n_dc = cfg["domain_classifier_n_per_domain"]
    dc, dinfo = shift.domain_classifier(train, yale, feats, seed, n_dc)
    _, dinfo_aug = shift.domain_classifier(tr_aug, yale, feats, seed, n_dc)
    no_vitals = [f for f in feats if f not in shift.VITALS]
    _, dinfo_nov = shift.domain_classifier(train, yale, no_vitals, seed, n_dc)
    R["D_domain_classifier"] = {"all_features": dinfo, "after_missingness_augmentation": dinfo_aug,
                                "without_vitals": dinfo_nov}
    print("D done", flush=True)

    # ---- E. Decomposition -------------------------------------------------------
    src_prior = np.bincount(labels(train), minlength=5) / len(train)
    tgt_prior = np.bincount(yy, minlength=5) / len(yy)
    w_label = (tgt_prior / src_prior)[yt]
    w_cov = shift.importance_weights(dc, test, feats)

    # Yale local ceiling: same features and settings, row-level split of Yale.
    s = cfg["yale_local_split"]
    ypart = assign_partition(pd.Series(np.arange(len(yale))), "yale-local", s["train"], s["validation"]).to_numpy()
    y_tr, y_va, y_te = yale[ypart == "train"], yale[ypart == "validation"], yale[ypart == "test"]
    clf_local = model.fit(y_tr, y_va, feats, exp["model"], seed)
    yte = labels(y_te)
    reps = cfg["bootstrap_reps_external"]
    R["E_decomposition"] = {
        "effective_sample_size_covariate_weights": round(shift.effective_sample_size(w_cov), 1),
        "rows": {
            "1_mimic_test_internal": evals(yt, pt, reps=reps, seed=seed),
            "2_mimic_test_reweighted_to_yale_esi_mix": evals(yt, pt, w_label),
            "3_mimic_test_reweighted_to_yale_covariates": evals(yt, pt, w_cov),
            "4_mimic_test_with_yale_missingness": evals(yt, pt_aug_in, reps=reps, seed=seed),
            "5_yale_test_split_transported_model": evals(yte, predict(clf, y_te, feats), reps=reps, seed=seed),
            "6_yale_test_split_augmented_model": evals(yte, predict(clf_aug, y_te, feats), reps=reps, seed=seed),
            "7_yale_test_split_local_model": evals(yte, predict(clf_local, y_te, feats), reps=reps, seed=seed),
            "8_mimic_test_yale_local_model_reverse": evals(yt, predict(clf_local, test, feats), reps=reps, seed=seed),
        },
        "local_model_gain_importance": {k: round(v, 2) for k, v in sorted(
            clf_local.get_booster().get_score(importance_type="gain").items(), key=lambda kv: -kv[1])},
        "transported_model_gain_importance": {k: round(v, 2) for k, v in sorted(
            clf.get_booster().get_score(importance_type="gain").items(), key=lambda kv: -kv[1])},
    }
    print("E done", flush=True)

    (out_dir / "shift_metrics.json").write_text(json.dumps(R, indent=2), encoding="utf-8")
    (out_dir / "shift_summary.md").write_text(render(R), encoding="utf-8")
    print("Wrote reports/shift/")


def render(R: dict) -> str:
    A, B, C, D, E = R["A_descriptive"], R["B_missingness"], R["C_missingness_augmented"], R["D_domain_classifier"], R["E_decomposition"]
    L = ["# Dataset shift analysis (milestone 3)", "", f"Generated {R['generated_utc']}. Model: {R['model']} ({', '.join(R['features'])}).", "",
         "## A. What differs between the sites", "",
         "| Feature | SMD (MIMIC - Yale) | Missing MIMIC | Missing Yale |", "|---|---|---|---|"]
    for c, v in A["smd_mimic_train_minus_yale"].items():
        L.append(f"| {c} | {v:.3f} | {A['missing_fraction'][c]['mimic']:.3f} | {A['missing_fraction'][c]['yale']:.3f} |")
    L += ["", f"All six vitals missing: MIMIC {A['all_vitals_missing']['mimic']:.3f}, Yale {A['all_vitals_missing']['yale']:.3f}. "
          f"Any vital missing: MIMIC {A['any_vital_missing']['mimic']:.3f}, Yale {A['any_vital_missing']['yale']:.3f}.",
          f"Total variation distance: complaint {A['total_variation']['cc']:.3f}, arrival {A['total_variation']['arrival']:.3f}, sex {A['total_variation']['sex_male']:.3f}.",
          f"ESI mix (1 to 5): MIMIC train {A['esi_mix']['mimic_train']}, Yale {A['esi_mix']['yale']}.", "",
          "## B. Missing vitals and ESI", "", "| Site | Vitals | n | ESI mix (1 to 5) |", "|---|---|---|---|"]
    for site, d in B["esi_mix_by_missingness"].items():
        for k, v in d.items():
            L.append(f"| {site} | {k} | {v['n']:,} | {v['esi_mix']} |")
    L += ["", "Primary model on Yale, by vitals missingness:", "",
          "| Vitals | n | AUC weighted | High-acuity AUC | Predicted ESI 1 | True ESI 1 | ECE |", "|---|---|---|---|---|---|---|"]
    for k, m in B["primary_model_on_yale_by_missingness"].items():
        L.append(f"| {k} | {m['n']:,} | {m['auc_ovr_weighted']:.3f} | {m['auc_high_acuity']:.3f} | {m['predicted_esi1_share']:.3f} | {m['true_esi1_share']:.3f} | {m['ece_top_label']:.3f} |")
    L += ["", "## C. Missingness-augmented model", "",
          "| Model | Data | AUC weighted | High-acuity AUC | Predicted ESI 1 | True ESI 1 | ECE |", "|---|---|---|---|---|---|---|"]
    for mod in ["primary", "augmented"]:
        for k, m in C[mod].items():
            L.append(f"| {mod} | {k} | {m['auc_ovr_weighted']:.3f} | {m['auc_high_acuity']:.3f} | {m['predicted_esi1_share']:.3f} | {m['true_esi1_share']:.3f} | {m['ece_top_label']:.3f} |")
    L += ["", "## D. Domain classifier (MIMIC vs Yale)", ""]
    for k, d in D.items():
        top = ", ".join(f"{f} {s:.2f}" for f, s in list(d["gain_share"].items())[:5])
        L.append(f"- {k}: AUC {d['auc']:.3f}. Largest gain shares: {top}.")
    L += ["", "## E. Decomposition of the performance drop", "",
          f"Effective sample size of covariate weights: {E['effective_sample_size_covariate_weights']:,}.", "",
          "| Setting | n | AUC weighted (95% CI) | AUC macro | High-acuity AUC | Predicted ESI 1 | True ESI 1 |", "|---|---|---|---|---|---|---|"]
    for k, m in E["rows"].items():
        ci = m.get("auc_ovr_weighted_ci95")
        a = f"{m['auc_ovr_weighted']:.3f}" + (f" ({ci[0]:.3f} to {ci[1]:.3f})" if ci else "")
        L.append(f"| {k} | {m['n']:,} | {a} | {m['auc_ovr_macro']:.3f} | {m['auc_high_acuity']:.3f} | {m['predicted_esi1_share']:.3f} | {m['true_esi1_share']:.3f} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
