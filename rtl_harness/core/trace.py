from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


def _json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return asdict(value)
    return str(value)


class TraceLogger:
    """Append-only JSONL trace logger for component observability."""

    def __init__(self, trace_dir: Path):
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)
        self.trace_path = self.trace_dir / "trace.jsonl"

    def event(self, event_type: str, **payload: Any) -> None:
        row = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "event": event_type,
            **payload,
        }
        with self.trace_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=_json_default) + "\n")

    def write_artifact(self, name: str, content: str) -> Path:
        path = self.trace_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", errors="replace")
        return path

