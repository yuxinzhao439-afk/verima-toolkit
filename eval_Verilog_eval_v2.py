from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


TASK_RE = re.compile(r"^Prob\d+_(?P<task_id>.+)_(?P<kind>prompt\.txt|test\.sv|ref\.sv)$")
REPO_ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class CaseFiles:
    task_id: str
    prompt: Optional[Path]
    test: Path
    ref: Path


@dataclass(frozen=True)
class EvalResult:
    task_id: str
    dut_path: str
    status: str  # ok | missing_case | missing_dut | syntax_fail | func_fail | interface_mismatch | timeout | tool_missing | error
    syntax_pass: bool
    functional_pass: bool
    mismatches: Optional[int]
    compile_rc: Optional[int]
    sim_rc: Optional[int]
    compile_log: str
    sim_log: str
    elapsed_s: float


def _which(exe: str) -> Optional[str]:
    return shutil.which(exe)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _parse_mismatches(vvp_out: str) -> Optional[int]:
    m = re.search(r"^Mismatches:\s+(\d+)\s+in\s+(\d+)\s+samples", vvp_out, flags=re.MULTILINE)
    if m:
        return int(m.group(1))
    m = re.search(r"^Hint:\s+Total mismatched samples is\s+(\d+)\s+out of", vvp_out, flags=re.MULTILINE)
    if m:
        return int(m.group(1))
    return None


def _rtllm_self_check_passed(vvp_out: str) -> bool:
    return "Your Design Passed" in vvp_out


def _parse_rtllm_failure_count(vvp_out: str) -> int:
    for pattern in (
        r"Test completed with\s+(\d+)",
        r"Failed:\s*(\d+)\s+cases",
        r"Test completed with\s+(\d+)\s*/\s*\d+\s+failures",
    ):
        match = re.search(pattern, vvp_out, flags=re.IGNORECASE)
        if match:
            return int(match.group(1))
    # A self-checking RTLLM testbench that does not print its pass marker is a
    # functional failure even when it does not report a numeric count.
    return 1


def _extract_ports_from_topmodule_instance(testbench_text: str) -> Tuple[Optional[set[str]], str]:
    """
    Try to extract expected DUT ports from `TopModule ... ( .port(signal), ... );` in testbench.
    Returns (ports, reason). If ports is None, extraction failed with reason.
    """
    # Non-greedy body until `);`, supports multiline.
    m = re.search(r"\bTopModule\b[\s\S]*?\((?P<body>[\s\S]*?)\)\s*;", testbench_text, flags=re.MULTILINE)
    if not m:
        return None, "TopModule instance not found in testbench."
    body = m.group("body")
    ports = set(re.findall(r"\.(\w+)\s*\(", body))
    if not ports:
        return None, "Could not parse named connections from TopModule instance."
    return ports, ""


def _extract_ports_from_dut(dut_text: str) -> Tuple[Optional[set[str]], str]:
    """
    Best-effort extraction of DUT port names from module header/body.
    Supports ANSI style and old-style declarations.
    """
    m = re.search(r"\bmodule\s+TopModule\b(?P<header>[\s\S]*?)\);", dut_text, flags=re.MULTILINE)
    if not m:
        return None, "Could not parse `module TopModule (...)` header."
    header = m.group("header")
    ports: set[str] = set()

    # ANSI style: input/output/inout ... <name>[, ...]
    for decl in re.findall(r"\b(?:input|output|inout)\b[^;,\n]*", header):
        # Keep identifiers only; filter known keywords.
        ids = re.findall(r"\b[A-Za-z_]\w*\b", decl)
        for token in ids:
            if token in {"input", "output", "inout", "wire", "reg", "logic", "signed"}:
                continue
            ports.add(token)

    # Fallback for old-style header: module TopModule(a, b, c)
    if not ports:
        # Remove comments first.
        cleaned = re.sub(r"//.*?$|/\*[\s\S]*?\*/", " ", header, flags=re.MULTILINE)
        ids = re.findall(r"\b[A-Za-z_]\w*\b", cleaned)
        for token in ids:
            if token in {"module", "TopModule"}:
                continue
            ports.add(token)

        # If old-style, body should contain direction declarations; extract them too.
        body_match = re.search(r"\bmodule\s+TopModule\b[\s\S]*?\);(?P<body>[\s\S]*?)\bendmodule\b", dut_text, flags=re.MULTILINE)
        if body_match:
            body = body_match.group("body")
            for decl in re.findall(r"\b(?:input|output|inout)\b\s+([^;]+);", body):
                ids2 = re.findall(r"\b[A-Za-z_]\w*\b", decl)
                for token in ids2:
                    if token in {"wire", "reg", "logic", "signed"}:
                        continue
                    ports.add(token)

    if not ports:
        return None, "No DUT ports parsed from TopModule."
    return ports, ""


def _check_interface_compat(testbench_text: str, dut_text: str) -> Tuple[bool, str]:
    expected, reason_tb = _extract_ports_from_topmodule_instance(testbench_text)
    if expected is None:
        return True, f"[Interface precheck skipped] {reason_tb}\n"
    actual, reason_dut = _extract_ports_from_dut(dut_text)
    if actual is None:
        return False, f"[Interface mismatch] {reason_dut}\nExpected ports from testbench: {sorted(expected)}\n"

    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing or extra:
        msg = "[Interface mismatch] TopModule port set mismatch.\n"
        msg += f"Expected (from testbench): {sorted(expected)}\n"
        msg += f"Actual (from DUT): {sorted(actual)}\n"
        if missing:
            msg += f"Missing in DUT: {missing}\n"
        if extra:
            msg += f"Extra in DUT: {extra}\n"
        return False, msg
    return True, ""


def index_benchmark(dataset_dumpall_dir: Path) -> Dict[str, Dict[str, Path]]:
    idx: Dict[str, Dict[str, Path]] = {}
    for p in dataset_dumpall_dir.iterdir():
        if not p.is_file():
            continue
        m = TASK_RE.match(p.name)
        if not m:
            continue
        task_id = m.group("task_id")
        kind = m.group("kind")
        idx.setdefault(task_id, {})[kind] = p
    return idx


def get_case(idx: Dict[str, Dict[str, Path]], task_id: str) -> Optional[CaseFiles]:
    e = idx.get(task_id)
    if not e:
        return None
    test = e.get("test.sv")
    ref = e.get("ref.sv")
    if not test or not ref:
        return None
    prompt = e.get("prompt.txt")
    return CaseFiles(task_id=task_id, prompt=prompt, test=test, ref=ref)

def get_case_by_task_id_fast(dataset_dumpall_dir: Path, task_id: str) -> Optional[CaseFiles]:
    """
    Fast path for single-task lookup without indexing the whole benchmark directory.
    """
    matches = list(dataset_dumpall_dir.glob(f"Prob*_{task_id}_*"))
    if not matches:
        return None

    grouped: Dict[str, Path] = {}
    for p in matches:
        m = TASK_RE.match(p.name)
        if not m:
            continue
        if m.group("task_id") != task_id:
            continue
        grouped[m.group("kind")] = p

    test = grouped.get("test.sv")
    ref = grouped.get("ref.sv")
    if not test or not ref:
        return None
    return CaseFiles(task_id=task_id, prompt=grouped.get("prompt.txt"), test=test, ref=ref)

def get_RTLLM_case(dataset_dumpall_dir: Path, task_id: str) -> Optional[CaseFiles]:
    data_path = Path(dataset_dumpall_dir) / task_id
    if data_path.exists():
        test = data_path / "testbench.v"
        ref = data_path / f"verified_{task_id}.v"
        if not ref.exists():
            ref_candidates = sorted(data_path.glob("verified_*.v"))
            if len(ref_candidates) == 1:
                ref = ref_candidates[0]
        prompt = data_path / "design_description.txt"
    else:
        return None
    return CaseFiles(task_id=task_id, prompt=prompt, test=test, ref=ref)


def _readmem_word_count(text: str) -> int:
    word_count = 0
    for line in text.splitlines():
        line = line.split("//", 1)[0].strip()
        if not line:
            continue
        word_count += len(line.split())
    return word_count


def _readmem_required_words(test_txt: str, memory_name: str) -> int | None:
    pattern = (
        rf"\b(?:reg|wire|logic|bit)\b\s*(?:\[[^\]]+\])?\s*"
        rf"{re.escape(memory_name)}\s*\[\s*(\d+)\s*:\s*(\d+)\s*\]"
    )
    match = re.search(pattern, test_txt)
    if not match:
        return None

    left = int(match.group(1))
    right = int(match.group(2))
    return abs(left - right) + 1


def _stage_readmem_files(test_txt: str, task_work: Path, case_dir: Path) -> None:
    """Copy relative $readmemh/$readmemb files into the simulator cwd."""

    readmem_paths = re.findall(
        r"\$(?:readmemh|readmemb)\s*\(\s*\"([^\"]+)\"\s*,\s*([A-Za-z_][A-Za-z0-9_$]*)",
        test_txt,
    )
    for raw_path, memory_name in readmem_paths:
        readmem_path = Path(raw_path)
        source = readmem_path if readmem_path.is_absolute() else REPO_ROOT / readmem_path
        if not source.exists():
            source = case_dir / readmem_path.name
        if not source.exists():
            continue

        target = task_work / readmem_path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

        required_words = _readmem_required_words(test_txt, memory_name)
        if required_words is None:
            continue

        staged_text = target.read_text(encoding="utf-8", errors="replace")
        existing_words = _readmem_word_count(staged_text)
        if existing_words >= required_words:
            continue

        pad_count = required_words - existing_words
        token_width = 1
        for token in staged_text.split():
            if not token.startswith("//"):
                token_width = max(len(token), 1)
                break
        padding = "\n".join("0" * token_width for _ in range(pad_count))
        target.write_text(
            staged_text.rstrip() + "\n" + padding + "\n",
            encoding="utf-8",
            errors="replace",
        )


def _stage_case_data_files(case_dir: Path, task_work: Path) -> None:
    """Copy auxiliary simulation data files used by $fopen and similar calls."""

    skip_names = {"design_description.txt", "makefile"}
    skip_suffixes = {".v", ".sv"}
    for source in case_dir.iterdir():
        if not source.is_file():
            continue
        if source.name in skip_names or source.suffix.lower() in skip_suffixes:
            continue
        shutil.copy2(source, task_work / source.name)



def run_one(
    benchmark: str,
    case: CaseFiles,
    dut_path: Path | str,
    code: str,
    work_root: Path | str,
    compile_timeout_s: int,
    sim_timeout_s: int,
    keep_work: bool,
    skip_interface_check: bool,
    include_reference: bool = True,
) -> EvalResult:
    t0 = time.time()
    dut_path = Path(dut_path)
    work_root = Path(work_root)
    task_work = work_root / case.task_id
    task_work.mkdir(parents=True, exist_ok=True)

    compile_log = ""
    sim_log = ""
    compile_rc: Optional[int] = None
    sim_rc: Optional[int] = None

    try:
        if not isinstance(case, CaseFiles):
            raise TypeError(f"`case` must be CaseFiles, got {type(case).__name__}")
        if not case.test.exists():
            raise FileNotFoundError(f"case.test not found: {case.test}")
        if not case.ref.exists():
            raise FileNotFoundError(f"case.ref not found: {case.ref}")
        if not dut_path.exists():
            raise FileNotFoundError(f"dut_path not found: {dut_path}")

        dut_txt = code
        test_txt = _read_text(case.test)
        # Minimal sanity check: match common expectation of dataset_dumpall testbenches.
        # We don't auto-rewrite module names to avoid silently changing results.
        if benchmark == 'verilogEval' and re.search(r"\bmodule\s+TopModule\b", dut_txt) is None:
            return EvalResult(
                task_id=case.task_id,
                dut_path=str(dut_path),
                status="error",
                syntax_pass=False,
                functional_pass=False,
                mismatches=None,
                compile_rc=None,
                sim_rc=None,
                compile_log="Expected DUT to define `module TopModule`, but not found.\n",
                sim_log="",
                elapsed_s=time.time() - t0,
            )
        interface_ok = True
        interface_msg = 'no_check'
        if not skip_interface_check:
            interface_ok, interface_msg = _check_interface_compat(test_txt, dut_txt)
        if not interface_ok:
            return EvalResult(
                task_id=case.task_id,
                dut_path=str(dut_path),
                status="interface_mismatch",
                syntax_pass=False,
                functional_pass=False,
                mismatches=None,
                compile_rc=None,
                sim_rc=None,
                compile_log=interface_msg,
                sim_log="",
                elapsed_s=time.time() - t0,
            )

        all_sv = task_work / "all.sv"
        vvp_out = task_work / "out.vvp"

        # Wave/VerilogEval harnesses require the reference model. The original
        # RTLLM_v2 self-checking harness does not and would otherwise duplicate
        # the DUT module when the golden design is evaluated as the candidate.
        reference_txt = _read_text(case.ref) if include_reference else ""
        all_sv.write_text(
            test_txt + "\n" + reference_txt + "\n" + dut_txt.strip() + "\n",
            encoding="utf-8",
            errors="replace",
        )
        _stage_readmem_files(test_txt, task_work, case.test.parent)
        _stage_case_data_files(case.test.parent, task_work)

        iverilog = _which("iverilog")
        vvp = _which("vvp")
        if not iverilog or not vvp:
            missing = []
            if not iverilog:
                missing.append("iverilog")
            if not vvp:
                missing.append("vvp")
            return EvalResult(
                task_id=case.task_id,
                dut_path=str(dut_path),
                status="tool_missing",
                syntax_pass=False,
                functional_pass=False,
                mismatches=None,
                compile_rc=None,
                sim_rc=None,
                compile_log=f"Missing tools in PATH: {', '.join(missing)}\n",
                sim_log="",
                elapsed_s=time.time() - t0,
            )
        if benchmark == 'verilogEval':

            compile_cmd = [
            iverilog,
            "-Wall",
            "-Winfloop",
            "-Wno-timescale",
            "-g2012",
            "-s",
            "tb",
            "-o",
            str(vvp_out),
            str(all_sv),
        ]
        if benchmark == 'RTLLM':
            compile_cmd = [
                iverilog,
                "-Wall",
                "-Winfloop",
                "-Wno-timescale",
                "-g2012",
                "-s",
                f"{case.task_id}_tb",
                "-o",
                str(vvp_out),
                str(all_sv)
                # str(dut_path),
                # str(case.ref),
                # str(case.test)

            ]
# syntax success: 通过是否能进行仿真计算
        try:
            cp = subprocess.run(
                compile_cmd,
                cwd=str(task_work),
                capture_output=True,
                text=True,
                timeout=compile_timeout_s,
            )
            compile_rc = cp.returncode
            compile_log = interface_msg + (cp.stdout or "") + (cp.stderr or "")
        except subprocess.TimeoutExpired as e:
            compile_log = f"Compile timeout after {compile_timeout_s}s\n" + ((e.stdout or "") + (e.stderr or ""))
            return EvalResult(
                task_id=case.task_id,
                dut_path=str(dut_path),
                status="timeout",
                syntax_pass=False,
                functional_pass=False,
                mismatches=None,
                compile_rc=None,
                sim_rc=None,
                compile_log=compile_log,
                sim_log="",
                elapsed_s=time.time() - t0,
            )

        if compile_rc != 0:
            return EvalResult(
                task_id=case.task_id,
                dut_path=str(dut_path),
                status="syntax_fail",
                syntax_pass=False,
                functional_pass=False,
                mismatches=None,
                compile_rc=compile_rc,
                sim_rc=None,
                compile_log=compile_log,
                sim_log="",
                elapsed_s=time.time() - t0,
            )
# function success: 通过仿真的Mismatch进行计算
        try:
            sp = subprocess.run(
                [vvp, str(vvp_out)],
                cwd=str(task_work),
                capture_output=True,
                text=True,
                timeout=sim_timeout_s,
            )
            sim_rc = sp.returncode
            sim_log = (sp.stdout or "") + (sp.stderr or "")
        except subprocess.TimeoutExpired as e:
            sim_log = f"Simulation timeout after {sim_timeout_s}s\n" + ((e.stdout or "") + (e.stderr or ""))
            return EvalResult(
                task_id=case.task_id,
                dut_path=str(dut_path),
                status="timeout",
                syntax_pass=True,
                functional_pass=False,
                mismatches=None,
                compile_rc=compile_rc,
                sim_rc=None,
                compile_log=compile_log,
                sim_log=sim_log,
                elapsed_s=time.time() - t0,
            )

        if benchmark == "RTLLM" and not include_reference:
            mismatches = (
                0
                if _rtllm_self_check_passed(sim_log)
                else _parse_rtllm_failure_count(sim_log)
            )
        elif benchmark == "RTLLM" and _rtllm_self_check_passed(sim_log):
            mismatches = 0
            sim_log += (
                "\n[Info] RTLLM self-check reported pass; ignoring auxiliary "
                "wave-check mismatches that may include undefined golden outputs.\n"
            )
        else:
            mismatches = _parse_mismatches(sim_log)
        if mismatches is None:
            # Treat as failure, but keep logs.
            return EvalResult(
                task_id=case.task_id,
                dut_path=str(dut_path),
                status="error",
                syntax_pass=True,
                functional_pass=False,
                mismatches=None,
                compile_rc=compile_rc,
                sim_rc=sim_rc,
                compile_log=compile_log,
                sim_log=sim_log + "\n[Error] Could not parse mismatches from simulator output.\n",
                elapsed_s=time.time() - t0,
            )

        ok = mismatches == 0
        wave_path = REPO_ROOT / "temp" / case.task_id
        wave_path.mkdir(parents=True, exist_ok=True)
        wave = wave_path / "wave.vcd"
        if wave.exists():
            wave.unlink()
        generated_wave = task_work / "wave.vcd"
        if generated_wave.exists():
            shutil.move(str(generated_wave), str(wave))
        else:
            sim_log += "\n[Warning] Simulation did not produce wave.vcd.\n"
        return EvalResult(
            task_id=case.task_id,
            dut_path=str(dut_path),
            status="ok" if ok else "func_fail",
            syntax_pass=True,
            functional_pass=ok,
            mismatches=mismatches,
            compile_rc=compile_rc,
            sim_rc=sim_rc,
            compile_log=compile_log,
            sim_log=sim_log,
            elapsed_s=time.time() - t0,
        )
    except Exception as e:  # noqa: BLE001
        return EvalResult(
            task_id=case.task_id,
            dut_path=str(dut_path),
            status="error",
            syntax_pass=False,
            functional_pass=False,
            mismatches=None,
            compile_rc=compile_rc,
            sim_rc=sim_rc,
            compile_log=compile_log
            + f"\n[Exception] {type(e).__name__}: {e}\n"
            + f"[Debug] case_type={type(case).__name__}, dut_path_type={type(dut_path).__name__}, work_root_type={type(work_root).__name__}\n",
            sim_log=sim_log,
            elapsed_s=time.time() - t0,
        )
    finally:
        if not keep_work:
            # Best effort cleanup per task, but keep root for multi-task runs.
            try:
                shutil.rmtree(task_work)
            except Exception:
                pass


def run_one_by_task_id(
    benchmark: str,
    task_id: str,
    gen_dir: Path | str,
    code: str,
    benchmark_dir: Path | str = Path(r"data\verilog_Eval_v2\dataset_dumpall"),
    work_root: Optional[Path | str] = None,
    compile_timeout_s: int = 30,
    sim_timeout_s: int = 150,
    keep_work: bool = False,
    skip_interface_check: bool = True,
    include_reference: bool = True,
) -> EvalResult:
    """
    Convenience wrapper for calling `run_one` with minimal inputs.

    Required inputs:
      - task_id: benchmark task id, e.g. "zero"
      - gen_dir: directory containing `<task_id>.v` or `<task_id>.sv`

    It auto-loads benchmark case files and chooses DUT path from gen_dir.
    """
    gen_dir = Path(gen_dir)
    benchmark_dir = Path(benchmark_dir)
    work_root = Path(work_root) if work_root is not None else None

    if benchmark == 'verilogEval':
        case = get_case_by_task_id_fast(benchmark_dir, task_id)
    elif benchmark == 'RTLLM':
        case = get_RTLLM_case(benchmark_dir, task_id)
    else:
        case = None
    if case is None:
        return EvalResult(
            task_id=task_id,
            dut_path=str(gen_dir),
            status="missing_case",
            syntax_pass=False,
            functional_pass=False,
            mismatches=None,
            compile_rc=None,
            sim_rc=None,
            compile_log="Could not find matching ProbXXX_<task_id>_{test/ref}.sv in benchmark_dir.\n",
            sim_log="",
            elapsed_s=0.0,
        )

    dut_path = gen_dir
    # dut_v = gen_dir / f"{task_id}.v"
    # dut_sv = gen_dir / f"{task_id}.sv"
    # if dut_sv.exists():
    #     dut_path = dut_sv
    # elif dut_v.exists():
    #     dut_path = dut_v
    # else:
    #     return EvalResult(
    #         task_id=task_id,
    #         dut_path=str(dut_v),
    #         status="missing_dut",
    #         syntax_pass=False,
    #         functional_pass=False,
    #         mismatches=None,
    #         compile_rc=None,
    #         sim_rc=None,
    #         compile_log="",
    #         sim_log="",
    #         elapsed_s=0.0,
    #     )

    if work_root is None:
        with tempfile.TemporaryDirectory(prefix=f"verilog_eval_v2_{task_id}_") as tdir:
            return run_one(
                benchmark,
                case=case,
                dut_path=dut_path,
                code = code,
                work_root=Path(tdir),
                compile_timeout_s=compile_timeout_s,
                sim_timeout_s=sim_timeout_s,
                keep_work=keep_work,
                skip_interface_check=skip_interface_check,
                include_reference=include_reference,
            )

    work_root.mkdir(parents=True, exist_ok=True)
    return run_one(
        benchmark,
        case=case,
        dut_path=dut_path,
        code = code,
        work_root=work_root,
        compile_timeout_s=compile_timeout_s,
        sim_timeout_s=sim_timeout_s,
        keep_work=keep_work,
        skip_interface_check = skip_interface_check,
        include_reference=include_reference,
    )


def discover_duts(gen_dir: Path) -> Dict[str, Path]:
    d: Dict[str, Path] = {}
    for p in gen_dir.iterdir():
        if not p.is_file():
            continue
        if p.suffix.lower() not in {".v", ".sv"}:
            continue
        task_id = p.stem
        # If duplicates exist, prefer .sv
        if task_id in d and d[task_id].suffix.lower() == ".sv":
            continue
        d[task_id] = p
    return d


def write_jsonl(path: Path, rows: Iterable[EvalResult]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r.__dict__, ensure_ascii=False) + "\n")


def write_csv(path: Path, rows: List[EvalResult]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].__dict__.keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r.__dict__)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Evaluate LLM-generated Verilog on verilog-eval v2 (dataset_dumpall) using iverilog + vvp.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    ap.add_argument("--benchmark_dir", default=r"data\verilog_Eval_v2\dataset_dumpall", help="Path to dataset_dumpall directory.")
    ap.add_argument("--gen_dir", required=True, help="Directory containing generated DUT files like zero.v")
    ap.add_argument("--out_jsonl", default=r"eval_results.jsonl", help="Output JSONL path")
    ap.add_argument("--out_csv", default=r"eval_results.csv", help="Output CSV path")
    ap.add_argument("--workdir", default="", help="Work directory (default: temporary dir)")
    ap.add_argument("--tasks", default="", help="Comma-separated task_ids to run (default: all found in gen_dir)")
    ap.add_argument("--compile_timeout_s", type=int, default=30, help="iverilog timeout per task")
    ap.add_argument("--sim_timeout_s", type=int, default=30, help="vvp timeout per task")
    ap.add_argument("--keep_work", action="store_true", help="Keep per-task work dirs for debugging")
    ap.add_argument("--skip_interface_check", action="store_true", help="switch of whether do the interface chack")
    ap.add_argument("--benchmark", type = str, default= 'verilogEval', help="which benchmark")
    args = ap.parse_args()

    bench_dir = Path(args.benchmark_dir)
    gen_dir = Path(args.gen_dir)
    out_jsonl = Path(args.out_jsonl)
    out_csv = Path(args.out_csv)

    if not bench_dir.exists():
        print(f"[Error] benchmark_dir not found: {bench_dir}", file=sys.stderr)
        return 2
    if not gen_dir.exists():
        print(f"[Error] gen_dir not found: {gen_dir}", file=sys.stderr)
        return 2

    idx = index_benchmark(bench_dir)
    duts = discover_duts(gen_dir)

    if args.tasks.strip():
        selected = {t.strip() for t in args.tasks.split(",") if t.strip()}
    else:
        selected = set(duts.keys())

    task_ids = sorted(selected)
    if not task_ids:
        print("[Error] No tasks selected / no DUT files found.", file=sys.stderr)
        return 2

    if args.workdir.strip():
        work_root = Path(args.workdir)
        work_root.mkdir(parents=True, exist_ok=True)
        temp_root_ctx = None
    else:
        temp_root_ctx = tempfile.TemporaryDirectory(prefix="verilog_eval_v2_")
        work_root = Path(temp_root_ctx.name)

    results: List[EvalResult] = []
    try:
        for task_id in task_ids:
            dut_path = duts.get(task_id)
            if dut_path is None:
                results.append(
                    EvalResult(
                        task_id=task_id,
                        dut_path=str(gen_dir / f"{task_id}.v"),
                        status="missing_dut",
                        syntax_pass=False,
                        functional_pass=False,
                        mismatches=None,
                        compile_rc=None,
                        sim_rc=None,
                        compile_log="",
                        sim_log="",
                        elapsed_s=0.0,
                    )
                )
                continue

            case = get_case(idx, task_id)
            if case is None:
                results.append(
                    EvalResult(
                        task_id=task_id,
                        dut_path=str(dut_path),
                        status="missing_case",
                        syntax_pass=False,
                        functional_pass=False,
                        mismatches=None,
                        compile_rc=None,
                        sim_rc=None,
                        compile_log="Could not find matching ProbXXX_<task_id>_{test/ref}.sv in benchmark_dir.\n",
                        sim_log="",
                        elapsed_s=0.0,
                    )
                )
                continue

            r = run_one(
                benchmark,
                case=case,
                dut_path=dut_path,
                work_root=work_root,
                compile_timeout_s=args.compile_timeout_s,
                sim_timeout_s=args.sim_timeout_s,
                keep_work=args.keep_work,
            )
            results.append(r)

    finally:
        if temp_root_ctx is not None and not args.keep_work:
            temp_root_ctx.cleanup()

    write_jsonl(out_jsonl, results)
    write_csv(out_csv, results)

    total = len(results)
    syntax_pass = sum(1 for r in results if r.syntax_pass)
    func_pass = sum(1 for r in results if r.functional_pass)
    cond_den = max(syntax_pass, 1)
    print(f"Total: {total}")
    print(f"Syntax pass: {syntax_pass} ({syntax_pass/total:.3%})")
    print(f"Functional pass: {func_pass} ({func_pass/total:.3%})")
    print(f"Conditional functional (given syntax): {func_pass/cond_den:.3%}")
    print(f"Wrote: {out_jsonl}")
    print(f"Wrote: {out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
