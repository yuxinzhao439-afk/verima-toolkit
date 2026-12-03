from __future__ import annotations

import csv
import inspect
import os
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, Optional


_FIELDNAMES = [
    "timestamp",
    "run_id",
    "model",
    "benchmark",
    "task",
    "phase",
    "spec_source",
    "image_count",
    "sampling_seed",
    "caller",
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
]

_state = threading.local()
_default_path = Path("result") / "token_usage.csv"


def configure_token_tracker(path: str | Path, **context: Any) -> None:
    """Set output CSV path and optional default context for subsequent LLM calls."""

    _state.path = Path(path)
    if not hasattr(_state, "context"):
        _state.context = {}
    _state.context.update({k: v for k, v in context.items() if v is not None})


def set_token_context(**context: Any) -> None:
    if not hasattr(_state, "context"):
        _state.context = {}
    _state.context.update({k: v for k, v in context.items() if v is not None})


@contextmanager
def token_context(**context: Any) -> Iterator[None]:
    previous = dict(getattr(_state, "context", {}))
    set_token_context(**context)
    try:
        yield
    finally:
        _state.context = previous


def _usage_value(usage: Any, key: str) -> int:
    if usage is None:
        return 0
    if isinstance(usage, dict):
        return int(usage.get(key, 0) or 0)
    return int(getattr(usage, key, 0) or 0)


def _caller_name() -> str:
    for frame in inspect.stack()[2:]:
        module = inspect.getmodule(frame.frame)
        module_name = module.__name__ if module else Path(frame.filename).stem
        if module_name not in {"token_tracker", "utils"}:
            return f"{module_name}.{frame.function}"
    return ""


def log_token_usage(
    *,
    model: str,
    usage: Any,
    phase: Optional[str] = None,
    **context: Any,
) -> None:
    """Append one token-usage row. Missing usage fields are recorded as 0."""

    path = Path(os.environ.get("TOKEN_USAGE_CSV", str(getattr(_state, "path", _default_path))))
    merged: Dict[str, Any] = dict(getattr(_state, "context", {}))
    merged.update({k: v for k, v in context.items() if v is not None})
    if phase is not None:
        merged["phase"] = phase

    row = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "run_id": merged.get("run_id", ""),
        "model": model,
        "benchmark": merged.get("benchmark", ""),
        "task": merged.get("task", ""),
        "phase": merged.get("phase", ""),
        "spec_source": merged.get("spec_source", ""),
        "image_count": merged.get("image_count", ""),
        "sampling_seed": merged.get("sampling_seed", ""),
        "caller": _caller_name(),
        "prompt_tokens": _usage_value(usage, "prompt_tokens"),
        "completion_tokens": _usage_value(usage, "completion_tokens"),
        "total_tokens": _usage_value(usage, "total_tokens"),
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=_FIELDNAMES)
        if write_header:
            writer.writeheader()
        writer.writerow(row)
