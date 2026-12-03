from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import evalTask
from eval_RealBench import verify_realbench
from eval_Verilog_eval_v2 import run_one_by_task_id

from rtl_harness.core.task import EvaluationResult, HarnessTask
from rtl_harness.evaluators.base import Evaluator


def _parse_mismatch_count(text: str) -> Optional[int]:
    for pattern in (
        r"Mismatches:\s+(\d+)\s+in\s+\d+\s+samples",
        r"Total mismatched samples is\s+(\d+)\s+out of",
        r"mismatches=(\d+)",
    ):
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


def _status_from_passes(syntax_pass: bool, function_pass: bool) -> str:
    if syntax_pass and function_pass:
        return "pass"
    if syntax_pass:
        return "func_fail"
    return "syntax_fail"


class RTLLMEvaluator(Evaluator):
    backend = "iverilog_vvp"

    def evaluate(self, task: HarnessTask, code_path: Path, code: str) -> EvaluationResult:
        syntax_success, func_success, syn_log, func_log = evalTask.evalTaskRtllm(
            task.task_id,
            str(code_path),
            code,
        )
        return EvaluationResult(
            task_id=task.task_id,
            benchmark=task.benchmark,
            backend=self.backend,
            status=_status_from_passes(bool(syntax_success), bool(func_success)),
            syntax_pass=bool(syntax_success),
            function_pass=bool(func_success),
            compile_log=syn_log,
            sim_log=func_log,
            mismatch_count=_parse_mismatch_count(func_log),
            wave_path=str(task.wave_path),
        )


class IverilogVvpEvaluator(Evaluator):
    backend = "iverilog_vvp"

    def __init__(
        self,
        legacy_benchmark: str,
        benchmark_dir: Path | None = None,
        *,
        include_reference: bool = True,
    ):
        self.legacy_benchmark = legacy_benchmark
        self.benchmark_dir = Path(benchmark_dir) if benchmark_dir is not None else None
        self.include_reference = include_reference

    def evaluate(self, task: HarnessTask, code_path: Path, code: str) -> EvaluationResult:
        kwargs = {
            "skip_interface_check": True,
            "include_reference": self.include_reference,
        }
        if self.benchmark_dir is not None:
            kwargs["benchmark_dir"] = self.benchmark_dir
        res = run_one_by_task_id(
            self.legacy_benchmark,
            task.task_id,
            str(code_path),
            code,
            **kwargs,
        )
        return EvaluationResult(
            task_id=task.task_id,
            benchmark=task.benchmark,
            backend=self.backend,
            status=res.status,
            syntax_pass=bool(res.syntax_pass),
            function_pass=bool(res.functional_pass),
            compile_log=res.compile_log,
            sim_log=res.sim_log,
            mismatch_count=res.mismatches,
            wave_path=str(task.wave_path),
            elapsed_s=res.elapsed_s,
            raw={
                "compile_rc": res.compile_rc,
                "sim_rc": res.sim_rc,
                "dut_path": res.dut_path,
                "benchmark_dir": str(self.benchmark_dir or ""),
                "include_reference": self.include_reference,
            },
        )


class RealBenchVerilatorEvaluator(Evaluator):
    backend = "realbench_verilator"

    def __init__(self, task_level: str):
        self.task_level = task_level

    def evaluate(self, task: HarnessTask, code_path: Path, code: str) -> EvaluationResult:
        try:
            res = verify_realbench(task.task_id, code, task_level=self.task_level)
        except Exception as exc:  # noqa: BLE001 - preserve existing evalTask behavior
            msg = f"RealBench evaluation error: {exc}"
            return EvaluationResult(
                task_id=task.task_id,
                benchmark=task.benchmark,
                backend=self.backend,
                status="error",
                syntax_pass=False,
                function_pass=False,
                compile_log=msg,
                sim_log=msg,
            )

        return EvaluationResult(
            task_id=task.task_id,
            benchmark=task.benchmark,
            backend=self.backend,
            status=_status_from_passes(bool(res["syntax_pass"]), bool(res["function_pass"])),
            syntax_pass=bool(res["syntax_pass"]),
            function_pass=bool(res["function_pass"]),
            compile_log=res["syntax_log"],
            sim_log=res["function_log"],
            mismatch_count=res.get("mismatches"),
            wave_path=res.get("wave_path") or str(task.wave_path),
            work_dir=res.get("work_dir"),
            raw=res,
        )

