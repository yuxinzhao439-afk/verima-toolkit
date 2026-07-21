from __future__ import annotations

import os
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def realbench_root() -> Path | None:
    env_root = os.environ.get("REALBENCH_ROOT")
    if env_root:
        return Path(env_root)
    bundled = REPO_ROOT / "data" / "RealBench"
    if bundled.exists():
        return bundled
    return None
