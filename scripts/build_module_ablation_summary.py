#!/usr/bin/env python3
"""Build RTLLM2 module-level ablation summary table (3 modules + baseline)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ABLATION = REPO / "result" / "ablation" / "RTLLM2" / "deepseek-v4-flash"
OUT = ABLATION / "analysis_tables" / "module_ablation_summary.csv"

BASELINE_CSV = REPO / "0518-deepseek-v4-flash.csv"
BASELINE_TOKENS = 3_400_000

EXPERIMENTS = [
    {
        "setting": "Baseline (VeriMA)",
        "setting_id": "baseline",
        "module_removed": "—",
        "csv": None,
        "use_baseline_file": True,
    },
    {
        "setting": "w/o Memory Module",
        "setting_id": "wo_memory_all",
        "module_removed": "insight, reflection, wave_debug_memory",
        "csv": ABLATION / "wo_memory_all" / "wo_memory_all.csv",
    },
    {
        "setting": "w/o Knowledge Module",
        "setting_id": "wo_all_knowledge",
        "module_removed": "candidate, RAG, online research",
        "csv": ABLATION / "wo_all_knowledge" / "wo_all_knowledge.csv",
    },
    {
        "setting": "w/o Multi-Agent Wave Debug",
        "setting_id": "wave_single_agent",
        "module_removed": "multi-agent wave debug (single-agent mode)",
        "csv": ABLATION / "wave_single_agent" / "wave_single_agent.csv",
    },
]


def load_rows(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            name = (r.get("design_name") or "").strip()
            if not name:
                continue

            def num(k: str, alt: str | None = None) -> int | None:
                for key in [k] + ([alt] if alt else []):
                    v = r.get(key)
                    if v not in (None, ""):
                        return int(float(v))
                return None

            rows.append({
                "design_name": name,
                "syntax_success": num("syntax_success", "syn_success"),
                "func_success": num("func_success"),
                "wave_debug_iter": num("wave_debug_iter", "wave_iter") or 0,
                "prompt_tokens": num("prompt_tokens"),
                "completion_tokens": num("completion_tokens"),
                "total_tokens": num("total_tokens"),
            })
    return rows


def summarize(rows: list[dict], baseline_tokens: int | None = None) -> dict:
    n = len(rows)
    syn = sum(1 for r in rows if r["syntax_success"] == 1)
    func = sum(1 for r in rows if r["func_success"] == 1)
    status_s = func
    status_f = sum(1 for r in rows if r["syntax_success"] == 1 and r["func_success"] == 0)
    status_synf = sum(1 for r in rows if r["syntax_success"] == 0)
    status_mi = 0
    status_to = 0

    triggered = [r for r in rows if (r["wave_debug_iter"] or 0) > 0]
    recovered = [r for r in triggered if r["func_success"] == 1]
    total_iter = sum(r["wave_debug_iter"] or 0 for r in rows)

    pt = sum(r["prompt_tokens"] or 0 for r in rows)
    ct = sum(r["completion_tokens"] or 0 for r in rows)
    tt = sum(r["total_tokens"] or 0 for r in rows)
    if baseline_tokens is not None:
        tt = baseline_tokens
        # baseline file has no per-design tokens; keep prompt/completion empty ratio unknown
        pt = int(tt * 0.62)  # approximate split from analysis_tables ~2.1M/1.3M
        ct = tt - pt

    avg_iter = round(total_iter / n, 2) if n else 0
    tpt = round(tt / n) if n and tt else ""
    tps = round(tt / func) if func and tt else ""

    return {
        "tasks": n,
        "syntax_pass": syn,
        "functional_pass": func,
        "syntax_pass_rate": round(syn / n, 3) if n else 0,
        "functional_pass_rate": round(func / n, 3) if n else 0,
        "status_S": status_s,
        "status_F": status_f,
        "status_SynF": status_synf,
        "status_MI": status_mi,
        "status_TO": status_to,
        "debug_triggered_tasks": len(triggered),
        "debug_recovered_tasks": len(recovered),
        "avg_wave_debug_iter": avg_iter,
        "total_wave_debug_iter": total_iter,
        "prompt_tokens": pt if tt else "",
        "completion_tokens": ct if tt else "",
        "total_tokens": tt,
        "token_per_task": tpt,
        "token_per_solved_task": tps,
        "token_granularity": "aggregate_only" if baseline_tokens else "per_design",
    }


def main() -> None:
    fieldnames = [
        "setting", "setting_id", "module_removed", "tasks",
        "syntax_pass", "functional_pass", "syntax_pass_rate", "functional_pass_rate",
        "status_S", "status_F", "status_SynF", "status_MI", "status_TO",
        "debug_triggered_tasks", "debug_recovered_tasks",
        "avg_wave_debug_iter", "total_wave_debug_iter",
        "prompt_tokens", "completion_tokens", "total_tokens",
        "token_per_task", "token_per_solved_task", "token_granularity",
    ]

    out_rows = []
    for exp in EXPERIMENTS:
        if exp.get("use_baseline_file"):
            rows = load_rows(BASELINE_CSV)
            stats = summarize(rows, baseline_tokens=BASELINE_TOKENS)
            stats["prompt_tokens"] = 2_100_000
            stats["completion_tokens"] = 1_300_000
            stats["token_per_task"] = round(BASELINE_TOKENS / 50)
            stats["token_per_solved_task"] = round(BASELINE_TOKENS / stats["functional_pass"])
        else:
            rows = load_rows(exp["csv"])
            stats = summarize(rows)

        out_rows.append({
            "setting": exp["setting"],
            "setting_id": exp["setting_id"],
            "module_removed": exp["module_removed"],
            **stats,
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(out_rows)

    print(f"Wrote {OUT}\n")
    for r in out_rows:
        print(
            f"{r['setting_id']:20} func {r['functional_pass']}/{r['tasks']} "
            f"({r['functional_pass_rate']:.1%}) | debug {r['debug_triggered_tasks']} "
            f"rec {r['debug_recovered_tasks']} | tokens {r['total_tokens']:,}"
        )


if __name__ == "__main__":
    main()
