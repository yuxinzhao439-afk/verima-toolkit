import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def _merge_proc_output(proc, *, empty_message: str = "(no compiler output)"):
    parts = []
    if proc.stdout:
        parts.append(proc.stdout)
    if proc.stderr:
        parts.append(proc.stderr)
    text = "\n".join(parts).strip()
    if text:
        return text
    rc = getattr(proc, "returncode", None)
    if rc == 0:
        return "(exit code 0; no compiler messages)"
    return f"{empty_message}; exit code={rc}"


def _run_cmd(cmd, **kwargs):
    """Run subprocess with stable UTF-8 decode (Windows locale defaults break text=True)."""
    kw = dict(capture_output=True, text=True, encoding="utf-8", errors="replace")
    kw.update(kwargs)
    return subprocess.run(cmd, **kw)


def _task_work_dir(task_id: str) -> Path:
    """Per-task scratch dir under the OS temp directory (same idea as eval_Verilog_eval_v2.run_one)."""
    work = Path(tempfile.gettempdir()) / "AnalogSAGE_rtllm" / task_id
    work.mkdir(parents=True, exist_ok=True)
    return work


def _dut_copy_path(work_dir: Path, result_code_path: str, task_id: str) -> Path:
    """Flat filename under work_dir so nested result_code_path does not require missing parents."""
    name = Path(result_code_path).name
    if not name:
        name = f"{task_id}.v"
    return work_dir / name


def _stage_readmem_files(testbench_file_path: Path, work_dir: Path) -> None:
    """Copy relative $readmemh/$readmemb files into the simulator cwd."""

    if not testbench_file_path.exists():
        return

    test_txt = testbench_file_path.read_text(encoding="utf-8", errors="replace")
    readmem_paths = re.findall(
        r"\$(?:readmemh|readmemb)\s*\(\s*\"([^\"]+)\"",
        test_txt,
    )
    for raw_path in readmem_paths:
        source = Path(raw_path)
        if source.is_absolute() or not source.exists():
            continue

        target = work_dir / source
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def check_syntax(result_code_path, task_id, code):
    work_dir = _task_work_dir(task_id)
    generated_sv_file_path = _dut_copy_path(work_dir, result_code_path, task_id)
    verilog_code = code
    generated_sv_file_path.write_text(verilog_code, encoding="utf-8", errors="replace")

    out_path = work_dir / f"{task_id}.out"
    cmd = ["iverilog", "-o", str(out_path), str(generated_sv_file_path)]

    try:
        completed = _run_cmd(cmd)
        compile_log = _merge_proc_output(completed)
        if completed.returncode == 0:
            return "Pass", compile_log
        return "Fail", compile_log
    except OSError as e:
        compile_log = f"(subprocess error)\n{e}"
        return "Fail", compile_log


def check_correctness(result_code_path, task_id, code, timeout=20):
    work_dir = _task_work_dir(task_id)
    generated_sv_file_path = _dut_copy_path(work_dir, result_code_path, task_id)
    testbench_file_path = Path(f"data/RTLLM/{task_id}/testbench.v").resolve()

    verilog_code = code
    generated_sv_file_path.write_text(verilog_code, encoding="utf-8", errors="replace")
    _stage_readmem_files(testbench_file_path, work_dir)

    vvp_path = work_dir / f"test_{task_id}.vvp"
    compile_cmd = [
        "iverilog",
        "-Wall",
        "-Winfloop",
        "-Wno-timescale",
        "-g2012",
        "-s",
        f"{task_id}_tb",
        "-o",
        str(vvp_path),
        str(generated_sv_file_path),
        str(testbench_file_path),
    ]
    run_cmd = ["vvp", "-n", str(vvp_path)]

    compile_proc = _run_cmd(compile_cmd, cwd=str(work_dir))
    compile_log = _merge_proc_output(compile_proc)

    if compile_proc.returncode != 0:
        return {
            "result": "Failed",
            "output": compile_proc.stdout or "",
            "error": compile_proc.stderr or "",
            "compile_log": compile_log,
        }

    try:
        process = _run_cmd(run_cmd, timeout=timeout, cwd=str(work_dir))
    except subprocess.TimeoutExpired:
        return {
            "result": "Timeout",
            "output": "Simulation timeout occurred. This may indicate a complex simulation or an issue in the Verilog code/testbench.",
            "compile_log": compile_log,
        }

    output_str = process.stdout or ""
    error_str = process.stderr or ""
    # VVP often prints $display to stderr on Windows; match pass/fail on merged stream.
    sim_combined = "\n".join(
        s for s in (output_str.strip(), error_str.strip()) if s
    )

    if "Your Design Passed" in sim_combined:
        result = "Passed"
    elif "failures" in sim_combined.lower():
        result = "Failed"
    elif "Failed" in sim_combined or "error" in sim_combined.lower():
        result = "Failed"
    else:
        result = "Unknown Result"

    return {
        "result": result,
        "output": output_str,
        "error": error_str,
        "compile_log": compile_log,
        # 便于排查：与判定逻辑一致，避免 stdout 为空时误以为“没有仿真输出”
        "sim_log": sim_combined,
    }
