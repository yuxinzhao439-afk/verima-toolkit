#!/usr/bin/env python3
"""Compare wave-debug iteration metrics: baseline vs w/o memory."""

import csv
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BASE = REPO / "0518-deepseek-v4-flash.csv"
MEM = REPO / "result/ablation/RTLLM2/deepseek-v4-flash/wo_memory_all/wo_memory_all.csv"


def load(path: Path) -> dict[str, dict]:
    out = {}
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            name = (r.get("design_name") or "").strip()
            if not name:
                continue

            def num(k: str, alt: str | None = None) -> int:
                for key in [k] + ([alt] if alt else []):
                    v = r.get(key)
                    if v not in (None, ""):
                        return int(float(v))
                return 0

            out[name] = {
                "syn": num("syntax_success", "syn_success"),
                "func": num("func_success"),
                "wit": num("wave_debug_iter", "wave_iter"),
            }
    return out


def triggered(d: dict) -> bool:
    return d["wit"] > 0


def block_stats(label: str, items: list[tuple[str, dict, dict]]) -> None:
    """items: (design, base, mem)"""
    if not items:
        print(f"\n{label}: (empty)")
        return
    n = len(items)
    b_iters = [b["wit"] for _, b, _ in items]
    m_iters = [m["wit"] for _, _, m in items]
    b_rec = sum(1 for _, b, _ in items if b["func"] == 1)
    m_rec = sum(1 for _, _, m in items if m["func"] == 1)
    # effectiveness: recovered / sum(iter)  (func passes per iteration spent)
    b_eff = b_rec / sum(b_iters) if sum(b_iters) else 0
    m_eff = m_rec / sum(m_iters) if sum(m_iters) else 0
    # per-task success rate among triggered
    print(f"\n=== {label} (n={n}) ===")
    print(f"  Baseline: triggered recovery {b_rec}/{n}={b_rec/n:.1%}, sum_iter={sum(b_iters)}, mean_iter={sum(b_iters)/n:.2f}")
    print(f"  w/o Mem:  triggered recovery {m_rec}/{n}={m_rec/n:.1%}, sum_iter={sum(m_iters)}, mean_iter={sum(m_iters)/n:.2f}")
    print(f"  Delta mean_iter (mem - base): {sum(m_iters)/n - sum(b_iters)/n:+.2f}")
    print(f"  Recovery per iteration (recovered/sum_iter): base={b_eff:.3f} mem={m_eff:.3f}")
    reduced = sum(1 for (_, b, m) in items if m["wit"] < b["wit"])
    increased = sum(1 for (_, b, m) in items if m["wit"] > b["wit"])
    same = n - reduced - increased
    print(f"  Per-task iter: reduced {reduced}, same {same}, increased {increased}")


def main() -> None:
    base = load(BASE)
    mem = load(MEM)
    designs = sorted(base.keys())

    print("DEFINITION")
    print("  debug triggered = wave_debug_iter > 0")
    print("  wave_debug_iter = iterations executed inside wave_debugging() (max 3)")
    print("  entry condition: syntax_success=1 and func_success=0 after generation loop")

    b_trig = [d for d in designs if triggered(base[d])]
    m_trig = [d for d in designs if triggered(mem[d])]
    print(f"\nGLOBAL: baseline triggered {len(b_trig)}, w/o memory {len(m_trig)}")
    print(f"  sum_iter: baseline {sum(base[d]['wit'] for d in designs)}, w/o mem {sum(mem[d]['wit'] for d in designs)}")

    both = [(d, base[d], mem[d]) for d in designs if triggered(base[d]) and triggered(mem[d])]
    base_only = [(d, base[d], mem[d]) for d in designs if triggered(base[d]) and not triggered(mem[d])]
    mem_only = [(d, base[d], mem[d]) for d in designs if not triggered(base[d]) and triggered(mem[d])]

    block_stats("Both triggered (paired)", both)
    block_stats("Baseline triggered only", base_only)
    block_stats("w/o memory triggered only", mem_only)

    # Among all designs that entered wave debug in EITHER setting
    either = [(d, base[d], mem[d]) for d in designs if triggered(base[d]) or triggered(mem[d])]
    print(f"\n=== Union: triggered in at least one (n={len(either)}) ===")
    print(f"  baseline func pass: {sum(1 for _,b,_ in either if b['func']==1)}/{len(either)}")
    print(f"  w/o mem func pass:  {sum(1 for _,_,m in either if m['func']==1)}/{len(either)}")

    print("\nPer-design (both triggered):")
    print(f"{'design':<22} {'b_iter':>6} {'m_iter':>6} {'b_func':>6} {'m_func':>6}")
    for d, b, m in sorted(both, key=lambda x: x[0]):
        print(f"{d:<22} {b['wit']:>6} {m['wit']:>6} {b['func']:>6} {m['func']:>6}")


if __name__ == "__main__":
    main()
