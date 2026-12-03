# RTL Harness

This directory componentizes the MeM RTL agent flow.  The current harness is a
compatibility layer around:

- `knowledge.py`, `candidate_select.py`, `refine.py`, `reflection.py`, `insight.py`
- `eval_RTLLM.py`, `eval_Verilog_eval_v2.py`, `eval_RealBench.py`
- `new_wave_debug.py` and `wave_tool.py`

## Components

- `core/`: shared schemas such as `HarnessTask`, `EvaluationResult`,
  `AttemptRecord`, `RunContext`, and `TraceLogger`.
- `benchmarks/`: benchmark loaders for `RTLLM2`, `verilogEval`, and
  the module-level RealBench use case.
- `evaluators/`: automatic evaluator/backend selection.  `RTLLM2` and
  `verilogEval` use Icarus Verilog + `vvp`; RealBench is
  optional, module-level, and uses the original bash/make + Verilator flow.
- `agents/`: thin wrappers over the existing prompt modules.
- `controllers/`: orchestration logic for generation, refinement, evaluation,
  wave debugging, reflection, insight, trace, and checkpointing.
- `memory/`: append-only JSONL memory store for reflection, retrieval,
  candidate, evaluation, insight, and wave-debug records.

## Running

Use the componentized entrypoint:

```bash
python scripts/smoke_check.py
python run_harness.py --benchmark RTLLM2 --max_tasks 1
```

Useful ablation switches:

```bash
python run_harness.py --benchmark RTLLM2 --max_tasks 1 --no_wave_debug
python run_harness.py --benchmark verilogEval --design_name "'zero'" --no_reflection
python run_harness.py --benchmark realbench_module --realbench_group aes --max_tasks 1
python run_harness.py --benchmark RTLLM2 --run_id wave_single_agent --wave-debug-mode single
python run_harness.py --benchmark realbench_module --accept-policy best --candidate-compatibility strict
python run_harness.py --benchmark RTLLM2 --task_order reverse
python run_harness.py --benchmark RTLLM2 --task_order random --task_seed 0
python run_harness.py --benchmark RTLLM2 --sampling-seed 1 --no-semantic-evidence
python run_harness.py --benchmark RTLLM2 --sampling-seed 2 --no-wave-memory
```

RealBench module tasks use the original `problems` specifications with Markdown
image links removed before prompting. Evaluation continues to use the same
verification assets.

The default acceptance policy retains the best evaluated RTL across outer
attempts. Function pass ranks above syntax pass; among syntax-passing versions,
fewer mismatches rank higher. Wave-debug output is re-evaluated before it can
replace the current best code. Use `--accept-policy last` for the previous
last-attempt behavior.

Retrieved RTL candidates are compatibility-gated by default. For RealBench, a
candidate must define the requested top module with balanced
`module`/`endmodule` declarations; otherwise the harness falls back to the
current generation answer. Use `--candidate-compatibility off` for ablation.

RealBench module tasks default to `--realbench-contract strict`, which adds
headers, macros, parameters, and module interfaces derived from task-local
reference assets as structural context. Use `--realbench-contract off` to
exclude this reference-derived context and supply only the textual
specification to the model.

After the first syntax-passing candidate, `--repair-base-policy best_syntax`
reuses that best candidate for later refinement and wave debugging. Large
rewrites are rejected using `--max-local-patch-lines` and
`--max-local-patch-ratio`. Use `--repair-base-policy off` for ablation.

For unchanged RTL and an unchanged functional failure signature, wave debugging
may run twice by default. The second call receives the first call's rejected
hypotheses and repair history. Configure this with
`--max-wave-calls-per-signature`.

Each run writes:

- generated RTL under `<model>/<run_id>/`
- summary CSV under `result/<run_id>.csv`
- checkpoint under `result/<run_id>_checkpoint.json`
- complete run configuration under `result/<run_id>_run_config.json`
- token CSV under `result/<run_id>_token_usage.csv`
- structured traces under `result/harness_traces/<run_id>/<task>/`

For RTLLM2, iterative evaluations use `data/RTLLM_V2_WAVE`; the selected final
RTL is scored independently with `data/RTLLM_v2`. See
`docs/ablation_controls.md` for all paper controls.

