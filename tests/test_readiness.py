from __future__ import annotations

import json

from conftest import REPO_ROOT
from scripts.audit_rtl_database_overlap import audit


def test_required_benchmark_data_present() -> None:
    required = [
        REPO_ROOT / "data" / "RTLLM_v2",
        REPO_ROOT / "data" / "RTLLM_V2_WAVE",
        REPO_ROOT / "data" / "verilog_Eval_v2" / "dataset_dumpall",
        REPO_ROOT / "data" / "RTL_database",
    ]
    for path in required:
        assert path.exists(), f"missing required data path: {path}"


def test_rtl_vector_database_shape() -> None:
    data = json.loads((REPO_ROOT / "rtl_vector_database.json").read_text(encoding="utf-8"))
    records = data.get("records", [])
    assert data.get("model_name") == "text-embedding-3-large"
    assert len(records) == 50
    for record in records:
        assert record.get("id")
        assert record.get("description_text")
        assert record.get("verilog_code")
        assert len(record.get("embedding", [])) == 3072


def test_rtl_database_has_no_benchmark_overlap() -> None:
    report = audit(REPO_ROOT)
    assert report["record_count"] == 50
    assert report["id_overlaps"] == []
    assert report["module_overlaps"] == []
    assert report["exact_code_matches"] == []
