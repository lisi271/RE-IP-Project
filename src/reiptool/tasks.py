"""Placeholder task definitions for the RE-IP tool."""

from __future__ import annotations

from typing import Iterable, List

# Default tasks list is empty; tasks are fetched from Toolbox.
DEFAULT_TASKS: List[str] = []


def as_columns(tasks: Iterable[str], columns: int = 2) -> list[list[str]]:
    """Split tasks into evenly sized columns for display."""
    tasks_list = list(tasks)
    if columns <= 1:
        return [tasks_list]

    midpoint = (len(tasks_list) + 1) // columns
    return [tasks_list[:midpoint], tasks_list[midpoint:]]
