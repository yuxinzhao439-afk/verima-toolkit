from __future__ import annotations

from typing import Optional

from eval_RealBench import _realbench_root
from realbench_loader import get_realbench_problem, list_realbench_tasks

from rtl_harness.benchmarks.base import BenchmarkLoader
from rtl_harness.core.task import HarnessTask


class RealBenchLoader(BenchmarkLoader):
    def __init__(
        self,
        task_level: str,
        system: Optional[str] = None,
        spec_source: str = "original",
    ):
        if task_level not in {"module", "system"}:
            raise ValueError("task_level must be 'module' or 'system'")
        if spec_source not in {"original", "text", "multimodal"}:
            raise ValueError(
                "spec_source must be 'original', 'text', or 'multimodal'"
            )
        self.task_level = task_level
        self.system = system
        self.spec_source = spec_source
        self.benchmark = f"realbench_{task_level}"

    def list_tasks(self) -> list[str]:
        return list_realbench_tasks(
            task_level=self.task_level,
            system=self.system,
            spec_source=self.spec_source,
        )

    def load_task(self, task_id: str) -> HarnessTask:
        problem = get_realbench_problem(
            task_id,
            task_level=self.task_level,
            system=self.system,
            spec_source=self.spec_source,
        )
        benchmark_root = _realbench_root()
        design_dir = (
            benchmark_root / problem.system / problem.task
            if self.task_level == "module"
            else None
        )
        verification_dir = (
            design_dir / "verification" if design_dir is not None else None
        )
        reference_source = (
            design_dir / f"{problem.task}.v" if design_dir is not None else None
        )
        return HarnessTask(
            task_id=problem.task,
            benchmark=self.benchmark,
            spec=problem.problem,
            task_level=self.task_level,
            system=problem.system,
            prompt_path=problem.source_path,
            design_dir=design_dir,
            attachments=problem.attachments,
            metadata={
                "realbench_system": problem.system,
                "realbench_spec_source": problem.spec_source,
                "realbench_spec_file": str(problem.source_path),
                "image_count": len(problem.attachments),
                "image_files": [
                    str(attachment.path) for attachment in problem.attachments
                ],
                "image_hashes": [
                    attachment.sha256 for attachment in problem.attachments
                ],
                "unresolved_images": list(problem.unresolved_images),
                "realbench_verification_dir": (
                    str(verification_dir) if verification_dir is not None else ""
                ),
                "realbench_reference_source": (
                    str(reference_source) if reference_source is not None else ""
                ),
            },
        )

