"""Complaint-level error analysis of missed high-acuity visits.

Among nurse-labelled ESI 1-2 visits, a "miss" is a score P(ESI 1)+P(ESI 2)
below the 90%-sensitivity threshold set on MIMIC validation data (primary
model, temperature-scaled). For each comparison (women vs men, age 18-44 vs
45-64, walk-in vs ambulance) at each site:

- miss rate by chief-complaint category in each group (cells under 50
  visits suppressed), and
- a Kitagawa decomposition of the gap in miss rate into a part due to a
  different complaint mix and a part due to different miss rates within the
  same complaints.

Also reports the triage vital signs of missed and caught high-acuity visits
(medians), to show what the model saw.

Usage:  python scripts/run_error_analysis.py   (after run_followup.py)
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from triage_v2 import calibration as cal  # noqa: E402
from triage_v2 import fairness, shift  # noqa: E402
from triage_v2.config import REPORTS_DIR  # noqa: E402
from triage_v2.model import labels  # noqa: E402
from triage_v2.pipeline import load_analysis, load_cohorts, load_model, predict  # noqa: E402

MIN_CELL = 50


def kitagawa(rate_a: pd.Series, mix_a: pd.Series, rate_b: pd.Series, mix_b: pd.Series) -> dict:
    """Split overall rate difference (a - b) into composition and rate parts."""
    idx = mix_a.index.union(mix_b.index)
    ra, rb = rate_a.reindex(idx).fillna(0), rate_b.reindex(idx).fillna(0)
    ma, mb = mix_a.reindex(idx).fillna(0), mix_b.reindex(idx).fillna(0)
    total = float((ra * ma).sum() - (rb * mb).sum())
    composition = float(((ma - mb) * (ra + rb) / 2).sum())
    within = float(((ra - rb) * (ma + mb) / 2).sum())
    return {"gap": total, "due_to_complaint_mix": composition, "due_to_within_complaint_rates": within}


def compare(d: pd.DataFrame, col: str, a: str, b: str) -> dict:
    da, db = d[d[col] == a], d[d[col] == b]
    out = {"group_a": a, "group_b": b, "n_a": int(len(da)), "n_b": int(len(db)),
           "miss_rate_a": float(da["miss"].mean()), "miss_rate_b": float(db["miss"].mean())}
    ra, rb = da.groupby("cc")["miss"].mean(), db.groupby("cc")["miss"].mean()
    ma, mb = da["cc"].value_counts(normalize=True), db["cc"].value_counts(normalize=True)
    out["decomposition"] = kitagawa(ra, ma, rb, mb)
    na, nb = da["cc"].value_counts(), db["cc"].value_counts()
    rows = []
    for cc in sorted(set(na.index) | set(nb.index)):
        nA, nB = int(na.get(cc, 0)), int(nb.get(cc, 0))
        if nA < MIN_CELL or nB < MIN_CELL:
            continue
        rows.append({"cc": cc, "n_a": nA, "n_b": nB, "miss_a": float(ra[cc]), "miss_b": float(rb[cc]),
                     "share_of_a": float(ma.get(cc, 0)), "share_of_b": float(mb.get(cc, 0)),
                     # excess misses in group a attributable to this complaint, per 100 high-acuity visits of a
                     "excess_per_100_a": float(100 * ma.get(cc, 0) * (ra[cc] - rb[cc]))})
    out["by_complaint"] = sorted(rows, key=lambda r: -r["excess_per_100_a"])
    return out


def main() -> None:
    cfg = load_analysis()
    mimic, yale, paths = load_cohorts()
    val = mimic[mimic["partition"] == "validation"]
    test = mimic[mimic["partition"] == "test"]
    fu = json.loads((REPORTS_DIR / "followup" / "followup_metrics.json").read_text(encoding="utf-8"))
    thr = fu["B_adjusted_odds"]["threshold"]
    clf, feats = load_model(paths, cfg["primary_model"])
    t = cal.fit_temperature(labels(val), predict(clf, val, feats))
    R = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "threshold": thr, "sites": {}}
    for lab, df in [("mimic_test", test), ("yale", yale)]:
        p = cal.apply_temperature(predict(clf, df, feats), t)
        hi = labels(df) <= 1
        d = pd.DataFrame({
            "miss": ((p[:, 0] + p[:, 1]) < thr)[hi].astype(float),
            "sex": df["sex_male"].map({1.0: "male", 0.0: "female"}).to_numpy()[hi],
            "age_band": fairness.age_band(df["age"]).to_numpy()[hi],
            "arrival": df["arrival"].astype("string").to_numpy()[hi],
            "cc": df["cc"].astype("string").to_numpy()[hi],
        })
        vit = df.loc[hi, shift.VITALS].reset_index(drop=True)
        miss = d["miss"].astype(bool)
        R["sites"][lab] = {
            "n_high_acuity": int(len(d)),
            "miss_rate": float(d["miss"].mean()),
            "comparisons": {
                "sex": compare(d, "sex", "female", "male"),
                "age": compare(d, "age_band", "18-44", "45-64"),
                "arrival": compare(d, "arrival", "walk_in", "ambulance"),
            },
            "vitals_median_missed_vs_caught": {c: {"missed": None if vit.loc[miss, c].isna().all() else float(vit.loc[miss, c].median()),
                                                   "caught": None if vit.loc[~miss, c].isna().all() else float(vit.loc[~miss, c].median())}
                                               for c in shift.VITALS},
            "all_vitals_missing_share": {"missed": float(vit[miss].isna().all(axis=1).mean()),
                                         "caught": float(vit[~miss].isna().all(axis=1).mean())},
        }
        print(f"{lab} done", flush=True)
    out = REPORTS_DIR / "error_analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "error_analysis.json").write_text(json.dumps(R, indent=2), encoding="utf-8")
    (out / "error_analysis_summary.md").write_text(render(R), encoding="utf-8")
    print("Wrote reports/error_analysis/")


def _num(v: float | None) -> str:
    return "n/a" if v is None else f"{v:.1f}"


def render(R: dict) -> str:
    L = ["# Complaint-level error analysis of missed high-acuity visits", "",
         f"Generated {R['generated_utc']}. Miss = nurse ESI 1-2 visit with P(ESI 1)+P(ESI 2) below {R['threshold']:.3f} "
         "(90%-sensitivity rule from MIMIC validation). Cells under 50 visits are suppressed. "
         "'Excess per 100' = extra misses in the first group from that complaint, per 100 high-acuity visits in that group.", ""]
    for site, s in R["sites"].items():
        L += [f"## {site} ({s['n_high_acuity']:,} ESI 1-2 visits, miss rate {s['miss_rate']:.3f})", ""]
        for name, c in s["comparisons"].items():
            dec = c["decomposition"]
            L += [f"### {c['group_a']} vs {c['group_b']}", "",
                  f"Miss rate {c['miss_rate_a']:.3f} (n = {c['n_a']:,}) vs {c['miss_rate_b']:.3f} (n = {c['n_b']:,}). "
                  f"Gap {dec['gap']:.3f}: complaint mix {dec['due_to_complaint_mix']:.3f}, within-complaint rates {dec['due_to_within_complaint_rates']:.3f}.", "",
                  f"| Complaint | n {c['group_a']} | n {c['group_b']} | Miss {c['group_a']} | Miss {c['group_b']} | Excess per 100 |",
                  "|---|---|---|---|---|---|"]
            for r in c["by_complaint"][:8]:
                L.append(f"| {r['cc']} | {r['n_a']:,} | {r['n_b']:,} | {r['miss_a']:.3f} | {r['miss_b']:.3f} | {r['excess_per_100_a']:.2f} |")
            L.append("")
        parts = []
        for k, x in s["vitals_median_missed_vs_caught"].items():
            parts.append(f"{k} {_num(x['missed'])} vs {_num(x['caught'])}")
        share = s["all_vitals_missing_share"]
        L += ["Median triage vitals, missed vs caught: " + "; ".join(parts) + ".",
              f"All vitals missing: {share['missed']:.3f} of missed vs {share['caught']:.3f} of caught.", ""]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
