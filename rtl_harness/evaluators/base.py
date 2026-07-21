from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from rtl_harness.core.task import EvaluationResult, HarnessTask


class Evaluator(ABC):
    backend: str

    @abstractmethod
    def evaluate(self, task: HarnessTask, code_path: Path, code: str) -> EvaluationResult:
        raise NotImplementedError

