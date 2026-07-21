# Benchmark Evaluation Policy

## RTLLM2

We use `data/RTLLM_v2` as the primary RTLLM2 evaluation benchmark. Its
original self-checking testbenches define the default pass/fail result.

During validation, we found several benchmark-side issues in the original
testbenches. When a testbench is demonstrably flawed, we cross-validate with
`data/RTLLM_V2_WAVE`, which adds reference models and mismatch accounting for
waveform-guided debugging. `RTLLM_V2_WAVE` is therefore an auxiliary
adjudication and debugging dataset, not a pure copy of the original RTLLM2
benchmark.

Corrected results should be reported only when the original testbench also
fails on the golden/reference RTL, or when the failure is caused by a
testbench-side compatibility/path issue rather than the generated DUT.

Known benchmark-side issues:

| Task | Issue | Policy |
| --- | --- | --- |
| `clkgenerator` | Original testbench contains an extra `end`; after fixing syntax, the self-check remains phase-misaligned and fails on golden RTL. | Use reference-based adjudication only after documenting the original golden failure. |
| `ring_counter` | Original testbench uses whole-array initialization unsupported by the current Icarus Verilog flow. Golden RTL cannot compile under this testbench. | Treat as testbench compatibility issue; use corrected/reference-based result with note. |
| `alu` | Testbench hard-codes auxiliary data paths under `data/RTLLM/...` rather than `data/RTLLM_v2/...`. Temporary simulation working directories can cause false functional failures. | Fix/normalize paths before evaluating; do not count path failures as DUT failures. |
| `calendar` | Same hard-coded auxiliary data path issue as `alu`. | Fix/normalize paths before evaluating; do not count path failures as DUT failures. |
| `fixed_point_substractor` | Evaluators that infer top modules directly from task IDs can mishandle spelling/top-name differences. | Extract the real top/module expectation from the testbench before evaluation. |

Recommended paper wording:

> We use `RTLLM_v2` as the primary evaluation benchmark. During evaluation, we
> identified several benchmark-side issues in the original testbenches,
> including syntactic errors, simulator-incompatible constructs, and hard-coded
> auxiliary-data paths. For these cases, we cross-validated with the
> `RTLLM_V2_WAVE` reference-based testbenches and report corrected results only
> when the original testbench was shown to fail even on the golden/reference
> design.

## RTL Retrieval Database

The retrieval database released with the toolkit must not contain benchmark
solutions or task-overlapping RTL modules. Run:

```bash
python scripts/audit_rtl_database_overlap.py
```

The expected release result is:

- `id_overlaps`: empty
- `module_overlaps`: empty
- `exact_code_matches`: empty

