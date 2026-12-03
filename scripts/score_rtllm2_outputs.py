#!/usr/bin/env python3
"""Score final RTLLM2 RTL outputs with the paper's common final harness."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rtl_harness.benchmarks.rtllm import RTLLM2Loader  # noqa: E402
from rtl_harness.evaluators.legacy import IverilogVvpEvaluator  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Apply the corrected data/RTLLM_v2 scorer to final RTL outputs "
            "from VeriMA or a reproduced baseline."
        )
    )
    parser.add_argument("generated_dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--tasks",
        nargs="*",
        default=None,
        help="optional task subset; defaults to all 50 tasks",
    )
    args = parser.parse_args()

    scoring_root = ROOT / "data" / "RTLLM_v2"
    loader = RTLLM2Loader(scoring_root)
    evaluator = IverilogVvpEvaluator(
        "RTLLM",
        scoring_root,
        include_reference=False,
    )
    task_ids = args.tasks or loader.list_tasks()
    rows: list[dict[str, object]] = []

    for task_id in task_ids:
        task = loader.load_task(task_id)
        code_path = args.generated_dir / f"{task_id}.v"
        if not code_path.exists():
            sv_path = args.generated_dir / f"{task_id}.sv"
            code_path = sv_path if sv_path.exists() else code_path
        if not code_path.exists():
            rows.append(
                {
                    "design_name": task_id,
                    "syntax_success": 0,
                    "func_success": 0,
                    "status": "missing_output",
                    "mismatch_count": "",
                    "elapsed_s": 0.0,
                }
            )
            continue

        code = code_path.read_text(encoding="utf-8", errors="replace")
        result = evaluator.evaluate(task, code_path, code)
        rows.append(
            {
                "design_name": task_id,
                "syntax_success": int(result.syntax_pass),
                "func_success": int(result.function_pass),
                "status": result.status,
                "mismatch_count": (
                    result.mismatch_count
                    if result.mismatch_count is not None
                    else ""
                ),
                "elapsed_s": result.elapsed_s,
            }
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    syntax_pass = sum(int(row["syntax_success"]) for row in rows)
    function_pass = sum(int(row["func_success"]) for row in rows)
    print(
        f"Scored {len(rows)} tasks with {scoring_root}: "
        f"syntax={syntax_pass}, functional={function_pass}"
    )
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
