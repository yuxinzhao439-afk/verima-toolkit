from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

from rtl_harness.multimodal.schema import ImageAttachment


@dataclass(frozen=True)
class HarnessTask:
    """Benchmark-neutral description of one RTL generation task."""

    task_id: str
    benchmark: str
    spec: str
    task_level: Optional[str] = None
    system: Optional[str] = None
    prompt_path: Optional[Path] = None
    design_dir: Optional[Path] = None
    attachments: tuple[ImageAttachment, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def wave_path(self) -> Path:
        if self.benchmark == "realbench_module":
            return Path("temp") / "realbench_wave" / "module" / self.task_id / "wave.vcd"
        if self.benchmark == "realbench_system":
            return Path("temp") / "realbench_wave" / "system" / self.task_id / "wave.vcd"
        return Path("temp") / self.task_id / "wave.vcd"


@dataclass
class EvaluationResult:
    """Uniform result returned by every evaluator/backend."""

    task_id: str
    benchmark: str
    backend: str
    status: str
    syntax_pass: bool
    function_pass: bool
    compile_log: str = ""
    sim_log: str = ""
    mismatch_count: Optional[int] = None
    wave_path: Optional[str] = None
    work_dir: Optional[str] = None
    elapsed_s: float = 0.0
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def syntax_success_int(self) -> int:
        return int(self.syntax_pass)

    @property
    def function_success_int(self) -> int:
        return int(self.function_pass)

    def legacy_tuple(self) -> tuple[int, int, str, str]:
        return (
            self.syntax_success_int,
            self.function_success_int,
            self.compile_log,
            self.sim_log,
        )


@dataclass
class AttemptRecord:
    """One generation/refinement/evaluation attempt for trace and memory."""

    task_id: str
    benchmark: str
    attempt_id: int
    phase: str
    code_path: Optional[str] = None
    code_hash: Optional[str] = None
    candidate_id: Optional[str] = None
    syntax_pass: Optional[bool] = None
    function_pass: Optional[bool] = None
    status: Optional[str] = None
    compile_log_summary: str = ""
    sim_log_summary: str = ""
    wave_path: Optional[str] = None
    reflection: Optional[str] = None
    decision: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

