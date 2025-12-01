"""Task automation pipeline for RE-IP Toolbox tasks."""

from __future__ import annotations

import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from core.selenium_toolbox.task_models import TaskDetails


def build_output_paths(base_output_folder: str, task: TaskDetails) -> Dict[str, Path]:
    """
    Build and return the output paths for a task.
    Keys: year_folder, month_folder, date_folder, task_folder.
    """
    today = datetime.now()
    year_folder = Path(base_output_folder) / str(today.year)
    month_folder = year_folder / f"{today.strftime('%m')} {today.strftime('%B')}"
    date_folder = month_folder / today.strftime("%d.%m.%Y")
    safe_batch = (task.batch_name or "task").strip().lower() or "task"
    task_folder = date_folder / safe_batch

    os.makedirs(task_folder, exist_ok=True)

    return {
        "year_folder": year_folder,
        "month_folder": month_folder,
        "date_folder": date_folder,
        "task_folder": task_folder,
    }


def copy_shared_folder(task: TaskDetails, task_folder: Path) -> Dict[str, str]:
    """
    Copy Batch# folder from the shared REIP path into the task folder.
    Returns dict with batch_number and source_shared_folder.
    """
    if not task.batch_name:
        raise ValueError("Task batch_name is required to determine batch number.")
    if not task.shared_folder:
        raise FileNotFoundError("Shared folder path is missing.")

    match = re.search(r"#(\d+)", task.batch_name)
    if not match:
        raise ValueError(f"Could not extract batch number from '{task.batch_name}'.")
    batch_number = match.group(1)

    reip_root = os.path.normpath(os.path.join(task.shared_folder, "REIP"))
    source_batch_folder = os.path.join(reip_root, f"Batch#{batch_number}")

    if not os.path.exists(source_batch_folder):
        raise FileNotFoundError(f"Batch#{batch_number} not found in REIP folder")

    destination_batch_folder = os.path.join(task_folder, f"Batch#{batch_number}")
    shutil.copytree(source_batch_folder, destination_batch_folder, dirs_exist_ok=True)

    return {
        "batch_number": batch_number,
        "source_shared_folder": source_batch_folder,
    }


def run_task_automation(task: TaskDetails, base_output_folder: str) -> Dict[str, Any]:
    """
    Automate the full Re-IP task workflow (folders + Batch copy).
    Returns a dict with created paths and copy info.
    """
    paths = build_output_paths(base_output_folder, task)
    copy_info = copy_shared_folder(task, paths["task_folder"])

    return {
        "task_folder": str(paths["task_folder"]),
        "copied_batch": copy_info["batch_number"],
        "source_shared_folder": copy_info["source_shared_folder"],
    }
