from __future__ import annotations

from pathlib import Path

from rtl_harness.benchmarks.rtllm import RTLLM2Loader
from rtl_harness.controllers.main_loop import HarnessConfig, HarnessController
from rtl_harness.core.task import EvaluationResult
from rtl_harness.evaluators.legacy import IverilogVvpEvaluator
from rtl_harness.evaluators.registry import EvaluatorRegistry
from rtl_harness.core.sampling import configure_llm_sampling, llm_sampling_config


ROOT = Path(__file__).resolve().parents[1]
CORRECTED_TASKS = {
    "parallel2serial",
    "freq_divbyeven",
    "fixed_point_adder",
    "fixed_point_substractor",
    "clkgenerator",
    "radix2_div",
    "ring_counter",
    "asyn_fifo",
}


def test_rtllm2_uses_wave_for_debug_and_rtllm_v2_for_final_scoring() -> None:
    loader = RTLLM2Loader()
    assert loader.root == Path("data") / "RTLLM_V2_WAVE"

    registry = EvaluatorRegistry()
    debug = registry.debug_evaluator("RTLLM2")
    scoring = registry.scoring_evaluator("RTLLM2")
    assert isinstance(debug, IverilogVvpEvaluator)
    assert isinstance(scoring, IverilogVvpEvaluator)
    assert debug.benchmark_dir == Path("data") / "RTLLM_V2_WAVE"
    assert scoring.benchmark_dir == Path("data") / "RTLLM_v2"
    assert debug.include_reference is True
    assert scoring.include_reference is False


def test_paper_defaults_are_recordable_and_contract_strict() -> None:
    config = HarnessConfig()
    assert config.realbench_contract == "strict"
    assert config.temperature == 1.0
    assert config.top_p == 1.0
    assert config.max_tokens == 32768
    assert config.sampling_seed == 1

    configure_llm_sampling(
        temperature=config.temperature,
        top_p=config.top_p,
        max_tokens=config.max_tokens,
        seed=3,
    )
    assert llm_sampling_config() == {
        "temperature": 1.0,
        "top_p": 1.0,
        "max_tokens": 32768,
        "seed": 3,
    }


def test_rtllm2_release_contains_50_scoring_and_wave_tasks() -> None:
    scoring = ROOT / "data" / "RTLLM_v2"
    wave = ROOT / "data" / "RTLLM_V2_WAVE"
    scoring_tasks = {path.name for path in scoring.iterdir() if path.is_dir()}
    wave_tasks = {path.name for path in wave.iterdir() if path.is_dir()}
    assert len(scoring_tasks) == 50
    assert scoring_tasks == wave_tasks
    assert CORRECTED_TASKS <= scoring_tasks


def test_all_wave_testbenches_emit_required_observations() -> None:
    wave = ROOT / "data" / "RTLLM_V2_WAVE"
    for task_dir in sorted(path for path in wave.iterdir() if path.is_dir()):
        text = (task_dir / "testbench.v").read_text(
            encoding="utf-8", errors="replace"
        )
        assert "$dumpfile" in text, task_dir.name
        assert "Mismatches:" in text, task_dir.name
        assert "First mismatch occurred" in text, task_dir.name


def test_confirmed_rtllm2_corrections_are_present_in_both_harnesses() -> None:
    for dirname in ("RTLLM_v2", "RTLLM_V2_WAVE"):
        root = ROOT / "data" / dirname
        parallel = (root / "parallel2serial" / "testbench.v").read_text()
        freq = (root / "freq_divbyeven" / "testbench.v").read_text()
        adder = (root / "fixed_point_adder" / "testbench.v").read_text()
        subtractor = (
            root / "fixed_point_substractor" / "testbench.v"
        ).read_text()
        clock = (root / "clkgenerator" / "testbench.v").read_text()
        divider = (root / "radix2_div" / "testbench.v").read_text()
        ring = (root / "ring_counter" / "testbench.v").read_text()
        fifo = (root / "asyn_fifo" / "testbench.v").read_text()

        assert "parallel2serial dut" in parallel or "parallel2serial uut" in parallel
        assert "freq_diveven" in freq
        assert "$urandom" in adder
        assert "$urandom" in subtractor
        assert "reg res = 1'b1" in clock
        assert "res_ready = 0" in divider
        assert "integer error = 0" in ring
        assert "break" not in fifo


def test_recovery_metric_uses_common_final_scorer() -> None:
    debug = EvaluationResult(
        task_id="task",
        benchmark="RTLLM2",
        backend="iverilog_vvp",
        status="ok",
        syntax_pass=True,
        function_pass=True,
    )
    final = EvaluationResult(
        task_id="task",
        benchmark="RTLLM2",
        backend="iverilog_vvp",
        status="func_fail",
        syntax_pass=True,
        function_pass=False,
    )
    metrics = HarnessController._task_metrics(
        final_eval=final,
        debug_eval=debug,
        entered_wave_debug=True,
        outer_attempts=1,
        wave_debug_iter=1,
        total_wave_debug_iter=1,
        num_wave_debug_calls=1,
    )
    assert metrics["debug_func_success"] == 1
    assert metrics["func_success"] == 0
    assert metrics["recovered_by_wave_debug"] == 0
