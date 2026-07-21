from __future__ import annotations

class ReflectionAgent:
    def run(self, *, history: str, model: str, log: str) -> str:
        try:
            import reflection

            return reflection.get_reflection(history, model, log) or ""
        except Exception as exc:  # noqa: BLE001 - reflection is non-blocking memory
            print(f"[Reflection fallback] reflection failed: {type(exc).__name__}: {exc}")
            return ""
