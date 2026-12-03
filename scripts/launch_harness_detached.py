from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch run_harness.py as a detached process.")
    parser.add_argument("--benchmark", required=True)
    parser.add_argument("--realbench_system", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--start_task", default=None)
    parser.add_argument("--max_tasks", default=None)
    parser.add_argument("--sampling_seed", type=int, default=1)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--top_p", type=float, default=1.0)
    parser.add_argument("--max_tokens", type=int, default=32768)
    args, passthrough = parser.parse_known_args()

    repo_root = Path(__file__).resolve().parents[1]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_log = repo_root / "result" / f"{args.benchmark}_run_{timestamp}.out.log"
    err_log = repo_root / "result" / f"{args.benchmark}_run_{timestamp}.err.log"
    out_log.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "run_harness.py",
        "--benchmark",
        args.benchmark,
    ]
    if args.realbench_system:
        cmd += ["--realbench_group", args.realbench_system]
    if args.model:
        cmd += ["--model", args.model]
    if args.start_task:
        cmd += ["--start_task", args.start_task]
    if args.max_tasks:
        cmd += ["--max_tasks", args.max_tasks]
    cmd += [
        "--sampling-seed",
        str(args.sampling_seed),
        "--temperature",
        str(args.temperature),
        "--top-p",
        str(args.top_p),
        "--max-tokens",
        str(args.max_tokens),
    ]
    cmd += passthrough

    creationflags = 0
    if sys.platform.startswith("win"):
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP

    out_f = out_log.open("w", encoding="utf-8", errors="replace")
    err_f = err_log.open("w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        cmd,
        cwd=str(repo_root),
        stdout=out_f,
        stderr=err_f,
        stdin=subprocess.DEVNULL,
        close_fds=False,
        creationflags=creationflags,
    )

    print(
        json.dumps(
            {
                "pid": proc.pid,
                "cmd": cmd,
                "out_log": str(out_log),
                "err_log": str(err_log),
                "started": datetime.now().isoformat(timespec="seconds"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
