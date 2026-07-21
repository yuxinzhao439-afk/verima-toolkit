from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Iterator, Sequence

from rtl_harness.multimodal.schema import ImageAttachment


_state = threading.local()


def active_attachments() -> tuple[ImageAttachment, ...]:
    return tuple(getattr(_state, "attachments", ()))


@contextmanager
def multimodal_context(
    attachments: Sequence[ImageAttachment],
) -> Iterator[None]:
    previous = active_attachments()
    _state.attachments = tuple(attachments)
    try:
        yield
    finally:
        _state.attachments = previous
