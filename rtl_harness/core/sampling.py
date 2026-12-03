from __future__ import annotations

from typing import Any


_sampling_config: dict[str, Any] = {
    "temperature": 1.0,
    "top_p": 1.0,
    "max_tokens": 32768,
    "seed": 1,
}


def configure_llm_sampling(
    *,
    temperature: float = 1.0,
    top_p: float = 1.0,
    max_tokens: int = 32768,
    seed: int = 1,
) -> None:
    """Configure the actual sampling parameters sent to every chat request."""

    _sampling_config.update(
        {
            "temperature": float(temperature),
            "top_p": float(top_p),
            "max_tokens": int(max_tokens),
            "seed": int(seed),
        }
    )


def llm_sampling_config() -> dict[str, Any]:
    return dict(_sampling_config)
