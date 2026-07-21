from __future__ import annotations

import pytest

from conftest import realbench_root
from rtl_harness.benchmarks.realbench import RealBenchLoader


pytestmark = pytest.mark.realbench


def test_realbench_module_assets_if_available() -> None:
    root = realbench_root()
    if root is None:
        pytest.skip("RealBench data not configured; set REALBENCH_ROOT or place it under data/RealBench")

    required = [
        root / "benchmark_info.py",
        root / "problems" / "aes" / "problems.jsonl",
        root / "problems" / "sdc" / "problems.jsonl",
        root / "problems" / "e203_hbirdv2" / "problems.jsonl",
    ]
    for path in required:
        assert path.exists(), f"missing RealBench asset: {path}"

    loader = RealBenchLoader("module", system="aes", spec_source="original")
    tasks = loader.list_tasks()
    assert tasks
    task = loader.load_task(tasks[0])
    assert task.spec.strip()
    assert task.metadata["realbench_spec_source"] == "original"
    assert task.metadata["realbench_verification_dir"]
    assert task.metadata["realbench_reference_source"]
