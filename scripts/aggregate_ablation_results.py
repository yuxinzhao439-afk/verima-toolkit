#!/usr/bin/env python3
"""Aggregate checkpoint + token_calls into per-experiment CSV (RTLLM2 50 tasks)."""

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RTLLM2_BASE = REPO_ROOT / "result" / "ablation" / "RTLLM2" / "deepseek-v4-flash"

# Standard 50 tasks (order from wave_wo_online_search.csv)
RTLLM2_TASKS = [
    "adder_8bit", "adder_16bit", "adder_32bit", "adder_pipe_64bit", "adder_bcd",
    "sub_64bit", "multi_8bit", "multi_16bit", "multi_booth_8bit", "multi_pipe_4bit",
    "multi_pipe_8bit", "div_16bit", "radix2_div", "comparator_3bit", "comparator_4bit",
    "accu", "fixed_point_adder", "fixed_point_substractor", "float_multi", "asyn_fifo",
    "LIFObuffer", "right_shifter", "LFSR", "barrel_shifter", "fsm",
    "sequence_detector", "counter_12", "JC_counter", "ring_counter", "up_down_counter",
    "signal_generator", "square_wave", "clkgenerator", "instr_reg", "ROM",
    "RAM", "alu", "pe", "freq_div", "freq_divbyeven", "freq_divbyodd", "freq_divbyfrac",
    "calendar", "traffic_light", "width_8to16", "synchronizer", "edge_detect",
    "pulse_detect", "parallel2serial", "serial2parallel",
]

RUN_TS_RE = re.compile(r"run_(\d{4}_\d{6})_")
RESULT_KEYS = (
    "syntax_success",
    "func_success",
    "debug_syntax_success",
    "debug_func_success",
    "entered_wave_debug",
    "recovered_by_wave_debug",
    "outer_attempts",
    "wave_debug_iter",
    "last_wave_debug_iter",
    "total_wave_debug_iter",
    "num_wave_debug_calls",
    "debug_mismatch_count",
    "final_mismatch_count",
    "final_scoring_status",
)
TOKEN_KEYS = ("prompt_tokens", "completion_tokens", "total_tokens")


def parse_run_ts(path: Path) -> tuple[str, datetime | None]:
    m = RUN_TS_RE.search(path.name)
    run_ts = m.group(1) if m else ""
    dt = None
    if run_ts:
        try:
            dt = datetime.strptime(run_ts, "%m%d_%H%M%S")
        except ValueError:
            pass
    return run_ts, dt


def executed_tasks_for_run(exp_dir: Path, run_ts: str, result_dic: dict) -> set[str]:
    """Tasks actually run in this session (from paired token_calls, else result_dic keys)."""
    token_path = exp_dir / f"token_calls_{run_ts}.jsonl"
    if token_path.is_file():
        tasks: set[str] = set()
        with token_path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                task = json.loads(line).get("task")
                if task:
                    tasks.add(task)
        return tasks
    return set(result_dic.keys())


def load_checkpoints(exp_dir: Path) -> dict[str, dict]:
    """Per task: latest result from an executed run with newest run timestamp."""
    best: dict[str, tuple[tuple[str, datetime | None, str], dict]] = {}

    for ckpt_path in sorted(exp_dir.glob("run_*_checkpoint.json")):
        run_ts, run_dt = parse_run_ts(ckpt_path)
        with ckpt_path.open(encoding="utf-8") as f:
            data = json.load(f)
        result_dic = data.get("result_dic") or {}
        executed = executed_tasks_for_run(exp_dir, run_ts, result_dic)
        json_ts = data.get("timestamp", "")
        json_dt = None
        if json_ts:
            try:
                json_dt = datetime.fromisoformat(json_ts)
            except ValueError:
                pass
        sort_key = (run_ts, run_dt or datetime.min, json_ts)

        for task in executed:
            metrics = result_dic.get(task)
            if metrics is None:
                continue
            row = {k: metrics.get(k, 0) for k in RESULT_KEYS}
            prev = best.get(task)
            if prev is None or sort_key > prev[0]:
                best[task] = (sort_key, row)

    return {task: row for task, (_, row) in best.items()}


def load_tokens(exp_dir: Path) -> dict[str, dict[str, int]]:
    totals: dict[str, dict[str, int]] = {}
    for jsonl_path in sorted(exp_dir.glob("token_calls_*.jsonl")):
        with jsonl_path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                task = rec.get("task")
                if not task:
                    continue
                if task not in totals:
                    totals[task] = {k: 0 for k in TOKEN_KEYS}
                for k in TOKEN_KEYS:
                    totals[task][k] += int(rec.get(k) or 0)
    return totals


def aggregate(exp_name: str) -> dict:
    exp_dir = RTLLM2_BASE / exp_name
    if not exp_dir.is_dir():
        raise FileNotFoundError(exp_dir)

    results = load_checkpoints(exp_dir)
    tokens = load_tokens(exp_dir)

    rows = []
    missing_result = []
    missing_token = []

    for task in RTLLM2_TASKS:
        res = results.get(task)
        tok = tokens.get(task)
        if res is None:
            missing_result.append(task)
        if tok is None:
            missing_token.append(task)

        rows.append({
            "design_name": task,
            **({key: res.get(key, "") for key in RESULT_KEYS} if res else {
                key: "" for key in RESULT_KEYS
            }),
            "prompt_tokens": tok["prompt_tokens"] if tok else "",
            "completion_tokens": tok["completion_tokens"] if tok else "",
            "total_tokens": tok["total_tokens"] if tok else "",
        })

    out_path = exp_dir / f"{exp_name}.csv"
    fieldnames = [
        "design_name", *RESULT_KEYS,
        "prompt_tokens", "completion_tokens", "total_tokens",
    ]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)

    sum_prompt = sum(tokens[t]["prompt_tokens"] for t in RTLLM2_TASKS if t in tokens)
    sum_completion = sum(tokens[t]["completion_tokens"] for t in RTLLM2_TASKS if t in tokens)
    sum_total = sum(tokens[t]["total_tokens"] for t in RTLLM2_TASKS if t in tokens)

    return {
        "exp_name": exp_name,
        "out_path": out_path,
        "data_rows": len(rows),
        "missing_result": missing_result,
        "missing_token": missing_token,
        "sum_prompt": sum_prompt,
        "sum_completion": sum_completion,
        "sum_total": sum_total,
        "wave_entries": sum(
            int(results[t].get("entered_wave_debug") or 0)
            for t in RTLLM2_TASKS
            if t in results
        ),
        "recoveries": sum(
            int(results[t].get("recovered_by_wave_debug") or 0)
            for t in RTLLM2_TASKS
            if t in results
        ),
        "checkpoint_files": len(list(exp_dir.glob("run_*_checkpoint.json"))),
        "token_files": len(list(exp_dir.glob("token_calls_*.jsonl"))),
    }


def main() -> None:
    experiments = sys.argv[1:] if len(sys.argv) > 1 else ["wo_memory_all", "wave_single_agent"]
    for exp in experiments:
        report = aggregate(exp)
        print(f"\n=== {report['exp_name']} ===")
        print(f"Output: {report['out_path']}")
        print(f"Checkpoints: {report['checkpoint_files']}, token jsonl: {report['token_files']}")
        print(f"Data rows: {report['data_rows']} (expect 50)")
        print(f"Missing result ({len(report['missing_result'])}): {report['missing_result'] or 'none'}")
        print(f"Missing token ({len(report['missing_token'])}): {report['missing_token'] or 'none'}")
        print(
            f"Total tokens — prompt: {report['sum_prompt']:,}, "
            f"completion: {report['sum_completion']:,}, total: {report['sum_total']:,}"
        )
        print(
            f"Wave-debug entries: {report['wave_entries']}; "
            f"recoveries: {report['recoveries']}"
        )
        out = report["out_path"]
        lines = out.read_text(encoding="utf-8").splitlines()
        print(f"Header: {lines[0]}")
        print(f"First data: {lines[1] if len(lines) > 1 else 'N/A'}")
        print(f"Last data:  {lines[-1] if len(lines) > 1 else 'N/A'}")


if __name__ == "__main__":
    main()
