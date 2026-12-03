# Benchmark Evaluation Policy

## RTLLM2

RTLLM2 uses two evaluation paths:

- `data/RTLLM_V2_WAVE` is loaded during generation and iterative debugging. It
  adds VCD generation, per-output and total mismatch counts, and first-mismatch
  timestamps to all 50 tasks.
- `data/RTLLM_v2` is the independent final-scoring harness. The final RTL
  selected by each method is evaluated once with this harness. Reported syntax
  and functional pass rates use this result.

The final-scoring harness retains the original testbench for 42 tasks. The
following eight task evaluators include compatibility or functional-checking
corrections in both datasets, keeping the WAVE extension and final scorer on
the same functional criterion:

| Task | Correction |
| --- | --- |
| `parallel2serial` | Instantiate the specification-required DUT instead of the verified reference module. |
| `freq_divbyeven` | Connect the evaluator to the specification-required `freq_diveven` module. |
| `fixed_point_adder` | Use valid random inputs and correct the expected-result calculation. |
| `fixed_point_substractor` | Correct the stimulus and expected result, and align the testbench top name with the runner. |
| `clkgenerator` | Align initialization and checking with the golden design's initial clock phase. |
| `radix2_div` | Correct request driving, result sampling, and the `res_ready` handshake. |
| `ring_counter` | Use simulator-compatible initialization, correct the checking sequence, and remove the unconditional pass. |
| `asyn_fifo` | Use the corrected reset, stimulus, and checking procedure. |

Every corrected testbench is validated with the benchmark-provided golden
design. `data/RTLLM_v2` provides the common final scorer for VeriMA and the
reproduced baselines; method-specific search and feedback remain part of each
method's internal workflow.

## RealBench

The RealBench configuration defaults to `--realbench-contract strict`, as in
the main RealBench results reported in the paper. This mode derives headers,
macros, parameters, and module interfaces from task-local reference assets and
adds that structural verification contract to the model context without
exposing reference implementation logic or testbench behavior. Set
`--realbench-contract off` to exclude all reference-derived context and supply
only the textual specification; reference RTL and verification assets remain
evaluator-only in this contract-disabled setting.

## RTL Retrieval Database

The retrieval pool is audited against evaluation tasks using three criteria:
normalized task ID, module name, and exact normalized RTL code. Run:

```bash
python scripts/audit_rtl_database_overlap.py --fail-on-overlap
```

A successful audit reports empty `id_overlaps`, `module_overlaps`, and
`exact_code_matches` fields, with `passed` set to `true`.
