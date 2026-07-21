# RealBench V0 vs V1 Analysis

## Scope

- V0: legacy `tolology.py`, original RealBench specifications, DeepSeek V4 Flash.
- V0 source: `result/deepseek-v4-flash-real-module-one-retry-token.csv`.
- V1: componentized harness, original RealBench specifications, DeepSeek V4 Flash.
- V1 source: merged completed results from:
  - `run_0604_191921_0e81b70f` through `e203_core` (24 tasks)
  - `run_0605_104813_57cf7bb0` from `e203_cpu` through `e203_srams` (36 tasks)
- Detailed 60-task table: `analysis/realbench_v0_v1_comparison.csv`.
- Raw attempt review: `analysis/realbench_v0_v1_regression_review.csv`.

## Aggregate Result

| Metric | V0 | V1 | Delta |
|---|---:|---:|---:|
| Syntax pass | 37/60 | 42/60 | +5 |
| Function pass | 17/60 | 12/60 | -5 |
| Token cost | 35,469,105 | 33,657,003 | -1,812,102 |

V1 improved syntax coverage but lost functional successes. The regression is
concentrated in seven complex E203 tasks rather than being benchmark-wide.

## Changed Tasks

Syntax improved in ten tasks:

`aes_inv_cipher_top`, `e203_biu`, `e203_cpu_top`, `e203_exu`,
`e203_exu_alu_csrctrl`, `e203_exu_alu_dpath`, `e203_ifu_ift2icb`,
`e203_lsu`, `sd_cmd_master`, `sd_data_serial_host`.

Function improved in one task:

`e203_exu_alu_csrctrl`.

V0 pass to V1 fail:

| Task | Regression | V1 attempt pattern | Primary cause |
|---|---|---|---|
| `e203_dtcm_ctrl` | syntax + function | fail -> syntax pass -> fail | handoff loss |
| `e203_dtcm_ram` | syntax + function | syntax fail x3 | context loss |
| `e203_exu_decode` | function | function fail x3 | prompt burden |
| `e203_exu_excp` | syntax | function fail -> function fail -> syntax fail | handoff loss |
| `e203_exu_nice` | function | 336 -> 134 -> 359 mismatches | handoff loss |
| `e203_exu_regfile` | syntax + function | syntax fail x3 | context loss |
| `e203_ifu` | syntax + function | syntax fail x3 | context loss |

`e203_exu_decode` and `e203_exu_nice` retained syntax pass but lost function
pass. `e203_exu_excp` was only a syntax regression because V0 did not function
pass.

## Raw Trace Findings

All 21 attempt records for the seven regression tasks were inspected. Their
generation answers and final RTL were also checked for structural completeness.

### Handoff loss

This is the strongest harness-specific issue.

- None of the 21 candidate selections matched the target task.
- Examples include `altera_dpram_16x32_2` for DTCM control/RAM,
  `vscale_csr_file_3` for decoder/exception logic, and
  `ztex_ufm1_15d3_3` for IFU integration.
- Candidate selection replaces the generated answer before refinement, so a
  large part of the task-specific generation can be discarded.
- The controller records only the final attempt, without best-so-far rollback.
- `e203_dtcm_ctrl` reached syntax pass on attempt 2 but ended syntax fail.
- `e203_exu_excp` reached syntax pass twice but ended syntax fail.
- `e203_exu_nice` improved from 336 to 134 mismatches, then ended at 359.

### Context loss

- DTCM RAM and IFU repairs dropped Verilog macro backticks or used undefined
  macro names.
- IFU repairs repeatedly guessed ports that did not exist in
  `e203_ifu_ifetch`/`e203_ifu_ift2icb`.
- Register-file repairs alternated between missing dependencies, missing macro
  definitions, and locally redefining helper modules that collided with the
  evaluation compilation unit.
- The retrieved knowledge was usually generic Verilog textbook material, not
  the exact E203 interface/header contract needed by these tasks.

### Prompt burden

This mainly affected `e203_exu_decode` and `e203_exu_excp`.

- Decoder generation had to reconstruct RV32I/RV32M/RV32A/RV32C decoding and a
  large packed information bus. All three attempts produced 100000 mismatches.
- Exception handling combined trap priority, WFI, debug entry, CSR updates and
  flush address calculation. Two syntax-passing attempts both had 10014
  mismatches.
- These two tasks alone used 2,050,277 V1 tokens, much of it in wave debugging.

### Extractor and truncation

No direct evidence supports either as a primary regression cause.

- All 21 generation answers contained balanced `module`/`endmodule` content.
- Every final RTL file contained a complete module ending.
- No empty-response event was present in these traces.
- The observed failures are semantic, interface, macro, and state-retention
  failures, not visibly truncated responses.

## Recommended Manual Improvements

1. Add best-so-far acceptance and rollback.
   Rank attempts by function pass, syntax pass, mismatch count, then compile
   error count. Never replace a syntax-passing candidate with a syntax failure.

2. Gate candidate selection by compatibility.
   Require matching top-module role, required ports/macros, and dependency
   family. Fall back to the generated answer when the candidate is unrelated.

3. Preserve explicit RealBench interface context.
   Supply the exact top-module interface, available include files, macro names,
   and callable submodule port signatures to generation and every repair stage.

4. Use patch-oriented repair after syntax pass.
   Once syntax passes, wave/reflection agents should edit the current best code
   rather than restarting generation from a new external candidate.

5. Reduce prompt burden for complex modules.
   Split decoder/exception work into interface extraction, behavior checklist,
   implementation, and focused repair. Avoid repeatedly appending generic
   textbook knowledge and full historical context.

6. Add deterministic pre-evaluation validators.
   Check macro backticks, unresolved modules, duplicate module definitions,
   mixed positional/named ports, and submodule port names before invoking
   Verilator.

## Priority

The first manual change should be best-so-far rollback plus candidate
compatibility gating. Those two changes directly address five of the seven
regression tasks and are lower risk than rewriting prompts.
