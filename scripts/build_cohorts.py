"""Build harmonised MIMIC-IV-ED and Yale cohorts.

Row-level outputs go to <work_dir>/cohorts/ (outside the repo).
Only aggregate counts and summaries are written to reports/.
Never print row-level data: PhysioNet's licence forbids sharing it, which
includes pasting it into online tools.

Usage:  python scripts/build_cohorts.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from triage_v2 import cohorts  # noqa: E402
from triage_v2.config import REPORTS_DIR, experiment_hash, load_experiment, load_paths  # noqa: E402
from triage_v2.split import assign_partition  # noqa: E402


def main() -> None:
    paths = load_paths()
    exp = load_experiment()
    out_dir = paths["work_dir"] / "cohorts"
    out_dir.mkdir(parents=True, exist_ok=True)

    mimic, mflow = cohorts.build_mimic(paths["mimic_ed_dir"], paths.get("mimic_patients"))
    s = exp["split"]
    mimic["partition"] = assign_partition(mimic["patient_id"], s["salt"], s["train"], s["validation"])
    mimic.to_parquet(out_dir / "mimic.parquet", index=False)

    yale, yflow = cohorts.build_yale(paths["yale_rdata"])
    yale.to_parquet(out_dir / "yale.parquet", index=False)

    part = mimic.groupby("partition", observed=True).agg(visits=("esi", "size"), patients=("patient_id", "nunique"))
    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "experiment_hash": experiment_hash(),
        "mimic": {"flow": mflow, "partitions": part.to_dict(orient="index"),
                  "by_partition": {p: cohorts.describe(g) for p, g in mimic.groupby("partition", observed=True)}},
        "yale": {"flow": yflow, "overall": cohorts.describe(yale),
                 "by_site": {k: cohorts.describe(g) for k, g in yale.groupby("site")}},
    }
    REPORTS_DIR.mkdir(exist_ok=True)
    (REPORTS_DIR / "cohort_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("MIMIC flow:", json.dumps(mflow))
    print("MIMIC partitions:", part.to_dict(orient="index"))
    print("Yale flow:", json.dumps(yflow))
    print("Wrote reports/cohort_summary.json")


if __name__ == "__main__":
    main()
