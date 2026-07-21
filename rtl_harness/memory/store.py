from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class JsonlMemoryStore:
    """Small append-only JSONL memory store.

    This is deliberately simple so existing reflection/insight/debug lists can
    be persisted without changing their payload shape.
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, kind: str, payload: dict[str, Any]) -> None:
        row = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "kind": kind,
            **payload,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

