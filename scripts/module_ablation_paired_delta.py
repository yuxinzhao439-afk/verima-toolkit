#!/usr/bin/env python3
"""Paired task-level delta vs baseline for module ablations."""

import csv
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ABLATION = REPO / "result" / "ablation" / "RTLLM2" / "deepseek-v4-flash"
OUT = ABLATION / "analysis_tables" / "module_ablation_paired_delta.csv"

BASELINE = REPO / "0518-deepseek-v4-flash.csv"
ABLATIONS = {
    "wo_memory_all": ABLATION / "wo_memory_all" / "wo_memory_all.csv",
    "wo_all_knowledge": ABLATION / "wo_all_knowledge" / "wo_all_knowledge.csv",
    "wave_single_agent": ABLATION / "wave_single_agent" / "wave_single_agent.csv",
}


def load(path: Path) -> dict[str, dict]:
    out = {}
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

            out[name] = {
                "syn": num("syntax_success", "syn_success"),
                "func": num("func_success"),
                "wit": num("wave_debug_iter", "wave_iter") or 0,
            }
    return out


def main() -> None:
    base = load(BASELINE)
    rows = []
    for ab_id, path in ABLATIONS.items():
        ab = load(path)
        gain, lose, same = [], [], 0
        for d, b in base.items():
            a = ab.get(d)
            if not a:
                continue
            if b["func"] == 0 and a["func"] == 1:
                gain.append(d)
            elif b["func"] == 1 and a["func"] == 0:
                lose.append(d)
            else:
                same += 1
        rows.append({
            "ablation": ab_id,
            "func_gain_vs_baseline": ";".join(gain),
            "func_loss_vs_baseline": ";".join(lose),
            "n_gain": len(gain),
            "n_loss": len(lose),
            "n_unchanged_func": same,
            "net_func_delta": len(gain) - len(lose),
        })

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {OUT}")
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
