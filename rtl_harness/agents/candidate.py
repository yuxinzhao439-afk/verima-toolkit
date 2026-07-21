from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field


MODULE_RE = re.compile(r"(?m)^\s*module\s+([A-Za-z_][A-Za-z0-9_$]*)\b")
ENDMODULE_RE = re.compile(r"\bendmodule\b")
PORT_DECL_RE = re.compile(
    r"(?ms)\b(?:input|output|inout)\b([^;]*);"
)
SPEC_IDENTIFIER_RE = re.compile(r"`([A-Za-z_][A-Za-z0-9_$]*)`")
IDENTIFIER_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")
CODE_BLOCK_RE = re.compile(r"```(?:\w+)?\s*([\s\S]*?)```")
VERILOG_EVAL_MODULE_RE = re.compile(
    r"\bmodule\s+named\s+`?([A-Za-z_][A-Za-z0-9_$]*)`?",
    re.IGNORECASE,
)
PORT_KEYWORDS = {
    "input",
    "output",
    "inout",
    "wire",
    "reg",
    "logic",
    "signed",
    "unsigned",
}


@dataclass(frozen=True)
class CandidateCompatibility:
    compatible: bool
    score: int
    module_names: tuple[str, ...] = ()
    port_names: tuple[str, ...] = ()
    spec_port_overlap: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class CandidateSelection:
    candidate_id: str
    rtl_code: str
    source: str
    compatibility: CandidateCompatibility
    retrieved_candidate_id: str = ""
    retrieved_compatibility: CandidateCompatibility | None = None
    generation_compatibility: CandidateCompatibility | None = None
    metadata: dict = field(default_factory=dict)


def extract_generation_code(answer: str) -> str:
    for block in reversed(CODE_BLOCK_RE.findall(answer or "")):
        if "module" in block and "endmodule" in block:
            return block.strip()
    return ""


def _target_module_names(*, task_id: str, benchmark: str, spec: str) -> tuple[str, ...]:
    if benchmark.lower() == "verilogeval":
        match = VERILOG_EVAL_MODULE_RE.search(spec or "")
        if match:
            return (match.group(1),)
        return ("TopModule",)
    return (task_id,)


class CandidateCompatibilityValidator:
    def validate(
        self,
        *,
        rtl_code: str,
        task_id: str,
        benchmark: str,
        candidate_id: str = "",
        spec: str = "",
        strict: bool = True,
    ) -> CandidateCompatibility:
        code = rtl_code or ""
        modules = tuple(MODULE_RE.findall(code))
        endmodule_count = len(ENDMODULE_RE.findall(code))
        reasons: list[str] = []
        score = 0
        first_module = code.split("endmodule", 1)[0]
        port_names: set[str] = set()
        for declaration in PORT_DECL_RE.findall(first_module):
            declaration = re.sub(r"\[[^\]]*\]", " ", declaration)
            for name in IDENTIFIER_RE.findall(declaration):
                if name not in PORT_KEYWORDS and not name.startswith("E203_"):
                    port_names.add(name)
        spec_identifiers = {
            name
            for name in SPEC_IDENTIFIER_RE.findall(spec or "")
            if not name.startswith("E203_") and name != task_id
        }
        spec_overlap = tuple(sorted(port_names & spec_identifiers))
        target_modules = _target_module_names(
            task_id=task_id,
            benchmark=benchmark,
            spec=spec,
        )
        has_target_module = any(name in modules for name in target_modules)

        if not code.strip():
            reasons.append("empty_code")
        if has_target_module:
            score += 100
        else:
            reasons.append("missing_target_module")
        if modules and len(modules) == endmodule_count:
            score += 20
        else:
            reasons.append("unbalanced_module_endmodule")
        if candidate_id == task_id or candidate_id.startswith(f"{task_id}_"):
            score += 15
        elif candidate_id and benchmark.startswith("realbench"):
            reasons.append("candidate_id_mismatch")
        if spec_overlap:
            score += min(20, len(spec_overlap))
        elif spec_identifiers and port_names:
            reasons.append("no_spec_port_overlap")

        if benchmark.startswith("realbench"):
            compatible = (
                bool(code.strip())
                and has_target_module
                and len(modules) == endmodule_count
            )
        else:
            compatible = (
                bool(code.strip())
                and bool(modules)
                and len(modules) == endmodule_count
            )
            if strict and not has_target_module:
                compatible = False

        return CandidateCompatibility(
            compatible=compatible,
            score=score,
            module_names=modules,
            port_names=tuple(sorted(port_names)),
            spec_port_overlap=spec_overlap,
            reasons=tuple(reasons),
        )


class CandidateSelectionAgent:
    def __init__(self) -> None:
        self.validator = CandidateCompatibilityValidator()

    def run(self, *, answer: str, spec: str, task_id: str, model: str) -> tuple[str, str]:
        selection = self.select(
            answer=answer,
            spec=spec,
            task_id=task_id,
            model=model,
            benchmark="",
            compatibility_mode="off",
        )
        return selection.candidate_id, selection.rtl_code

    def select(
        self,
        *,
        answer: str,
        spec: str,
        task_id: str,
        model: str,
        benchmark: str,
        compatibility_mode: str,
    ) -> CandidateSelection:
        strict = compatibility_mode == "strict"
        generation_code = extract_generation_code(answer)
        generation_check = self.validator.validate(
            rtl_code=generation_code,
            task_id=task_id,
            benchmark=benchmark,
            candidate_id="generation_code_block",
            spec=spec,
            strict=strict,
        )

        retrieved_id = ""
        retrieved_code = ""

        try:
            import candidate_select

            retrieved_id, retrieved_code = candidate_select.getCandidates(
                answer,
                spec,
                task_id,
                model,
            )
        except Exception as exc:  # noqa: BLE001 - fall back to generated code block
            print(f"[Candidate fallback] candidate selection failed: {type(exc).__name__}: {exc}")

        retrieved_check = self.validator.validate(
            rtl_code=retrieved_code,
            task_id=task_id,
            benchmark=benchmark,
            candidate_id=retrieved_id,
            spec=spec,
            strict=strict,
        )

        if compatibility_mode == "off" and retrieved_code.strip():
            return CandidateSelection(
                candidate_id=retrieved_id,
                rtl_code=retrieved_code,
                source="retrieved_candidate",
                compatibility=retrieved_check,
                retrieved_candidate_id=retrieved_id,
                retrieved_compatibility=retrieved_check,
                generation_compatibility=generation_check,
            )

        if retrieved_check.compatible:
            return CandidateSelection(
                candidate_id=retrieved_id,
                rtl_code=retrieved_code,
                source="retrieved_candidate",
                compatibility=retrieved_check,
                retrieved_candidate_id=retrieved_id,
                retrieved_compatibility=retrieved_check,
                generation_compatibility=generation_check,
            )

        if generation_check.compatible:
            return CandidateSelection(
                candidate_id="generation_code_block",
                rtl_code=generation_code,
                source="generation_fallback",
                compatibility=generation_check,
                retrieved_candidate_id=retrieved_id,
                retrieved_compatibility=retrieved_check,
                generation_compatibility=generation_check,
                metadata={"fallback_reason": list(retrieved_check.reasons)},
            )

        return CandidateSelection(
            candidate_id="none",
            rtl_code="",
            source="none",
            compatibility=generation_check,
            retrieved_candidate_id=retrieved_id,
            retrieved_compatibility=retrieved_check,
            generation_compatibility=generation_check,
            metadata={
                "retrieved_reasons": list(retrieved_check.reasons),
                "generation_reasons": list(generation_check.reasons),
            },
        )
