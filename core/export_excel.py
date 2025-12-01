"""Excel export helpers for RE-IP Toolbox tasks."""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from core.selenium_toolbox.task_models import TaskDetails

DEFAULT_TEMPLATE_PATH = "data/RE-IP Check List.xlsm"


def _clean(value: str | None) -> str:
    return value or ""


def fill_checklist_template(
    task: TaskDetails,
    template_path: str = DEFAULT_TEMPLATE_PATH,
    output_path: str = "",
) -> str:
    """
    Load the RE-IP Check List.xlsm template (keep_vba=True), fill required fields,
    and save the filled file to output_path.

    Fields:
        - Row 20, Col 2: task.batch_name
        - Row 21, Col 2: task.shared_folder
        - Row 22, Col 2: task.cm_number
        - Row 23, Col 2: task.sm_number
        - Row 24, Col 2: task.engineer_name
    """
    template = Path(template_path or DEFAULT_TEMPLATE_PATH)
    if not template.exists():
        raise FileNotFoundError(f"Template not found: {template}")

    wb = load_workbook(template, keep_vba=True)
    ws = wb.active

    # TODO: adjust row/column indices if the template changes.
    ws.cell(row=20, column=2).value = _clean(task.batch_name)
    ws.cell(row=21, column=2).value = _clean(task.shared_folder)
    ws.cell(row=22, column=2).value = _clean(task.cm_number)
    ws.cell(row=23, column=2).value = _clean(task.sm_number)
    ws.cell(row=24, column=2).value = _clean(task.engineer_name)

    output = Path(output_path or template.name)
    output.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output)
    return str(output)
