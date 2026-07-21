from __future__ import annotations

class InsightAgent:
    def run(self, *, history: str, model: str) -> str:
        try:
            import insight

            return insight.get_insight(history, model) or ""
        except Exception as exc:  # noqa: BLE001 - insight should not affect pass/fail
            print(f"[Insight fallback] insight failed: {type(exc).__name__}: {exc}")
            return ""
