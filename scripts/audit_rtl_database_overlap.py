#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


RISKY_RECORD_IDS = {"add8_2", "adder_32bit_3", "adder_8bit_3", "full_adder_78"}


def norm_name(text: object) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")


def norm_code(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//.*", "", text)
    return re.sub(r"\s+", "", text).lower()


def module_names(code: str) -> set[str]:
    return {
        norm_name(match)
        for match in re.findall(r"\bmodule\s+([A-Za-z_][A-Za-z0-9_$]*)", code)
    }


def benchmark_tasks_and_references(root: Path) -> tuple[set[str], list[Path]]:
    tasks: set[str] = set()
    refs: list[Path] = []
    for rel in ["data/RTLLM_v2", "data/RTLLM_V2_WAVE"]:
        base = root / rel
        if not base.exists():
            continue
        for child in base.iterdir():
            if child.is_dir():
                tasks.add(norm_name(child.name))
                refs.extend(child.glob("verified*.v"))
                refs.extend(child.glob("*ref*.v"))

    verilog_eval = root / "data" / "verilog_Eval_v2" / "dataset_dumpall"
    if verilog_eval.exists():
        for prompt in verilog_eval.glob("Prob*_prompt.txt"):
            task = re.sub(r"^Prob\d+_", "", prompt.stem).removesuffix("_prompt")
            tasks.add(norm_name(task))
        refs.extend(verilog_eval.glob("*_ref.sv"))

    refs.extend((root / "data").glob("*.v"))
    return tasks, sorted(set(ref for ref in refs if ref.is_file()))


def audit(root: Path) -> dict[str, object]:
    db_path = root / "rtl_vector_database.json"
    data = json.loads(db_path.read_text(encoding="utf-8"))
    records = data.get("records", [])
    bench_tasks, ref_files = benchmark_tasks_and_references(root)

    ref_hashes: dict[str, str] = {}
    ref_modules: set[str] = set()
    for ref in ref_files:
        text = ref.read_text(encoding="utf-8", errors="ignore")
        ref_hashes[hashlib.sha1(norm_code(text).encode()).hexdigest()] = str(
            ref.relative_to(root)
        )
        ref_modules |= module_names(text)

    id_overlaps: list[str] = []
    module_overlaps: list[dict[str, object]] = []
    exact_code_matches: list[dict[str, str]] = []
    for record in records:
        record_id = record.get("id", "")
        code = record.get("verilog_code") or ""
        record_modules = module_names(code)
        if norm_name(record_id) in bench_tasks:
            id_overlaps.append(record_id)
        task_hits = sorted(record_modules & bench_tasks)
        module_hits = sorted(record_modules & ref_modules)
        if task_hits or module_hits:
            module_overlaps.append(
                {
                    "id": record_id,
                    "task_name_hits": task_hits,
                    "benchmark_module_hits": module_hits,
                }
            )
        code_hash = hashlib.sha1(norm_code(code).encode()).hexdigest()
        if code_hash in ref_hashes:
            exact_code_matches.append({"id": record_id, "file": ref_hashes[code_hash]})

    id_overlaps = sorted(set(id_overlaps))
    module_overlaps = sorted(module_overlaps, key=lambda item: str(item["id"]))
    exact_code_matches = sorted(
        exact_code_matches,
        key=lambda item: (item["id"], item["file"]),
    )
    passed = not id_overlaps and not module_overlaps and not exact_code_matches
    return {
        "criteria": ["task_id", "module_name", "exact_normalized_rtl"],
        "record_count": len(records),
        "benchmark_task_count": len(bench_tasks),
        "benchmark_reference_file_count": len(ref_files),
        "id_overlaps": id_overlaps,
        "module_overlaps": module_overlaps,
        "exact_code_matches": exact_code_matches,
        "passed": passed,
    }


def prune_risky(root: Path) -> None:
    db_path = root / "rtl_vector_database.json"
    data = json.loads(db_path.read_text(encoding="utf-8"))
    old_count = len(data.get("records", []))
    data["records"] = [
        record
        for record in data.get("records", [])
        if record.get("id") not in RISKY_RECORD_IDS
    ]
    db_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"rtl_vector_database records: {old_count} -> {len(data['records'])}")

    source_dir = root / "data" / "RTL_database"
    deleted: list[str] = []
    for record_id in RISKY_RECORD_IDS:
        source_path = source_dir / f"{record_id}.json"
        if source_path.exists():
            source_path.unlink()
            deleted.append(source_path.name)
    print(f"deleted source jsons: {sorted(deleted)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prune-risky", action="store_true")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--fail-on-overlap", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    if args.prune_risky:
        prune_risky(root)
    report = audit(root)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    if args.fail_on_overlap and not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
