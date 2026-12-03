from __future__ import annotations


class WaveDebugAgentPair:
    def run(
        self,
        *,
        benchmark: str,
        task_id: str,
        spec: str,
        code: str,
        code_path: str,
        func_log: str,
        wave_path: str,
        model: str,
        trace_level: int = 2,
        max_iteration: int = 3,
        mode: str = "pair",
        fixed_context: str = "",
        previous_debug_history: list[dict] | None = None,
        use_semantic_evidence: bool = True,
        use_wave_memory: bool = True,
        use_online_research: bool = True,
    ):
        try:
            if mode == "single":
                from new_wave_debug import wave_debugging_single_agent

                runner = wave_debugging_single_agent
            elif mode == "pair":
                from new_wave_debug import wave_debugging

                runner = wave_debugging
            else:
                raise ValueError("mode must be 'pair' or 'single'")

            return runner(
                benchmark,
                task_id,
                spec,
                code,
                code_path,
                func_log,
                wave_path,
                trace_level=trace_level,
                mymodel=model,
                max_iteration=max_iteration,
                fixed_context=fixed_context,
                previous_debug_history=previous_debug_history,
                use_semantic_evidence=use_semantic_evidence,
                use_wave_memory=use_wave_memory,
                use_online_research=use_online_research,
            )
        except Exception as exc:  # noqa: BLE001 - keep baseline code on debug failure
            print(f"[Wave debug fallback] wave debugging failed: {type(exc).__name__}: {exc}")
            return code, 0, 0, [
                {
                    "attempt_id": 0,
                    "status": "wave_debug_failed",
                    "actual_result": f"{type(exc).__name__}: {exc}",
                }
            ]
