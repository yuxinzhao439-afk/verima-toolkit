from __future__ import annotations

import hashlib
import mimetypes
import re
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote

from rtl_harness.multimodal.schema import ImageAttachment


MARKDOWN_IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
SUPPORTED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


def image_references(spec: str) -> list[str]:
    return [match.group(1).strip() for match in MARKDOWN_IMAGE_RE.finditer(spec)]


def _candidate_task_dirs(
    root: Path,
    *,
    task: str,
    task_level: str,
    system: str,
    system_members: Iterable[str] = (),
) -> list[Path]:
    if task_level == "module":
        return [root / system / task]

    suite = {
        "sdc_controller": "sdc",
        "aes_cipher_top": "aes",
        "aes_inv_cipher_top": "aes",
        "e203_cpu_top": "e203_hbirdv2",
    }.get(task)
    if not suite:
        return []
    members = [task, *system_members]
    return [root / suite / member for member in dict.fromkeys(members)]


def _resolve_reference(reference: str, task_dirs: list[Path]) -> Path | None:
    relative = Path(unquote(reference).replace("/", "\\"))
    for task_dir in task_dirs:
        candidate = (task_dir / relative).resolve()
        if candidate.is_file():
            return candidate

    suffix_parts = tuple(part.lower() for part in relative.parts if part not in {".", ".."})
    basename = relative.name.lower()
    matches: list[Path] = []
    for task_dir in task_dirs:
        if not task_dir.is_dir():
            continue
        for candidate in task_dir.rglob(relative.name):
            lowered = tuple(part.lower() for part in candidate.parts)
            if candidate.suffix.lower() not in SUPPORTED_IMAGE_SUFFIXES:
                continue
            if suffix_parts and lowered[-len(suffix_parts) :] == suffix_parts:
                return candidate.resolve()
            if candidate.name.lower() == basename:
                matches.append(candidate.resolve())
    return matches[0] if len(matches) == 1 else None


def resolve_realbench_images(
    spec: str,
    *,
    root: Path,
    task: str,
    task_level: str,
    system: str,
    system_members: Iterable[str] = (),
) -> tuple[list[ImageAttachment], list[str]]:
    task_dirs = _candidate_task_dirs(
        root,
        task=task,
        task_level=task_level,
        system=system,
        system_members=system_members,
    )
    attachments: list[ImageAttachment] = []
    unresolved: list[str] = []
    seen_paths: set[Path] = set()
    seen_references: set[str] = set()

    for reference in image_references(spec):
        if reference in seen_references:
            continue
        seen_references.add(reference)
        path = _resolve_reference(reference, task_dirs)
        if path is None:
            unresolved.append(reference)
            continue
        if path in seen_paths:
            continue
        seen_paths.add(path)
        mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        attachments.append(
            ImageAttachment(
                path=path,
                source_ref=reference,
                mime_type=mime_type,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            )
        )
    return attachments, unresolved
