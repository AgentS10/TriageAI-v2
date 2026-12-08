"""Milestone 2: calibration and recalibration.

Recalibration maps (temperature scaling, per-class isotonic) are fitted on
the MIMIC validation partition only, then applied unchanged to the MIMIC test
partition and to the Yale data. For Yale we also apply a label-shift (prior)
correction: once with priors estimated from unlabelled Yale predictions (EM,
deployable), and once with the true Yale ESI mix (oracle, for reference only).

Usage:  python scripts/run_calibration.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from triage_v2 import calibration as cal  # noqa: E402
from triage_v2 import metrics  # noqa: E402
from triage_v2.config import REPORTS_DIR  # noqa: E402
from triage_v2.model import labels  # noqa: E402
from triage_v2.pipeline import load_analysis, load_cohorts, load_model, predict  # noqa: E402

COLORS = {"uncalibrated": "#4d4d4d", "temperature": "#1f77b4", "isotonic": "#d62728",
          "temperature+EM prior": "#2ca02c", "temperature+oracle prior": "#9467bd"}


def summarise(y, prob, cfg, reps, seed):
    m = metrics.point_metrics(y, prob, cfg["ece_bins"])
    m["ci95"] = metrics.bootstrap_ci(y, prob, reps, seed, cfg["ece_bins"], keys=metrics.CHEAP_KEYS)
    return m


def plot(variants: dict, y: np.ndarray, title: str, path: Path, n_bins: int) -> None:
    fig, axes = plt.subplots(1, 5, figsize=(20, 4.2), sharey=True)
    for k, ax in enumerate(axes):
        ax.plot([0, 1], [0, 1], color="#bbbbbb", lw=1, ls="--")
        for name, prob in variants.items():
            bins = cal.reliability_bins((y == k).astype(float), prob[:, k], n_bins)
            xs = [b["mean_predicted"] for b in bins if b["n"] >= 50]
            ys = [b["observed"] for b in bins if b["n"] >= 50]
            ax.plot(xs, ys, marker="o", ms=3, lw=1.2, color=COLORS[name], label=name)
        ax.set_title(f"ESI {k + 1}")
        ax.set_xlabel("Predicted probability")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
    axes[0].set_ylabel("Observed frequency")
    axes[-1].legend(fontsize=8, loc="upper left")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> None:
    cfg = load_analysis()
    seed = cfg["seed"]
    mimic, yale, paths = load_cohorts()
    out_dir = REPORTS_DIR / "calibration"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "models": {}}

    for name in [cfg["primary_model"], cfg["comparison_model"]]:
        clf, feats = load_model(paths, name)
        val = mimic[mimic["partition"] == "validation"]
        test = mimic[mimic["partition"] == "test"]
        yv, yt, yy = labels(val), labels(test), labels(yale)
        pv, pt, py = predict(clf, val, feats), predict(clf, test, feats), predict(clf, yale, feats)

        t = cal.fit_temperature(yv, pv)
        iso = cal.IsotonicOvR().fit(yv, pv)
        src_prior = np.bincount(labels(mimic[mimic["partition"] == "train"]), minlength=5) / (mimic["partition"] == "train").sum()
        py_t = cal.apply_temperature(py, t)
        em_prior = cal.em_target_prior(py_t, src_prior)
        true_prior = np.bincount(yy, minlength=5) / len(yy)

        internal = {"uncalibrated": pt, "temperature": cal.apply_temperature(pt, t), "isotonic": iso.transform(pt)}
        external = {"uncalibrated": py, "temperature": py_t, "isotonic": iso.transform(py),
                    "temperature+EM prior": cal.prior_shift(py_t, src_prior, em_prior),
                    "temperature+oracle prior": cal.prior_shift(py_t, src_prior, true_prior)}
        entry = {
            "features": feats,
            "temperature": t,
            "source_prior_train": src_prior.round(4).tolist(),
            "yale_prior_em_estimate": em_prior.round(4).tolist(),
            "yale_prior_true": true_prior.round(4).tolist(),
            "internal_test": {k: summarise(yt, v, cfg, cfg["bootstrap_reps_internal"], seed) for k, v in internal.items()},
            "external_yale": {k: summarise(yy, v, cfg, cfg["bootstrap_reps_external"], seed) for k, v in external.items()},
        }
        results["models"][name] = entry
        plot(internal, yt, f"{name}: MIMIC-IV-ED test (n={len(yt):,})", out_dir / f"reliability_{name}_internal.png", cfg["ece_bins"])
        plot(external, yy, f"{name}: Yale external (n={len(yy):,})", out_dir / f"reliability_{name}_external.png", cfg["ece_bins"])
        print(f"[{name}] T={t:.3f} EM prior={em_prior.round(3)} true={true_prior.round(3)}", flush=True)

    (out_dir / "calibration_metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out_dir / "calibration_summary.md").write_text(render(results), encoding="utf-8")
    print("Wrote reports/calibration/")


def _f(m, k):
    v = m.get(k)
    if v is None:
        return "n/a"
    ci = m.get("ci95", {}).get(k)
    return f"{v:.3f} ({ci['lo']:.3f} to {ci['hi']:.3f})" if ci else f"{v:.3f}"


def render(r: dict) -> str:
    L = ["# Calibration (milestone 2)", "",
         f"Generated {r['generated_utc']}. Recalibration fitted on the MIMIC validation partition only. "
         "95% bootstrap intervals (200 resamples internal, 100 external). AUCs are point estimates "
         "(see baseline for their intervals). 'Oracle prior' uses the true Yale ESI mix and is a "
         "reference, not a deployable method.", ""]
    for name, e in r["models"].items():
        L += [f"## {name}", "",
              f"Temperature T = {e['temperature']:.3f}. Training ESI mix {e['source_prior_train']}; "
              f"Yale true {e['yale_prior_true']}; Yale estimated by EM without labels {e['yale_prior_em_estimate']}.", "",
              "| Data | Method | ECE top-label | ECE classwise | Brier | Log loss | AUC weighted | Under-triage | Critical under-triage | Predicted ESI 1 share |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for label, key in [("MIMIC test", "internal_test"), ("Yale", "external_yale")]:
            for meth, m in e[key].items():
                L.append(f"| {label} | {meth} | {_f(m, 'ece_top_label')} | {m['ece_classwise']:.3f} | {_f(m, 'brier_multiclass')} | "
                         f"{m['log_loss']:.3f} | {m['auc_ovr_weighted']:.3f} | {_f(m, 'under_triage_rate')} | "
                         f"{_f(m, 'critical_under_triage_rate')} | {m['predicted_distribution']['ESI-1']:.3f} |")
        L += ["", f"![internal](reliability_{name}_internal.png)", "", f"![external](reliability_{name}_external.png)", ""]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
