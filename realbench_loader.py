from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

from eval_RealBench import _load_benchmark_info, _realbench_root
from rtl_harness.multimodal.realbench_images import resolve_realbench_images
from rtl_harness.multimodal.schema import ImageAttachment

IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")


@dataclass(frozen=True)
class RealBenchProblem:
    task: str
    problem: str
    task_level: str
    system: str
    spec_source: str
    source_path: Path
    attachments: tuple[ImageAttachment, ...] = ()
    unresolved_images: tuple[str, ...] = ()


def _spec_dir_name(spec_source: str) -> str:
    if spec_source == "original":
        return "problems"
    if spec_source == "text":
        return "problems_text"
    if spec_source == "multimodal":
        return "problems"
    raise ValueError("spec_source must be 'original', 'text', or 'multimodal'")


def _problem_file(
    root: Path,
    task_level: str,
    system: Optional[str],
    spec_source: str,
) -> Path:
    spec_dir = _spec_dir_name(spec_source)
    if task_level == "system":
        return root / spec_dir / "system" / "problems.jsonl"
    if task_level != "module":
        raise ValueError("task_level must be 'module' or 'system'")
    if not system:
        raise ValueError("system is required for module-level RealBench problems")
    return root / spec_dir / system / "problems.jsonl"


def _iter_jsonl(path: Path) -> Iterable[dict]:
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON in {path}:{line_no}: {exc}") from exc


def clean_realbench_prompt(text: str) -> str:
    return IMAGE_RE.sub("", text)


def load_realbench_problems(
    *,
    task_level: str = "module",
    system: Optional[str] = None,
    root: Optional[Path] = None,
    spec_source: str = "original",
    task_filter: Optional[str] = None,
    resolve_images: bool = True,
) -> List[RealBenchProblem]:
    """Load RealBench prompt records from problems or problems_text."""

    root = root or _realbench_root()
    _spec_dir_name(spec_source)
    benchmark_info, system_info = _load_benchmark_info()

    if task_level == "module":
        systems = [system] if system else list(benchmark_info.keys())
        problems: List[RealBenchProblem] = []
        for system_name in systems:
            if system_name not in benchmark_info:
                raise KeyError(f"Unknown RealBench module system: {system_name}")
            path = _problem_file(root, task_level, system_name, spec_source)
            for record in _iter_jsonl(path):
                task = record.get("task")
                problem = record.get("problem")
                if not task or problem is None:
                    raise ValueError(f"Missing task/problem field in {path}")
                if task_filter and task != task_filter:
                    continue
                attachments: list[ImageAttachment] = []
                unresolved_images: list[str] = []
                if spec_source == "multimodal" and resolve_images:
                    attachments, unresolved_images = resolve_realbench_images(
                        problem,
                        root=root,
                        task=task,
                        task_level="module",
                        system=system_name,
                    )
                problems.append(
                    RealBenchProblem(
                        task=task,
                        problem=(
                            problem
                            if spec_source == "multimodal"
                            else clean_realbench_prompt(problem)
                        ),
                        task_level="module",
                        system=system_name,
                        spec_source=spec_source,
                        source_path=path,
                        attachments=tuple(attachments),
                        unresolved_images=tuple(unresolved_images),
                    )
                )
        return problems

    if task_level == "system":
        path = _problem_file(root, task_level, None, spec_source)
        problems = []
        known_system_tasks = set(system_info.keys())
        for record in _iter_jsonl(path):
            task = record.get("task")
            problem = record.get("problem")
            if not task or problem is None:
                raise ValueError(f"Missing task/problem field in {path}")
            if task not in known_system_tasks:
                raise KeyError(f"Unknown RealBench system task in {path}: {task}")
            if task_filter and task != task_filter:
                continue
            attachments = []
            unresolved_images = []
            if spec_source == "multimodal" and resolve_images:
                attachments, unresolved_images = resolve_realbench_images(
                    problem,
                    root=root,
                    task=task,
                    task_level="system",
                    system="system",
                    system_members=system_info[task],
                )
            problems.append(
                RealBenchProblem(
                    task=task,
                    problem=(
                        problem
                        if spec_source == "multimodal"
                        else clean_realbench_prompt(problem)
                    ),
                    task_level="system",
                    system="system",
                    spec_source=spec_source,
                    source_path=path,
                    attachments=tuple(attachments),
                    unresolved_images=tuple(unresolved_images),
                )
            )
        return problems

    raise ValueError("task_level must be 'module' or 'system'")


def get_realbench_problem(
    task: str,
    *,
    task_level: str = "module",
    system: Optional[str] = None,
    root: Optional[Path] = None,
    spec_source: str = "original",
) -> RealBenchProblem:
    matches = [
        problem
        for problem in load_realbench_problems(
            task_level=task_level,
            system=system,
            root=root,
            spec_source=spec_source,
            task_filter=task,
        )
        if problem.task == task
    ]
    if not matches:
        raise KeyError(f"RealBench problem not found: task={task}, task_level={task_level}")
    if len(matches) > 1:
        systems = ", ".join(problem.system for problem in matches)
        raise RuntimeError(f"Multiple RealBench problems named {task}: {systems}")
    return matches[0]


def list_realbench_tasks(
    *,
    task_level: str = "module",
    system: Optional[str] = None,
    spec_source: str = "original",
) -> List[str]:
    return [
        problem.task
        for problem in load_realbench_problems(
            task_level=task_level,
            system=system,
            spec_source=spec_source,
            resolve_images=False,
        )
    ]


def export_realbench_problem_index(
    output_path: Path,
    *,
    task_level: str = "module",
    system: Optional[str] = None,
    spec_source: str = "original",
) -> Path:
    problems = load_realbench_problems(
        task_level=task_level,
        system=system,
        spec_source=spec_source,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["task", "task_level", "system", "prompt_chars"],
        )
        writer.writeheader()
        for problem in problems:
            writer.writerow(
                {
                    "task": problem.task,
                    "task_level": problem.task_level,
                    "system": problem.system,
                    "prompt_chars": len(problem.problem),
                }
            )
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect RealBench prompt records")
    parser.add_argument("--task_level", choices=["module", "system"], default="module")
    parser.add_argument("--system", choices=["aes", "sdc", "e203_hbirdv2"], default=None)
    parser.add_argument(
        "--spec_source",
        choices=["original", "text", "multimodal"],
        default="original",
    )
    parser.add_argument("--task", default=None)
    parser.add_argument("--export", default=None)
    parser.add_argument("--show_prompt", action="store_true")
    args = parser.parse_args()

    if args.task:
        problem = get_realbench_problem(
            args.task,
            task_level=args.task_level,
            system=args.system,
            spec_source=args.spec_source,
        )
        print(
            f"{problem.task}\t{problem.task_level}\t{problem.system}\t"
            f"{len(problem.problem)} chars"
        )
        if args.show_prompt:
            print(problem.problem)
        return

    problems = load_realbench_problems(
        task_level=args.task_level,
        system=args.system,
        spec_source=args.spec_source,
    )
    for problem in problems:
        print(
            f"{problem.task}\t{problem.task_level}\t{problem.system}\t"
            f"{len(problem.problem)} chars"
        )

    if args.export:
        path = export_realbench_problem_index(
            Path(args.export),
            task_level=args.task_level,
            system=args.system,
            spec_source=args.spec_source,
        )
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
