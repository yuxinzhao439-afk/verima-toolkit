from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple


REPO_ROOT = Path(__file__).resolve().parent


def _realbench_root() -> Path:
    root = os.environ.get("REALBENCH_ROOT")
    if root:
        return Path(root)
    bundled_root = REPO_ROOT / "data" / "RealBench"
    if bundled_root.exists():
        return bundled_root
    raise RuntimeError(
        "RealBench root is not configured. Set REALBENCH_ROOT or place the "
        "RealBench checkout under data/RealBench."
    )


def _cygwin_bash() -> Path:
    return Path(os.environ.get("CYGWIN_BASH", "bash"))


def _load_benchmark_info() -> Tuple[Dict[str, Dict[str, list]], Dict[str, list]]:
    info_path = _realbench_root() / "benchmark_info.py"
    spec = importlib.util.spec_from_file_location("realbench_benchmark_info", info_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load RealBench benchmark info from {info_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.benchmark_info, module.system_info


def _find_module_system(task_id: str) -> str:
    benchmark_info, _ = _load_benchmark_info()
    for system_name, modules in benchmark_info.items():
        if task_id in modules:
            return system_name
    raise KeyError(f"RealBench module task not found: {task_id}")


def _windows_to_cygwin_path(path: Path) -> str:
    resolved = path.resolve()
    drive = resolved.drive.rstrip(":").lower()
    rest = resolved.as_posix()
    if drive:
        rest = rest.split(":", 1)[1]
        return f"/cygdrive/{drive}{rest}"
    return rest


def _bash_single_quote(text: str) -> str:
    return "'" + text.replace("'", "'\"'\"'") + "'"


def _run_cygwin_bash(command: str, timeout: int) -> subprocess.CompletedProcess[str]:
    bash = _cygwin_bash()
    if str(bash) != "bash" and not bash.exists():
        raise FileNotFoundError(f"Cygwin bash not found: {bash}")

    env = os.environ.copy()
    env.setdefault("CYGWIN", "nodosfilewarning")
    if "REALBENCH_VERILATOR_ROOT" in os.environ:
        env["VERILATOR_ROOT"] = os.environ["REALBENCH_VERILATOR_ROOT"]
    else:
        env.pop("VERILATOR_ROOT", None)
    return subprocess.run(
        [str(bash), "-lc", command],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def _merge_output(proc: subprocess.CompletedProcess[str]) -> str:
    parts = []
    if proc.stdout:
        parts.append(proc.stdout)
    if proc.stderr:
        parts.append(proc.stderr)
    text = "\n".join(parts).strip()
    return text or f"(exit code {proc.returncode}; no output)"


def _realbench_work_dir(task_id: str, task_level: str) -> Path:
    root = Path(
        os.environ.get("REALBENCH_WORK_ROOT", str(REPO_ROOT / "temp" / "realbench_eval"))
    )
    root.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=f"{task_level}_{task_id}_", dir=root))


def _realbench_wave_path(task_id: str, task_level: str) -> Path:
    return REPO_ROOT / "temp" / "realbench_wave" / task_level / task_id / "wave.vcd"


def _prepare_work_dir(template_dir: Path, work_dir: Path, top_filename: str, code: str) -> None:
    shutil.copytree(template_dir, work_dir, dirs_exist_ok=True)
    makefile = work_dir / "Makefile"
    if makefile.exists():
        text = makefile.read_text(encoding="utf-8", errors="replace")
        text = text.replace(
            "VERILATOR = verilator",
            "VERILATOR = VERILATOR_ROOT=/usr/local/share/verilator /usr/local/bin/verilator_bin.exe",
        )
        text = text.replace(
            "VERILATOR_COVERAGE = verilator_coverage",
            "VERILATOR_COVERAGE = VERILATOR_ROOT=/usr/local/share/verilator /usr/local/bin/verilator_coverage_bin_dbg.exe",
        )
        makefile.write_text(text, encoding="utf-8", errors="replace")
    top_path = work_dir / top_filename
    if top_path.exists():
        top_path.unlink()
    top_path.write_text(code, encoding="utf-8", errors="replace")


def _parse_verilator_result(proc: subprocess.CompletedProcess[str]) -> Dict[str, Any]:
    combined = _merge_output(proc)
    syntax_error_lines = []
    for line in combined.splitlines():
        if line.startswith("%Error") or line.startswith("%Warning"):
            syntax_error_lines.append(line)

    syntax_pass = proc.returncode == 0 and not syntax_error_lines
    mismatch_count = None
    function_pass = False

    if syntax_pass:
        mismatch = re.search(r"Mismatches:\s+(\d+)\s+in\s+\d+\s+samples", combined)
        if not mismatch:
            mismatch = re.search(
                r"Total mismatched samples is\s+(\d+)\s+out of",
                combined,
            )
        if mismatch:
            mismatch_count = int(mismatch.group(1))
            function_pass = mismatch_count == 0
        elif "no mismatches" in combined and "mismatches" not in combined.replace("no mismatches", ""):
            function_pass = True
        else:
            function_pass = "mismatches" not in combined.lower()

    return {
        "syntax_pass": syntax_pass,
        "function_pass": function_pass,
        "mismatches": mismatch_count,
        "returncode": proc.returncode,
        "log": combined,
        "syntax_log": _summarize_realbench_log(
            combined,
            syntax_pass=syntax_pass,
            function_pass=function_pass,
            mismatch_count=mismatch_count,
            syntax_error_lines=syntax_error_lines,
        ),
        "function_log": _summarize_realbench_log(
            combined,
            syntax_pass=syntax_pass,
            function_pass=function_pass,
            mismatch_count=mismatch_count,
            syntax_error_lines=syntax_error_lines,
        ),
    }


def _stage_waveform(work_dir: Path, task_id: str, task_level: str) -> str:
    source = work_dir / "logs" / "wave.vcd"
    target = _realbench_wave_path(task_id, task_level)
    if source.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        return str(target)
    return ""


def _summarize_realbench_log(
    log: str,
    *,
    syntax_pass: bool,
    function_pass: bool,
    mismatch_count: int | None,
    syntax_error_lines: list[str],
) -> str:
    lines: list[str] = [
        f"syntax_pass={int(syntax_pass)} function_pass={int(function_pass)}"
    ]
    if mismatch_count is not None:
        lines.append(f"mismatches={mismatch_count}")

    interesting_prefixes = (
        "%Error",
        "%Warning",
        "Hint:",
        "Mismatches:",
        "Simulation finished",
        "- Verilator: $finish",
    )
    for line in log.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(interesting_prefixes):
            lines.append(stripped)

    if syntax_error_lines:
        for line in syntax_error_lines:
            if line not in lines:
                lines.append(line)

    if len(lines) == 1:
        lines.append("(no RealBench diagnostics)")
    return "\n".join(lines)


def verify_realbench(
    task_id: str,
    code: str,
    *,
    task_level: str = "module",
    timeout: int = 300,
    keep_workdir: bool = False,
) -> Dict[str, Any]:
    """Run RealBench Verilator testbench for one generated RTL solution."""

    root = _realbench_root()
    if task_level == "module":
        system_name = _find_module_system(task_id)
        template_dir = root / system_name / task_id / "verification"
        top_filename = f"{task_id}_top.sv"
    elif task_level == "system":
        system_name = task_id
        template_dir = root / "system" / task_id
        top_filename = f"{task_id}_top.sv"
    else:
        raise ValueError("task_level must be 'module' or 'system'")

    if not template_dir.exists():
        raise FileNotFoundError(f"RealBench verification directory not found: {template_dir}")

    work_dir = _realbench_work_dir(task_id, task_level)
    try:
        _prepare_work_dir(template_dir, work_dir, top_filename, code)
        cygwin_work_dir = _windows_to_cygwin_path(work_dir)
        command = f"cd {_bash_single_quote(cygwin_work_dir)} && make all"
        proc = _run_cygwin_bash(command, timeout=timeout)
        result = _parse_verilator_result(proc)
        wave_path = _stage_waveform(work_dir, task_id, task_level)
        result.update(
            {
                "task_id": task_id,
                "task_level": task_level,
                "system": system_name,
                "work_dir": str(work_dir),
                "wave_path": wave_path,
            }
        )
        return result
    finally:
        if not keep_workdir:
            resolved_root = (REPO_ROOT / "temp" / "realbench_eval").resolve()
            resolved_work = work_dir.resolve()
            if resolved_root in resolved_work.parents:
                shutil.rmtree(work_dir, ignore_errors=True)


def evalTaskRealbench(design, result_code_path, code, task_level="module"):
    print("start RealBench simulation")
    try:
        res = verify_realbench(design, code, task_level=task_level)
    except Exception as exc:
        msg = f"RealBench evaluation error: {exc}"
        print(msg)
        return 0, 0, msg, msg

    syn_success = int(res["syntax_pass"])
    func_success = int(res["function_pass"])
    syn_log = res["syntax_log"]
    func_log = res["function_log"]
    print(f"Syn_success: {syn_success}, Func_success: {func_success}")
    return syn_success, func_success, syn_log, func_log


if __name__ == "__main__":
    task = "aes_sbox"
    system = _find_module_system(task)
    reference = _realbench_root() / system / task / "verification" / f"{task}_top.sv"
    result = verify_realbench(task, reference.read_text(encoding="utf-8", errors="replace"))
    print(result["syntax_pass"], result["function_pass"], result["mismatches"])
