from __future__ import annotations

import argparse
from pathlib import Path

from rtl_harness.controllers.main_loop import HarnessConfig, HarnessController


DEFAULT_DESIGN_ARG = "'kmap1','zero'"


def parse_design_names(raw_text: str) -> list[str]:
    return [
        item.strip().strip("'").strip('"')
        for item in raw_text.split(",")
        if item.strip()
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Componentized RTL agent harness",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--model", default="deepseek-v4-flash")
    parser.add_argument("--sampling-seed", type=int, default=1)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--top-p", type=float, default=1.0)
    parser.add_argument("--max-tokens", type=int, default=32768)
    parser.add_argument(
        "--benchmark",
        default="RTLLM2",
        choices=["RTLLM2", "verilogEval", "realbench_module"],
    )
    parser.add_argument("--data_dir", default=r"data/verilog_Eval_v2/dataset_dumpall")
    parser.add_argument("--design_name", default=DEFAULT_DESIGN_ARG)
    parser.add_argument(
        "--realbench_group",
        dest="realbench_system",
        default="aes",
        choices=["all", "aes", "sdc", "e203_hbirdv2"],
        help="RealBench module task group",
    )
    parser.add_argument("--max_tasks", type=int, default=None)
    parser.add_argument("--start_task", default=None)
    parser.add_argument(
        "--task_order",
        default="original",
        choices=["original", "reverse", "random"],
        help="task traversal order for order-sensitivity experiments",
    )
    parser.add_argument(
        "--task_seed",
        type=int,
        default=0,
        help="random seed used when --task_order random",
    )
    parser.add_argument("--max_outer_iterations", type=int, default=3)
    parser.add_argument("--max_wave_iterations", type=int, default=3)
    parser.add_argument(
        "--max-wave-calls-per-signature",
        type=int,
        default=2,
        help="maximum outer wave-debug calls for unchanged RTL and failure signature",
    )
    parser.add_argument(
        "--wave-debug-mode",
        default="pair",
        choices=["pair", "single"],
        help="wave-debug ablation mode: two-agent diagnosis/repair pair or single diagnosis+repair agent",
    )
    parser.add_argument("--no_knowledge", action="store_true")
    parser.add_argument("--no_candidate_select", action="store_true")
    parser.add_argument("--no_refine", action="store_true")
    parser.add_argument("--no_wave_debug", action="store_true")
    parser.add_argument("--no_reflection", action="store_true")
    parser.add_argument("--no_insight", action="store_true")
    parser.add_argument(
        "--no-semantic-evidence",
        action="store_true",
        help="keep the two wave agents but withhold structured diagnosis evidence from the repair agent",
    )
    parser.add_argument(
        "--no-wave-memory",
        action="store_true",
        help="disable cross-iteration and cross-call wave-debug history",
    )
    parser.add_argument(
        "--no-all-memory",
        action="store_true",
        help="disable insight, reflection, and loop-local wave memory together",
    )
    parser.add_argument(
        "--no-all-knowledge",
        action="store_true",
        help="disable retrieval, candidate selection, and waveform online research together",
    )
    parser.add_argument(
        "--no-online-research",
        action="store_true",
        help="disable online research inside waveform root-cause analysis",
    )
    parser.add_argument(
        "--accept-policy",
        default="best",
        choices=["best", "last"],
        help="retain the best evaluated RTL or preserve legacy last-attempt behavior",
    )
    parser.add_argument(
        "--candidate-compatibility",
        default="strict",
        choices=["strict", "off"],
        help="validate retrieved candidate compatibility before it replaces generated RTL",
    )
    parser.add_argument(
        "--realbench-contract",
        default="strict",
        choices=["strict", "off"],
        help=(
            "control task-local verification context: strict (default) injects "
            "include, macro, parameter, and module-interface contracts derived "
            "from reference assets; off supplies only the textual specification"
        ),
    )
    parser.add_argument(
        "--repair-base-policy",
        default="best_syntax",
        choices=["best_syntax", "off"],
        help="after syntax pass, repair only from the best syntax-passing RTL",
    )
    parser.add_argument("--max-local-patch-lines", type=int, default=80)
    parser.add_argument("--max-local-patch-ratio", type=float, default=0.25)
    parser.add_argument("--run_id", default=None)
    args = parser.parse_args()

    design_names = None
    if args.design_name != DEFAULT_DESIGN_ARG:
        design_names = parse_design_names(args.design_name)

    controller = HarnessController(
        HarnessConfig(
            model=args.model,
            sampling_seed=args.sampling_seed,
            temperature=args.temperature,
            top_p=args.top_p,
            max_tokens=args.max_tokens,
            benchmark=args.benchmark,
            design_names=design_names,
            data_dir=Path(args.data_dir),
            realbench_system=args.realbench_system,
            realbench_spec_source="original",
            max_tasks=args.max_tasks,
            start_task=args.start_task,
            task_order=args.task_order,
            task_seed=args.task_seed,
            max_outer_iterations=args.max_outer_iterations,
            max_wave_iterations=args.max_wave_iterations,
            max_wave_calls_per_signature=args.max_wave_calls_per_signature,
            wave_debug_mode=args.wave_debug_mode,
            enable_knowledge=not (args.no_knowledge or args.no_all_knowledge),
            enable_candidate_select=not (
                args.no_candidate_select or args.no_all_knowledge
            ),
            enable_refine=not args.no_refine,
            enable_wave_debug=not args.no_wave_debug,
            enable_reflection=not (args.no_reflection or args.no_all_memory),
            enable_insight=not (args.no_insight or args.no_all_memory),
            enable_semantic_evidence=not args.no_semantic_evidence,
            enable_wave_memory=not (
                args.no_wave_memory or args.no_all_memory
            ),
            enable_wave_research=not (
                args.no_online_research or args.no_all_knowledge
            ),
            accept_policy=args.accept_policy,
            candidate_compatibility=args.candidate_compatibility,
            realbench_contract=args.realbench_contract,
            repair_base_policy=args.repair_base_policy,
            max_local_patch_lines=args.max_local_patch_lines,
            max_local_patch_ratio=args.max_local_patch_ratio,
            run_id=args.run_id,
        )
    )
    results = controller.run()
    print(results)


if __name__ == "__main__":
    main()

