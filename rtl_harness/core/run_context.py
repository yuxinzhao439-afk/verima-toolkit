from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


def safe_name(text: object) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(text)).strip("_") or "run"


def make_run_id(model: str, benchmark: str, task_ids: list[str], now_str: Optional[str] = None) -> str:
    now_str = now_str or datetime.now().strftime("%m%d_%H%M%S")
    digest_src = "|".join([model, benchmark, ",".join(task_ids)])
    digest = hashlib.sha1(digest_src.encode("utf-8")).hexdigest()[:8]
    return safe_name(f"run_{now_str}_{digest}")


@dataclass
class RunContext:
    model: str
    benchmark: str
    run_id: str
    result_dir: Path = Path("result")
    test_result_dir: Path = Path("testRes")
    generated_root: Optional[Path] = None
    extra: dict[str, object] = field(default_factory=dict)

    def code_dir(self) -> Path:
        if self.generated_root is not None:
            return self.generated_root
        return Path(safe_name(self.model)) / self.run_id

    def code_path(self, task_id: str) -> Path:
        return self.code_dir() / f"{task_id}.v"

    def trace_dir(self, task_id: str) -> Path:
        return self.result_dir / "harness_traces" / self.run_id / task_id

    def token_usage_path(self) -> Path:
        return self.result_dir / f"{self.run_id}_token_usage.csv"

