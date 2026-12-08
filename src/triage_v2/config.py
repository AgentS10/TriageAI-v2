"""Load experiment settings and local data paths."""
from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
CONFIG_DIR = REPO / "config"
REPORTS_DIR = REPO / "reports"


def load_experiment() -> dict:
    return yaml.safe_load((CONFIG_DIR / "experiment.yaml").read_text(encoding="utf-8"))


def experiment_hash() -> str:
    raw = (CONFIG_DIR / "experiment.yaml").read_bytes()
    return hashlib.sha256(raw).hexdigest()[:12]


def load_paths() -> dict[str, Path]:
    local = CONFIG_DIR / "paths.local.yaml"
    if not local.exists():
        raise FileNotFoundError(
            "config/paths.local.yaml is missing. Copy config/paths.example.yaml and edit it."
        )
    paths = {k: Path(v) for k, v in yaml.safe_load(local.read_text(encoding="utf-8")).items()}
    work = paths["work_dir"].resolve()
    if REPO in work.parents or work == REPO:
        raise ValueError("work_dir must be outside the repository (data must never be committed).")
    work.mkdir(parents=True, exist_ok=True)
    return paths
