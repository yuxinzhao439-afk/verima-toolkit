from __future__ import annotations

from pathlib import Path

from rtl_harness.benchmarks.base import BenchmarkLoader
from rtl_harness.core.task import HarnessTask


class VerilogEvalLoader(BenchmarkLoader):
    benchmark = "verilogEval"

    def __init__(self, root: Path = Path("data") / "verilog_Eval_v2" / "dataset_dumpall"):
        self.root = Path(root)

    def list_tasks(self) -> list[str]:
        tasks: list[str] = []
        for path in self.root.glob("Prob*_prompt.txt"):
            name = path.name
            task = name.split("_", 1)[1].rsplit("_prompt.txt", 1)[0]
            tasks.append(task)
        return sorted(set(tasks))

    def load_task(self, task_id: str) -> HarnessTask:
        matches = list(self.root.glob(f"Prob*_{task_id}_prompt.txt"))
        if not matches:
            raise FileNotFoundError(f"No verilogEval prompt file found for task: {task_id}")
        if len(matches) > 1:
            raise RuntimeError(f"Multiple verilogEval prompt files found for {task_id}: {matches}")
        prompt_path = matches[0]
        spec = prompt_path.read_text(encoding="utf-8", errors="replace")
        return HarnessTask(
            task_id=task_id,
            benchmark=self.benchmark,
            spec=spec,
            prompt_path=prompt_path,
            design_dir=self.root,
        )

