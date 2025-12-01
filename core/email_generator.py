"""Outlook draft generator."""

from __future__ import annotations

from pathlib import Path

from core.selenium_toolbox.task_models import TaskDetails


def create_outlook_draft(task: TaskDetails, excel_file_path: str) -> None:
    """
    Use win32com.client.Dispatch('Outlook.Application') to:
        - Create a new mail item
        - Set Subject: f"Re-IP Batch {task.batch_name} - CM {task.cm_number}"
        - Fill Body with CM, SM, migration mode, engineer name, dates, and folder path
        - Attach excel_file_path
        - Save the email to Drafts (Do not send)
    """
    try:
        import win32com.client  # type: ignore
    except ImportError as exc:  # pragma: no cover - environment-specific
        raise ImportError("pywin32 is required for Outlook automation.") from exc

    excel_path = Path(excel_file_path)
    outlook = win32com.client.Dispatch("Outlook.Application")
    mail = outlook.CreateItem(0)  # 0 = olMailItem

    mail.Subject = f"Re-IP Batch {task.batch_name or ''} - CM {task.cm_number or ''}".strip()

    body_lines = [
        f"Batch: {task.batch_name or ''}",
        f"CM#: {task.cm_number or ''}",
        f"SM#: {task.sm_number or ''}",
        f"Engineer: {task.engineer_name or ''}",
        f"Migration mode: {task.migration_mode or ''}",
        f"Open CM date: {task.open_cm_date or ''}",
        f"Shared folder: {task.shared_folder or ''}",
        "",
        "Attached is the completed checklist.",
    ]
    mail.Body = "\n".join(body_lines)

    if excel_path.exists():
        mail.Attachments.Add(str(excel_path))

    mail.Save()  # save as draft (does not send)
