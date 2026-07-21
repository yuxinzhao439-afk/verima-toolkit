from __future__ import annotations

from abc import ABC, abstractmethod

from rtl_harness.core.task import HarnessTask


class BenchmarkLoader(ABC):
    benchmark: str

    @abstractmethod
    def list_tasks(self) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def load_task(self, task_id: str) -> HarnessTask:
        raise NotImplementedError

