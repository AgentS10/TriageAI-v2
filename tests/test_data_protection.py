"""Guards against committing patient data or MIMIC-derived models."""
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
FORBIDDEN_SUFFIXES = {".csv", ".gz", ".parquet", ".feather", ".rdata", ".rds", ".pkl",
                      ".joblib", ".ubj", ".npy", ".npz", ".h5", ".zip"}
MAX_BYTES = 2_000_000


def _tracked_and_staged() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                             cwd=REPO, capture_output=True, text=True, check=True).stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    return [REPO / p for p in out.splitlines() if p]


def test_no_data_or_model_files_in_git():
    bad = [p for p in _tracked_and_staged()
           if p.suffix.lower() in FORBIDDEN_SUFFIXES and not p.relative_to(REPO).parts[0] == "reports"]
    assert not bad, f"data/model files must not be committed: {bad}"


def test_no_large_files_in_git():
    big = [p for p in _tracked_and_staged() if p.exists() and p.stat().st_size > MAX_BYTES]
    assert not big, f"unexpectedly large files (possible data): {big}"


def test_reports_csvs_are_small_aggregates():
    for p in (REPO / "reports").rglob("*.csv"):
        with p.open(encoding="utf-8") as fh:
            n = sum(1 for _ in fh)
        assert n < 500, f"{p} has {n} rows; reports must hold aggregates only"


def test_local_paths_file_is_ignored():
    r = subprocess.run(["git", "check-ignore", "config/paths.local.yaml"], cwd=REPO, capture_output=True, text=True)
    if r.returncode not in (0, 1):
        pytest.skip("git unavailable")
    assert r.returncode == 0
