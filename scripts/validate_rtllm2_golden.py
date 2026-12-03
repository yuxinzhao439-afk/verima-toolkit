#!/usr/bin/env python3
"""Validate corrected RTLLM2 scoring and WAVE harnesses with golden RTL."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rtl_harness.benchmarks.rtllm import RTLLM2Loader  # noqa: E402
from rtl_harness.evaluators.legacy import IverilogVvpEvaluator  # noqa: E402


CORRECTED_TASKS = [
    "parallel2serial",
    "freq_divbyeven",
    "fixed_point_adder",
    "fixed_point_substractor",
    "clkgenerator",
    "radix2_div",
    "ring_counter",
    "asyn_fifo",
]
MODULE_RE = re.compile(r"\bmodule\s+([A-Za-z_]\w*)")
SPEC_MODULE_RE = re.compile(
    r"Module\s+name\s*:\s*([A-Za-z_]\w*)",
    flags=re.IGNORECASE,
)


def golden_code(case_dir: Path) -> tuple[Path, str]:
    candidates = sorted(case_dir.glob("verified_*.v"))
    if len(candidates) != 1:
        raise RuntimeError(f"Expected one golden RTL in {case_dir}")
    path = candidates[0]
    code = path.read_text(encoding="utf-8", errors="replace")
    spec = (case_dir / "design_description.txt").read_text(
        encoding="utf-8", errors="replace"
    )
    match = SPEC_MODULE_RE.search(spec)
    expected = match.group(1) if match else case_dir.name
    declared = MODULE_RE.findall(code)
    if expected not in declared:
        aliases = [
            name
            for name in declared
            if name in {f"verified_{expected}", f"verified_{case_dir.name}"}
        ]
        if not aliases:
            aliases = [name for name in declared if name.startswith("verified_")]
        if len(aliases) == 1:
            code = re.sub(
                rf"\b{re.escape(aliases[0])}\b",
                expected,
                code,
            )
    return path, code


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="validate all 50 tasks")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    scoring_root = ROOT / "data" / "RTLLM_v2"
    wave_root = ROOT / "data" / "RTLLM_V2_WAVE"
    scoring_loader = RTLLM2Loader(scoring_root)
    wave_loader = RTLLM2Loader(wave_root)
    scoring = IverilogVvpEvaluator(
        "RTLLM", scoring_root, include_reference=False
    )
    wave = IverilogVvpEvaluator("RTLLM", wave_root, include_reference=True)
    task_ids = scoring_loader.list_tasks() if args.all else CORRECTED_TASKS

    rows: list[dict[str, object]] = []
    for task_id in task_ids:
        path, code = golden_code(scoring_root / task_id)
        scoring_result = scoring.evaluate(
            scoring_loader.load_task(task_id), path, code
        )
        wave_result = wave.evaluate(wave_loader.load_task(task_id), path, code)
        row = {
            "task": task_id,
            "scoring_status": scoring_result.status,
            "scoring_pass": scoring_result.function_pass,
            "wave_status": wave_result.status,
            "wave_pass": wave_result.function_pass,
        }
        rows.append(row)
        print(
            f"{task_id}: scoring={scoring_result.status}, "
            f"wave={wave_result.status}"
        )

    report = {
        "task_count": len(rows),
        "all_scoring_pass": all(bool(row["scoring_pass"]) for row in rows),
        "all_wave_pass": all(bool(row["wave_pass"]) for row in rows),
        "rows": rows,
    }
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if not report["all_scoring_pass"] or not report["all_wave_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
