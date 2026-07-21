#!/usr/bin/env python3
"""Summarize metrics from exactly four experiment CSVs."""

import csv
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CSVS = {
    "baseline": REPO / "0518-deepseek-v4-flash.csv",
    "wo_memory_all": REPO / "result/ablation/RTLLM2/deepseek-v4-flash/wo_memory_all/wo_memory_all.csv",
    "wo_all_knowledge": REPO / "result/ablation/RTLLM2/deepseek-v4-flash/wo_all_knowledge/wo_all_knowledge.csv",
    "wave_single_agent": REPO / "result/ablation/RTLLM2/deepseek-v4-flash/wave_single_agent/wave_single_agent.csv",
}
BASELINE_TOTAL_TOKENS = 3_400_000  # user-provided aggregate; not in baseline CSV per design


def load(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            name = (r.get("design_name") or "").strip()
            if not name:
                continue

            def num(*keys: str) -> int | None:
                for k in keys:
                    v = r.get(k)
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


def summarize(name: str, rows: list[dict]) -> dict:
    n = len(rows)
    syn = sum(1 for r in rows if r["syntax_success"] == 1)
    func = sum(1 for r in rows if r["func_success"] == 1)
    triggered = [r for r in rows if r["wave_debug_iter"] > 0]
    recovered = [r for r in triggered if r["func_success"] == 1]
    sum_iter = sum(r["wave_debug_iter"] for r in rows)
    tt = sum(r["total_tokens"] or 0 for r in rows)
    if name == "baseline":
        tt = BASELINE_TOTAL_TOKENS
    return {
        "n": n,
        "syntax_pass": syn,
        "func_pass": func,
        "debug_triggered": len(triggered),
        "debug_recovered": len(recovered),
        "recovery_rate_if_triggered": len(recovered) / len(triggered) if triggered else None,
        "sum_wave_debug_iter": sum_iter,
        "mean_iter_all_tasks": sum_iter / n,
        "mean_iter_triggered_only": sum(r["wave_debug_iter"] for r in triggered) / len(triggered) if triggered else None,
        "recovered_per_iter_spent": len(recovered) / sum(r["wave_debug_iter"] for r in triggered) if triggered else None,
        "total_tokens": tt,
        "has_per_design_tokens": all(r["total_tokens"] is not None for r in rows) if name != "baseline" else False,
    }


def paired_memory_vs_baseline(base: list[dict], mem: list[dict]) -> None:
    b = {r["design_name"]: r for r in base}
    m = {r["design_name"]: r for r in mem}
    both = [d for d in b if b[d]["wave_debug_iter"] > 0 and m[d]["wave_debug_iter"] > 0]
    print(f"\n[Paired: baseline vs wo_memory_all, both triggered] n={len(both)}")
    for d in sorted(both):
        print(f"  {d}: iter {b[d]['wave_debug_iter']} -> {m[d]['wave_debug_iter']}, func {b[d]['func_success']} -> {m[d]['func_success']}")


def main() -> None:
    print("Data sources (only these four CSV files):\n")
    data = {}
    for name, path in CSVS.items():
        print(f"  {name}: {path}")
        data[name] = load(path)

    print("\n" + "=" * 72)
    print(f"{'setting':<20} {'syn':>6} {'func':>6} {'trig':>5} {'rec':>5} {'rec%':>6} {'sum_it':>6} {'mean_it*':>7} {'tokens':>10}")
    print("-" * 72)
    for name in ["baseline", "wo_memory_all", "wo_all_knowledge", "wave_single_agent"]:
        s = summarize(name, data[name])
        rec_pct = f"{s['recovery_rate_if_triggered']*100:.0f}%" if s["recovery_rate_if_triggered"] is not None else "n/a"
        mean_trig = f"{s['mean_iter_triggered_only']:.2f}" if s["mean_iter_triggered_only"] is not None else "n/a"
        tok = f"{s['total_tokens']:,}" if s["total_tokens"] else "n/a"
        print(
            f"{name:<20} {s['syntax_pass']:>4}/50 {s['func_pass']:>4}/50 {s['debug_triggered']:>5} {s['debug_recovered']:>5} "
            f"{rec_pct:>6} {s['sum_wave_debug_iter']:>6} {mean_trig:>7} {tok:>10}"
        )
    print("* mean_iter = average wave_debug_iter among triggered tasks only")
    print("\nNote: baseline total_tokens=3.4M is external aggregate (CSV has no per-design tokens).")

    paired_memory_vs_baseline(data["baseline"], data["wo_memory_all"])

    print("\n[Definitions from CSV columns only]")
    print("  debug_triggered = count(designs with wave_debug_iter > 0)")
    print("  debug_recovered = triggered AND func_success == 1")
    print("  wave_debug_iter column: baseline uses 'wave_iter'")


if __name__ == "__main__":
    main()
