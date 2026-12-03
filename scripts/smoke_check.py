#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class Smoke:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.warnings: list[str] = []

    def ok(self, message: str) -> None:
        print(f"[OK]   {message}")

    def warn(self, message: str) -> None:
        self.warnings.append(message)
        print(f"[WARN] {message}")

    def fail(self, message: str) -> None:
        self.failures.append(message)
        print(f"[FAIL] {message}")

    def require_path(self, path: Path, label: str) -> None:
        if path.exists():
            self.ok(f"{label}: {path.relative_to(ROOT)}")
        else:
            self.fail(f"{label} missing: {path}")

    def require_module(self, import_name: str, package_name: str | None = None) -> None:
        package_name = package_name or import_name
        if importlib.util.find_spec(import_name) is None:
            self.fail(f"Python package not importable: {package_name}")
        else:
            self.ok(f"Python package importable: {package_name}")

    def require_executable(self, name: str) -> str | None:
        path = shutil.which(name)
        if not path:
            self.fail(f"Executable not found on PATH: {name}")
            return None
        self.ok(f"Executable found: {name} -> {path}")
        return path


def check_python_packages(smoke: Smoke) -> None:
    packages = [
        ("openai", "openai"),
        ("numpy", "numpy"),
        ("scipy", "scipy"),
        ("pandas", "pandas"),
        ("pyverilog", "pyverilog"),
        ("vcdvcd", "vcdvcd"),
        ("pinecone", "pinecone"),
        ("langchain_openai", "langchain-openai"),
    ]
    for import_name, package_name in packages:
        smoke.require_module(import_name, package_name)


def check_environment(smoke: Smoke) -> None:
    if os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY"):
        smoke.ok("At least one LLM API key is configured")
    else:
        smoke.fail("Set OPENROUTER_API_KEY or OPENAI_API_KEY before running the toolkit")

    if os.environ.get("PINECONE_API_KEY") and os.environ.get("PINECONE_INDEX_HOST"):
        smoke.ok("Pinecone environment is configured")
    else:
        smoke.warn("PINECONE_API_KEY/PINECONE_INDEX_HOST not fully configured; knowledge retrieval may fall back")


def check_icarus(smoke: Smoke) -> None:
    iverilog = smoke.require_executable("iverilog")
    smoke.require_executable("vvp")
    if not iverilog:
        return
    try:
        proc = subprocess.run(
            [iverilog, "-V"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception as exc:  # noqa: BLE001 - smoke output should be concise
        smoke.fail(f"iverilog -V failed: {type(exc).__name__}: {exc}")
        return
    if proc.returncode == 0:
        first_line = (proc.stdout or proc.stderr).splitlines()[0]
        smoke.ok(f"Icarus Verilog runs: {first_line}")
    else:
        smoke.fail(f"iverilog -V returned {proc.returncode}")


def check_data(smoke: Smoke) -> None:
    required_paths = [
        (ROOT / "run_harness.py", "entrypoint"),
        (ROOT / "rtl_vector_database.json", "RTL vector database"),
        (ROOT / "data" / "RTL_database", "RTL source database"),
        (ROOT / "data" / "RTLLM_v2", "RTLLM_v2 final-scoring dataset"),
        (ROOT / "data" / "RTLLM_V2_WAVE", "RTLLM_V2_WAVE debugging dataset"),
        (ROOT / "data" / "verilog_Eval_v2" / "dataset_dumpall", "VerilogEval2 dataset"),
    ]
    for path, label in required_paths:
        smoke.require_path(path, label)

    scoring_root = ROOT / "data" / "RTLLM_v2"
    wave_root = ROOT / "data" / "RTLLM_V2_WAVE"
    if scoring_root.exists() and wave_root.exists():
        scoring_tasks = {path.name for path in scoring_root.iterdir() if path.is_dir()}
        wave_tasks = {path.name for path in wave_root.iterdir() if path.is_dir()}
        if len(scoring_tasks) == 50 and scoring_tasks == wave_tasks:
            smoke.ok("RTLLM2 scoring and WAVE datasets contain the same 50 tasks")
        else:
            smoke.fail(
                "RTLLM2 dataset mismatch: "
                f"scoring={len(scoring_tasks)}, wave={len(wave_tasks)}"
            )

    db_path = ROOT / "rtl_vector_database.json"
    if db_path.exists():
        try:
            data = json.loads(db_path.read_text(encoding="utf-8"))
            records = data.get("records", [])
            dims = {len(record.get("embedding", [])) for record in records}
            if len(records) == 50 and dims == {3072}:
                smoke.ok("RTL vector database has 50 records with 3072-d embeddings")
            else:
                smoke.fail(f"RTL vector database shape mismatch: records={len(records)}, dims={sorted(dims)}")
        except Exception as exc:  # noqa: BLE001
            smoke.fail(f"Could not parse rtl_vector_database.json: {type(exc).__name__}: {exc}")


def check_entrypoints(smoke: Smoke) -> None:
    sys.path.insert(0, str(ROOT))
    try:
        import run_harness
        from rtl_harness.controllers.main_loop import HarnessConfig, HarnessController

        smoke.ok(f"run_harness imports: {run_harness.__file__}")
        tasks = HarnessController(
            HarnessConfig(benchmark="RTLLM2", max_tasks=1)
        ).selected_task_ids()
        if tasks:
            smoke.ok(f"RTLLM2 task loader works: first task is {tasks[0]}")
        else:
            smoke.fail("RTLLM2 task loader returned no tasks")
        if HarnessConfig().realbench_contract == "strict":
            smoke.ok("RealBench defaults to the strict verification contract")
        else:
            smoke.fail("RealBench default must be the strict verification contract")
    except Exception as exc:  # noqa: BLE001
        smoke.fail(f"Entrypoint import/task loading failed: {type(exc).__name__}: {exc}")


def check_realbench_optional(smoke: Smoke) -> None:
    root = os.environ.get("REALBENCH_ROOT")
    source = "REALBENCH_ROOT"
    if not root:
        bundled_root = ROOT / "data" / "RealBench"
        if bundled_root.exists():
            root = str(bundled_root)
            source = "data/RealBench"
        else:
            smoke.warn(
                "RealBench data not found; download RealBench separately and set "
                "REALBENCH_ROOT or place it under data/RealBench"
            )
            return
    realbench_root = Path(root)
    if realbench_root.exists():
        smoke.ok(f"RealBench root exists via {source}: {realbench_root}")
    else:
        smoke.fail(f"RealBench root does not exist via {source}: {realbench_root}")
        return
    required = [
        realbench_root / "benchmark_info.py",
        realbench_root / "problems" / "aes" / "problems.jsonl",
        realbench_root / "problems" / "sdc" / "problems.jsonl",
        realbench_root / "problems" / "e203_hbirdv2" / "problems.jsonl",
    ]
    for path in required:
        if path.exists():
            smoke.ok(f"RealBench asset found: {path.relative_to(realbench_root)}")
        else:
            smoke.fail(f"RealBench asset missing: {path}")
    if shutil.which("make"):
        smoke.ok("make found for optional RealBench flow")
    else:
        smoke.warn("make not found; optional RealBench flow may not run")
    if shutil.which("verilator"):
        smoke.ok("verilator found for optional RealBench flow")
    else:
        smoke.warn(
            "verilator not found; optional RealBench flow requires a local "
            "Verilator/Cygwin installation on Windows. Set CYGWIN_BASH and "
            "REALBENCH_VERILATOR_ROOT if they are not discoverable from PATH."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Fast local readiness smoke check")
    parser.add_argument(
        "--skip-env",
        action="store_true",
        help="do not fail when LLM API keys are absent",
    )
    args = parser.parse_args()

    smoke = Smoke()
    print(f"Smoke check root: {ROOT}")
    print(f"Python: {sys.executable}")

    check_python_packages(smoke)
    if args.skip_env:
        smoke.warn("Skipping required API-key check because --skip-env was provided")
    else:
        check_environment(smoke)
    check_icarus(smoke)
    check_data(smoke)
    check_entrypoints(smoke)
    check_realbench_optional(smoke)

    print()
    print(f"Summary: {len(smoke.failures)} failure(s), {len(smoke.warnings)} warning(s)")
    if smoke.failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
