"""Data models used by the Selenium toolbox scraper."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TaskSummary:
    title: str
    batch_url: str


@dataclass
class TaskDetails:
    batch_name: str | None
    cm_number: str | None
    sm_number: str | None
    open_cm_date: str | None
    migration_mode: str | None  # "Re-IP with Trunk", "Re-IP During migration", or "Mix Re-IP"
    shared_folder: str | None  # UNC path from "Go to public folder"
    engineer_name: str | None  # from Open CM section (for Excel export)
