from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ImageAttachment:
    path: Path
    source_ref: str
    mime_type: str
    sha256: str

    def to_manifest(self) -> dict[str, str]:
        return {
            "path": str(self.path),
            "source_ref": self.source_ref,
            "mime_type": self.mime_type,
            "sha256": self.sha256,
        }
