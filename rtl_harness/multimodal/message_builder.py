from __future__ import annotations

import base64
import re
from pathlib import Path
from typing import Any, Sequence

from rtl_harness.multimodal.context import active_attachments
from rtl_harness.multimodal.schema import ImageAttachment


MARKDOWN_IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")


def _image_part(attachment: ImageAttachment) -> dict[str, Any]:
    payload = base64.b64encode(attachment.path.read_bytes()).decode("ascii")
    return {
        "type": "image_url",
        "image_url": {
            "url": f"data:{attachment.mime_type};base64,{payload}",
        },
    }


def build_user_content(
    prompt: str,
    attachments: Sequence[ImageAttachment] | None = None,
) -> str | list[dict[str, Any]]:
    images = tuple(attachments) if attachments is not None else active_attachments()
    if not images:
        return prompt

    by_ref = {image.source_ref: image for image in images}
    parts: list[dict[str, Any]] = []
    used: set[Path] = set()
    cursor = 0

    for match in MARKDOWN_IMAGE_RE.finditer(prompt):
        image = by_ref.get(match.group(1))
        if image is None:
            continue
        text = prompt[cursor : match.start()]
        if text:
            parts.append({"type": "text", "text": text})
        parts.append(
            {
                "type": "text",
                "text": f"\n[Image from specification: {image.source_ref}]\n",
            }
        )
        parts.append(_image_part(image))
        used.add(image.path)
        cursor = match.end()

    tail = prompt[cursor:]
    if tail:
        parts.append({"type": "text", "text": tail})

    for image in images:
        if image.path in used:
            continue
        parts.append(
            {
                "type": "text",
                "text": f"\n[Additional specification image: {image.source_ref}]\n",
            }
        )
        parts.append(_image_part(image))

    return parts
