#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from audit_rtl_database_overlap import (
    benchmark_tasks_and_references,
    module_names,
    norm_code,
    norm_name,
)


def description_text(source: dict[str, object]) -> str:
    ports = source.get("ports") or []
    comments = source.get("comments") or []
    return "\n".join(
        [
            f"Module: {source.get('module_name', '')}",
            f"Description: {source.get('description', '')}",
            f"Ports: {json.dumps(ports, ensure_ascii=False)}",
            f"Comments: {json.dumps(comments, ensure_ascii=False)}",
        ]
    )


def load_benchmark_fingerprints(root: Path) -> tuple[set[str], set[str], set[str]]:
    tasks, refs = benchmark_tasks_and_references(root)
    ref_modules: set[str] = set()
    ref_codes: set[str] = set()
    for ref in refs:
        text = ref.read_text(encoding="utf-8", errors="ignore")
        ref_modules |= module_names(text)
        ref_codes.add(norm_code(text))
    return tasks, ref_modules, ref_codes


def safe_missing_sources(root: Path) -> list[tuple[str, Path, dict[str, object]]]:
    db_path = root / "rtl_vector_database.json"
    db = json.loads(db_path.read_text(encoding="utf-8"))
    existing_ids = {record.get("id") for record in db.get("records", [])}
    tasks, ref_modules, ref_codes = load_benchmark_fingerprints(root)

    selected: list[tuple[str, Path, dict[str, object]]] = []
    for path in sorted((root / "data" / "RTL_database").glob("*.json")):
        record_id = path.stem
        if record_id in existing_ids:
            continue
        source = json.loads(path.read_text(encoding="utf-8"))
        code = str(source.get("verilog_code") or "")
        mods = module_names(code)
        if norm_name(record_id) in tasks:
            continue
        if mods & tasks:
            continue
        if mods & ref_modules:
            continue
        if norm_code(code) in ref_codes:
            continue
        selected.append((record_id, path, source))
    return selected


def embed_texts(texts: list[str], model: str) -> list[list[float]]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is required to generate compatible embeddings.")
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("The openai Python package is required to generate embeddings.") from exc
    client = OpenAI(api_key=api_key)
    response = client.embeddings.create(model=model, input=texts)
    return [item.embedding for item in response.data]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=4)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    db_path = root / "rtl_vector_database.json"
    db = json.loads(db_path.read_text(encoding="utf-8"))
    model = db.get("model_name", "text-embedding-3-large")
    candidates = safe_missing_sources(root)
    picked = candidates[: args.count]

    print(
        json.dumps(
            {
                "current_record_count": len(db.get("records", [])),
                "requested_count": args.count,
                "safe_missing_candidates": [record_id for record_id, _, _ in candidates],
                "selected": [record_id for record_id, _, _ in picked],
                "model": model,
                "write": args.write,
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    if not args.write:
        return
    if len(picked) < args.count:
        raise RuntimeError(f"Only found {len(picked)} safe missing sources; need {args.count}.")

    texts = [description_text(source) for _, _, source in picked]
    embeddings = embed_texts(texts, str(model))
    for (record_id, _, source), text, embedding in zip(picked, texts, embeddings):
        db.setdefault("records", []).append(
            {
                "id": record_id,
                "description_text": text,
                "embedding": embedding,
                "verilog_code": source.get("verilog_code", ""),
            }
        )

    db_path.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"rtl_vector_database records: {len(db['records'])}")


if __name__ == "__main__":
    main()
