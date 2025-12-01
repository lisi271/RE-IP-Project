from __future__ import annotations

from .task_models import TaskDetails


def save_tasks_to_excel(tasks: list[TaskDetails], excel_path: str) -> None:
    """
    Save or append the given tasks to an Excel file at excel_path.

    Columns should include at least:
    - Batch name
    - CM#
    - SM#
    - Open CM date
    - Migration mode
    - Engineer name
    - Shared folder
    """
    raise NotImplementedError("Excel export not implemented yet.")
