# Release Manifest

This release provides the research artifact for the VeriMA evaluation
workflow.

## Included

- Componentized RTL harness entry point: `run_harness.py`
- Editable install metadata: `pyproject.toml`
- Runtime dependency lists: `requirements.txt` and `requirements-dev.txt`
- Local configuration template: `.env.example`
- Fast readiness check: `scripts/smoke_check.py`
- Common final-output scorer: `scripts/score_rtllm2_outputs.py`
- Lightweight tests under `tests/`
- Corrected `RTLLM_v2` final-scoring data: 42 unchanged and 8 corrected evaluators
- `RTLLM_V2_WAVE`, the 50-task waveform and mismatch-feedback extension used during iterative debugging
- VerilogEval2 data under `data/verilog_Eval_v2`
- A 50-record RTL vector database and source JSON files under `data/RTL_database`
- Benchmark policy documentation under `docs/benchmark_evaluation_policy.md`
- Explicit run configuration, sampling seed, token usage, recovery metrics, and final-scoring traces

## Excluded

- API keys, local `.env` files, and machine-specific absolute paths
- Generated experiment outputs under `result/`, `testRes/`, model output
  directories, and temporary working directories
- RealBench data, Cygwin, Verilator, and other platform-specific external tools
- Raw textbook/source material and vectorstore build artifacts used to construct
  the optional Pinecone knowledge index
- Legacy RTLLM_v1 and old VerilogEval_1 datasets
- Local editor and agent state such as `.idea/`, `.agents/`, and `.codex/`

## Optional External Configuration

The standard RTLLM_v2 and VerilogEval2 flows require Python dependencies,
`iverilog`, `vvp`, and at least one configured LLM provider key.

Knowledge retrieval is optional. Configure `PINECONE_API_KEY`,
`PINECONE_INDEX_HOST`, and `OPENAI_API_KEY` to use the Pinecone-backed
knowledge index. If Pinecone is not configured, the harness falls back to an
empty retrieved-knowledge context.

RealBench is an optional module-level use case. To run it, place a RealBench
checkout under `data/RealBench` or set `REALBENCH_ROOT`, then configure the
required local `bash`/Cygwin, `make`, and Verilator environment.

## Validation

Before running full LLM experiments, use:

```bash
python scripts/smoke_check.py
pytest -q
python scripts/validate_rtllm2_golden.py --all
python scripts/audit_rtl_database_overlap.py --fail-on-overlap
```

The default RealBench configuration uses the strict verification contract
reported for the paper's main RealBench results. Use
`--realbench-contract off` for the contract-disabled, text-only setting. The
default LLM sampling configuration is recorded in every run and uses
temperature 1.0, top-p 1.0, maximum output tokens 32,768, and sampling seed 1
unless explicitly overridden.

The RealBench loader test is skipped when RealBench data is not configured.
