from __future__ import annotations

import pytest

from rtl_harness.controllers.main_loop import (
    HarnessConfig,
    HarnessController,
    _apply_task_order,
)
from run_harness import parse_design_names


def test_parse_design_names() -> None:
    assert parse_design_names("'kmap1','zero'") == ["kmap1", "zero"]
    assert parse_design_names('"foo", bar') == ["foo", "bar"]


def test_task_order_helpers() -> None:
    tasks = ["a", "b", "c", "d"]
    assert _apply_task_order(tasks, "original", 0) == tasks
    assert _apply_task_order(tasks, "reverse", 0) == ["d", "c", "b", "a"]
    assert _apply_task_order(tasks, "random", 7) == _apply_task_order(tasks, "random", 7)
    assert _apply_task_order(tasks, "random", 7) != tasks
    with pytest.raises(ValueError):
        _apply_task_order(tasks, "sideways", 0)


def test_controller_task_order_modes_load_rtllm2() -> None:
    original = HarnessController(
        HarnessConfig(benchmark="RTLLM2", max_tasks=5, task_order="original")
    ).selected_task_ids()
    reverse = HarnessController(
        HarnessConfig(benchmark="RTLLM2", max_tasks=5, task_order="reverse")
    ).selected_task_ids()
    random_once = HarnessController(
        HarnessConfig(benchmark="RTLLM2", max_tasks=5, task_order="random", task_seed=11)
    ).selected_task_ids()
    random_twice = HarnessController(
        HarnessConfig(benchmark="RTLLM2", max_tasks=5, task_order="random", task_seed=11)
    ).selected_task_ids()

    assert len(original) == 5
    assert len(reverse) == 5
    assert random_once == random_twice
    assert original != reverse
    assert original != random_once
