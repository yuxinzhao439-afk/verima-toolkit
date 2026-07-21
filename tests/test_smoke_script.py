from __future__ import annotations

import subprocess
import sys

from conftest import REPO_ROOT


def test_smoke_script_skip_env_runs() -> None:
    proc = subprocess.run(
        [sys.executable, "-B", "scripts/smoke_check.py", "--skip-env"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "Summary: 0 failure(s)" in proc.stdout


def test_run_harness_help_runs() -> None:
    proc = subprocess.run(
        [sys.executable, "-B", "run_harness.py", "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "--task_order" in proc.stdout
    assert "realbench_module" in proc.stdout
