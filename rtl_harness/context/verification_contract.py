from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from rtl_harness.core.task import HarnessTask


INCLUDE_RE = re.compile(r'`include\s+"([^"]+)"')
DEFINE_RE = re.compile(r"(?m)^\s*`define\s+([A-Za-z_][A-Za-z0-9_]*)")
MACRO_USE_RE = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)")
CONDITIONAL_MACRO_RE = re.compile(
    r"`(?:ifdef|ifndef|elsif)\s+([A-Za-z_][A-Za-z0-9_]*)"
)
MODULE_RE = re.compile(
    r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)"
    r"\s*(?:#\s*\((.*?)\))?\s*\((.*?)\)\s*;",
    re.DOTALL,
)
PARAMETER_RE = re.compile(
    r"\bparameter(?:\s+(?:integer|real|time))?\s+"
    r"(?:\[[^\]]+\]\s*)?([A-Za-z_][A-Za-z0-9_]*)"
)
PORT_RE = re.compile(
    r"\b(?:input|output|inout)\b"
    r"(?:\s+(?:wire|reg|signed|unsigned))*"
    r"(?:\s*\[[^\]]+\])?\s+"
    r"([A-Za-z_][A-Za-z0-9_]*)"
)
BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
LINE_COMMENT_RE = re.compile(r"//.*?$", re.MULTILINE)


@dataclass(frozen=True)
class ModuleContract:
    name: str
    parameters: tuple[str, ...]
    ports: tuple[str, ...]


@dataclass(frozen=True)
class VerificationContract:
    text: str = ""
    verification_dir: Path | None = None
    include_files: tuple[str, ...] = ()
    required_includes: tuple[str, ...] = ()
    macros: tuple[str, ...] = ()
    modules: tuple[ModuleContract, ...] = ()

    @property
    def available(self) -> bool:
        return bool(self.text)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _strip_comments(text: str) -> str:
    return LINE_COMMENT_RE.sub("", BLOCK_COMMENT_RE.sub("", text))


def _module_contracts(
    paths: list[Path],
    target_module: str,
    source_text: str,
) -> tuple[ModuleContract, ...]:
    modules: dict[str, ModuleContract] = {}
    ignored_suffixes = ("_top", "_ref", "_testbench", "_stimulus_gen", "_tb")
    for path in paths:
        lowered_stem = path.stem.lower()
        if any(
            marker in lowered_stem
            for marker in ("_top", "_ref", "_testbench", "_stimulus", "_tb")
        ):
            continue
        text = _strip_comments(_read_text(path))
        for match in MODULE_RE.finditer(text):
            name, parameter_text, port_text = match.groups()
            if name == target_module or name.endswith(ignored_suffixes):
                continue
            parameters = tuple(dict.fromkeys(PARAMETER_RE.findall(parameter_text or "")))
            ports = tuple(dict.fromkeys(PORT_RE.findall(port_text or "")))
            modules[name] = ModuleContract(
                name=name,
                parameters=parameters,
                ports=ports,
            )
    if not source_text:
        return tuple(modules[name] for name in sorted(modules))

    stripped_source = _strip_comments(source_text)
    instantiated = []
    for name in sorted(modules):
        pattern = re.compile(
            rf"\b{re.escape(name)}\b"
            r"\s*(?:#\s*\(.*?\))?\s+"
            r"[A-Za-z_][A-Za-z0-9_]*\s*\(",
            re.DOTALL,
        )
        if pattern.search(stripped_source):
            instantiated.append(modules[name])
    return tuple(instantiated)


def _target_interface_macros(source_text: str, target_module: str) -> tuple[str, ...]:
    stripped = _strip_comments(source_text)
    for match in MODULE_RE.finditer(stripped):
        name, parameter_text, port_text = match.groups()
        if name == target_module:
            return tuple(
                sorted(
                    set(
                        MACRO_USE_RE.findall(
                            (parameter_text or "") + "\n" + (port_text or "")
                        )
                    )
                )
            )
    return ()


def build_verification_contract(task: HarnessTask) -> VerificationContract:
    if task.benchmark != "realbench_module":
        return VerificationContract()

    raw_dir = task.metadata.get("realbench_verification_dir")
    raw_source = task.metadata.get("realbench_reference_source")
    if not raw_dir:
        return VerificationContract()

    verification_dir = Path(raw_dir)
    if not verification_dir.is_dir():
        return VerificationContract()

    verification_files = sorted(
        path
        for path in verification_dir.iterdir()
        if path.is_file() and path.suffix.lower() in {".v", ".sv", ".vh"}
    )
    reference_source = Path(raw_source) if raw_source else None
    source_text = (
        _read_text(reference_source)
        if reference_source is not None and reference_source.is_file()
        else ""
    )

    include_files = tuple(sorted(path.name for path in verification_files))
    required_includes = tuple(dict.fromkeys(INCLUDE_RE.findall(source_text)))
    header_text = "\n".join(
        _read_text(path)
        for path in verification_files
        if path.name in required_includes or path.suffix.lower() == ".vh"
    )
    defined_macros = set(DEFINE_RE.findall(header_text))
    used_macros = set(MACRO_USE_RE.findall(source_text))
    macros = tuple(sorted(defined_macros & used_macros))
    interface_macros = tuple(
        macro
        for macro in _target_interface_macros(source_text, task.task_id)
        if macro in defined_macros
    )
    conditional_macros = tuple(
        sorted(set(CONDITIONAL_MACRO_RE.findall(source_text)) & defined_macros)
    )
    prompt_macros = tuple(dict.fromkeys(interface_macros + conditional_macros))
    modules = _module_contracts(
        verification_files,
        task.task_id,
        source_text,
    )

    lines = [
        "[Verification Contract]",
        "This context is extracted from the current task's verification assets.",
        "It describes compile-time structure only; it is not a reference implementation.",
    ]
    if include_files:
        lines.append("Available verification files: " + ", ".join(include_files))
    if required_includes:
        lines.append(
            "Headers included by the original target module: "
            + ", ".join(f'`include "{name}"' for name in required_includes)
        )
    if prompt_macros:
        lines.append(
            "Interface and conditional preprocessor macros: "
            + ", ".join(f"`{name}" for name in prompt_macros)
        )
        lines.append(
            "Use these as backtick preprocessor macros. Do not emit them as bare "
            "identifiers or invent same-named module parameters."
        )
        omitted_count = len(set(macros) - set(prompt_macros))
        if omitted_count:
            lines.append(
                f"The included header also supplies {omitted_count} implementation "
                "macros. Keep macro names from the specification as backtick macros; "
                "do not redefine or expand them into parameters."
            )
    if modules:
        lines.append("Verification-provided module interfaces:")
        for module in modules:
            parameters = ", ".join(module.parameters) or "none"
            ports = ", ".join(module.ports) or "not parsed"
            lines.append(
                f"- {module.name}: parameters=[{parameters}]; ports=[{ports}]"
            )
        lines.append(
            "Instantiate provided modules only with the listed parameters and ports. "
            "Do not inline or redefine them."
        )
    lines.append(
        "Preserve the target module name and specification ports. Do not copy "
        "testbench or reference modules into the DUT."
    )

    return VerificationContract(
        text="\n".join(lines),
        verification_dir=verification_dir,
        include_files=include_files,
        required_includes=required_includes,
        macros=macros,
        modules=modules,
    )
