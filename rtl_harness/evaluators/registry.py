from __future__ import annotations

from rtl_harness.evaluators.base import Evaluator
from rtl_harness.evaluators.legacy import (
    IverilogVvpEvaluator,
    RTLLMEvaluator,
    RealBenchVerilatorEvaluator,
)


class EvaluatorRegistry:
    """Select the current project's concrete evaluator/backend automatically."""

    def evaluator(self, benchmark: str) -> Evaluator:
        if benchmark == "RTLLM":
            return RTLLMEvaluator()
        if benchmark == "RTLLM2":
            return IverilogVvpEvaluator("RTLLM")
        if benchmark == "verilogEval":
            return IverilogVvpEvaluator("verilogEval")
        if benchmark == "realbench_module":
            return RealBenchVerilatorEvaluator("module")
        if benchmark == "realbench_system":
            return RealBenchVerilatorEvaluator("system")
        raise ValueError(f"Unsupported benchmark: {benchmark}")

