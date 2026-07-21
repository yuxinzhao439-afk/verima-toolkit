# Release Manifest

This release is intended as a ready-to-use, anonymous toolkit artifact for the
paper evaluation workflow.

## Included

- Componentized RTL harness entry point: `run_harness.py`
- Editable install metadata: `pyproject.toml`
- Runtime dependency lists: `requirements.txt` and `requirements-dev.txt`
- Local configuration template: `.env.example`
- Fast readiness check: `scripts/smoke_check.py`
- Lightweight tests under `tests/`
- Primary benchmark data for `RTLLM_v2`
- Auxiliary `RTLLM_V2_WAVE` reference-based debug/adjudication data
- VerilogEval2 data under `data/verilog_Eval_v2`
- A 50-record RTL vector database and source JSON files under `data/RTL_database`
- Benchmark policy documentation under `docs/benchmark_evaluation_policy.md`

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
```

The RealBench loader test is skipped when RealBench data is not configured.
