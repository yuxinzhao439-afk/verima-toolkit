# RealBench targeted rerun analysis

Run: `run_0614_155821_13f9475f`

Configuration:

- model: `deepseek-v4-flash`
- benchmark: `realbench_module`
- spec source: `original`
- accept policy: `best`
- candidate compatibility: `strict`

## Result summary

| Task | V0 syntax/function | Old V1 syntax/function | Rerun syntax/function | Rerun token |
|---|---:|---:|---:|---:|
| e203_dtcm_ctrl | 1/1 | 0/0 | 1/1 | 131,119 |
| e203_dtcm_ram | 1/1 | 0/0 | 1/1 | 307,469 |
| e203_exu_decode | 1/1 | 1/0 | 1/1 | 641,356 |
| e203_exu_excp | 1/0 | 0/0 | 1/0 | 603,449 |
| e203_exu_nice | 1/1 | 1/0 | 1/0 | 619,333 |
| e203_exu_regfile | 1/1 | 0/0 | 0/0 | 300,813 |
| e203_ifu | 1/1 | 0/0 | 0/0 | 355,815 |
| **Total** | **7/6** | **2/0** | **5/3** | **2,959,354** |

The rerun recovered three syntax passes and three functional passes relative to
the old harness results for these seven tasks.

If these rerun results replace the corresponding old V1 results, the composite
60-task result becomes 45/60 syntax and 15/60 function. This is a merged
comparison, not a fresh full 60-task run.

## Policy evidence

- All 18 candidate selections used `generation_fallback`.
- Every retrieved candidate failed strict compatibility, usually because the
  target module was missing and there was no specification-port overlap.
- Best-so-far rejected seven non-improving candidates and performed four final
  rollbacks.
- On `e203_exu_excp`, wave repair regressed from syntax pass to syntax fail.
  Best-so-far rejected it and restored the syntax-passing candidate.
- On `e203_exu_regfile` and `e203_ifu`, later attempts were no better than the
  first attempt, so the final rollback retained the least-bad candidate.

This directly addresses the two previously identified regression mechanisms:
unrelated retrieved candidates and later retries overwriting better outputs.

## Remaining failures

### e203_exu_nice

The task now compiles and wave debug makes measurable progress:

- attempt 2: 314 mismatched samples
- attempt 3 before final wave repair: 313
- final retained candidate: 135

The remaining errors are concentrated in request/commit and multi-cycle tag
handshakes: `nice_o_valid`, `nice_req_valid`, `nice_o_itag_valid`,
`nice_o_itag`, and `nice_rsp_multicyc_ready`. This is a functional modeling
problem, not an evaluator or extraction failure.

### e203_exu_regfile

All three attempts fail compilation because generated RTL uses E203 names as
undefined identifiers, especially `E203_RFIDX_WIDTH`, `E203_RFREG_NUM`, and
`E203_XLEN`. The retry feedback recognizes the issue but does not reliably
translate it into valid macro definitions or backtick macro references.

### e203_ifu

Attempt 1 uses undefined E203 width identifiers. Attempts 2 and 3 then treat
those global macros as parameter overrides on `e203_ifu_ifetch` and
`e203_ifu_ift2icb`, but those submodules do not expose such parameters.
The failure is therefore a macro-versus-parameter misunderstanding in generated
RTL, not a simulator setup problem.

### e203_exu_excp

The final retained candidate compiles but has 10,014 mismatched samples. Wave
repair introduced an illegal procedural initialization of `step_req_nxt` while
it was also continuously assigned. Best-so-far correctly rejected that repair.
This task now matches V0's syntax/function outcome.

## Token comparison

- rerun: 2,959,354 total tokens
  - prompt: 2,419,026
  - completion: 540,328
- old V1 for the same seven tasks: 4,577,021
- V0 for the same seven tasks: 3,647,873

The rerun used 1,617,667 fewer tokens than old V1 (-35.3%) and 688,519 fewer
than V0 (-18.9%).

## Conclusion

The two changes are effective and should remain enabled. Strict compatibility
removed the unrelated-candidate handoff failure, while best-so-far prevented
retry and wave-debug regressions from becoming final outputs.

The next improvement target is narrower: add E203 macro/include discipline to
generation and refinement prompts or validation, then improve functional repair
for handshake-heavy modules. A full 60-task rerun is still needed before
treating the composite 45/60 syntax and 15/60 function figures as the new
official harness result.
