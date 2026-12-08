"""Milestone 1: baseline re-run with honest features.

Trains one XGBoost model per feature set on the MIMIC-IV-ED train partition
(early stopping on validation), evaluates on the held-out MIMIC test
partition, and evaluates the harmonised models on the Yale data without
any retraining. No calibration yet (milestone 2).

Models are saved to <work_dir>/models/ (outside the repo: models derived
from MIMIC are treated as sensitive under PhysioNet guidance).
Aggregate metrics go to reports/baseline/.

Usage:  python scripts/run_baseline.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from triage_v2 import metrics, model  # noqa: E402
from triage_v2.config import REPORTS_DIR, experiment_hash, load_experiment, load_paths  # noqa: E402

EXTERNAL_SETS = {"harmonised", "harmonised_no_meds", "harmonised_no_age"}


def evaluate(y, prob, exp, seed) -> dict:
    ev = exp["evaluation"]
    out = metrics.point_metrics(y, prob, ev["ece_bins"])
    out["ci95"] = metrics.bootstrap_ci(y, prob, ev["bootstrap_reps"], seed, ev["ece_bins"])
    return out


def main() -> None:
    paths = load_paths()
    exp = load_experiment()
    seed = exp["seed"]
    cdir = paths["work_dir"] / "cohorts"
    mdir = paths["work_dir"] / "models"
    mdir.mkdir(parents=True, exist_ok=True)
    rdir = REPORTS_DIR / "baseline"
    rdir.mkdir(parents=True, exist_ok=True)

    mimic = pd.read_parquet(cdir / "mimic.parquet")
    yale = pd.read_parquet(cdir / "yale.parquet")
    train = mimic[mimic["partition"] == "train"]
    val = mimic[mimic["partition"] == "validation"]
    test = mimic[mimic["partition"] == "test"]

    results = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "experiment_hash": experiment_hash(),
        "n": {"train": len(train), "validation": len(val), "test": len(test), "yale": len(yale)},
        "models": {},
    }
    for name, feats in exp["feature_sets"].items():
        used, dropped = model.usable_features(train, feats)
        print(f"[{name}] features={used} dropped={dropped}", flush=True)
        clf = model.fit(train, val, used, exp["model"], seed)
        clf.save_model(mdir / f"{name}.ubj")
        entry = {
            "features": used,
            "dropped_no_information": dropped,
            "best_iteration": int(clf.best_iteration),
            "internal_test": evaluate(model.labels(test), model.predict_proba(clf, test, used), exp, seed),
        }
        imp = clf.get_booster().get_score(importance_type="gain")
        entry["gain_importance"] = {k: round(v, 3) for k, v in sorted(imp.items(), key=lambda kv: -kv[1])}
        if name in EXTERNAL_SETS:
            entry["external_yale"] = evaluate(model.labels(yale), model.predict_proba(clf, yale, used), exp, seed)
            entry["external_yale_by_site"] = {
                site: metrics.point_metrics(model.labels(g), model.predict_proba(clf, g, used), exp["evaluation"]["ece_bins"])
                for site, g in yale.groupby("site")
            }
        results["models"][name] = entry
        it = entry["internal_test"]
        msg = f"  internal AUC(w)={it['auc_ovr_weighted']:.3f} [{it['ci95']['auc_ovr_weighted']['lo']:.3f}-{it['ci95']['auc_ovr_weighted']['hi']:.3f}]"
        if "external_yale" in entry:
            ex = entry["external_yale"]
            msg += f"  external AUC(w)={ex['auc_ovr_weighted']:.3f} [{ex['ci95']['auc_ovr_weighted']['lo']:.3f}-{ex['ci95']['auc_ovr_weighted']['hi']:.3f}]"
        print(msg, flush=True)

    (rdir / "baseline_metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (rdir / "baseline_summary.md").write_text(render_markdown(results), encoding="utf-8")
    print("Wrote reports/baseline/")


def _fmt(m: dict, key: str) -> str:
    v = m.get(key)
    if v is None:
        return "n/a"
    ci = m.get("ci95", {}).get(key)
    return f"{v:.3f} ({ci['lo']:.3f} to {ci['hi']:.3f})" if ci else f"{v:.3f}"


def render_markdown(r: dict) -> str:
    lines = [
        "# Baseline re-run (milestone 1)",
        "",
        f"Generated {r['generated_utc']}, experiment config hash `{r['experiment_hash']}`.",
        f"MIMIC-IV-ED patient-level split: train {r['n']['train']:,}, validation {r['n']['validation']:,}, "
        f"test {r['n']['test']:,} visits. External: Yale {r['n']['yale']:,} visits.",
        "",
        "Uncalibrated XGBoost. Values are point estimates with 95% bootstrap intervals "
        "(200 resamples of visits).",
        "",
        "| Model | Data | AUC weighted | AUC macro | Macro F1 | Under-triage | Critical under-triage (ESI 1-2 to 3-5) | Brier | ECE |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, e in r["models"].items():
        for label, key in [("MIMIC test", "internal_test"), ("Yale external", "external_yale")]:
            if key not in e:
                continue
            m = e[key]
            lines.append(
                f"| {name} | {label} | {_fmt(m, 'auc_ovr_weighted')} | {_fmt(m, 'auc_ovr_macro')} | {_fmt(m, 'f1_macro')} | "
                f"{_fmt(m, 'under_triage_rate')} | {_fmt(m, 'critical_under_triage_rate')} | {_fmt(m, 'brier_multiclass')} | {_fmt(m, 'ece_top_label')} |"
            )
    lines += ["", "## Features used", ""]
    for name, e in r["models"].items():
        dropped = ", ".join(e["dropped_no_information"]) or "none"
        lines.append(f"- **{name}**: {', '.join(e['features'])}. Dropped (no information in training data): {dropped}.")
    lines += ["", "## Predicted class distribution vs recall (ESI 1 to 5)", ""]
    for name, e in r["models"].items():
        for label, key in [("MIMIC test", "internal_test"), ("Yale external", "external_yale")]:
            if key in e:
                m = e[key]
                rec = " / ".join("n/a" if v is None else f"{v:.2f}" for v in m["recall_per_class"].values())
                dist = " / ".join(f"{v:.2f}" for v in m["predicted_distribution"].values())
                lines.append(f"- {name}, {label}: recall {rec}; share predicted {dist}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
