"""Tkinter UI entrypoint for the RE-IP tool."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence
import tkinter as tk
from tkinter import ttk
import sys
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from .accounts import DEFAULT_ACCOUNTS_FILE, load_accounts, save_accounts
from .tasks import DEFAULT_TASKS, as_columns

# Ensure project root is on sys.path so we can import core modules when run via run.py.
ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.task_runner import run_task_automation  # type: ignore
from core.utils.threading_utils import run_in_thread  # type: ignore
from core.selenium_toolbox.task_models import TaskDetails, TaskSummary  # type: ignore
from core.selenium_toolbox.browser import create_headless_driver  # type: ignore
from core.selenium_toolbox.login import ensure_logged_in  # type: ignore
from core.selenium_toolbox.scraper import get_today_tasks, get_task_details
from core.setup_wizard import load_config, run_setup_wizard, save_config
from core.chromedriver_installer import ensure_chromedriver
from core.utils.ui import register_log_callback, log_message

PRIMARY_COLOR = "#1e88e5"  # blue accent for the UI


class ReIpToolApp(tk.Tk):
    """Desktop application for managing RE-IP tasks."""

    def __init__(
        self,
        accounts_path: str | Path | None = None,
        tasks: Sequence[str] | None = None,
        config: dict | None = None,
    ) -> None:
        super().__init__()

        self.config_data = config or {}

        self.accounts_path = Path(accounts_path) if accounts_path else DEFAULT_ACCOUNTS_FILE
        self.accounts = load_accounts(self.accounts_path)
        self.tasks = list(tasks) if tasks is not None else list(DEFAULT_TASKS)
        self.task_summaries = [TaskSummary(title=t, batch_url="") for t in self.tasks]
        output_folder = (
            self.config_data.get("paths", {}).get("output_folder") or "output"
        )
        self.output_root = Path(output_folder)
        self.processing_label: tk.Widget | None = None

        self.title("RE-IP Tool")
        self.geometry("950x700")
        self.configure(bg="white")

        # Log console
        self.log_frame = tk.Frame(self.master, bg="black")
        self.log_frame.place(x=10, y=450, width=600, height=200)

        self.log_text = tk.Text(
            self.log_frame,
            bg="black",
            fg="lime",
            insertbackground="white",
            state="disabled"
        )
        self.log_text.pack(fill="both", expand=True)

        # Register callback so log messages show in this widget
        register_log_callback(self.append_log)

        self.build_ui()

    def append_log(self, msg):
        def _write():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", msg + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        # Ensure thread-safe updates
        try:
            self.after(0, _write)
        except Exception:
            _write()

    def _get_dashboard_url(self) -> str:
        """Return the Toolbox dashboard URL from config with a sensible default."""
        return (
            self.config_data.get("paths", {}).get("toolbox_dashboard_url")
            or self.config_data.get("toolbox_dashboard_url")
            or "https://c-toolbox.3cis.net/dashboard"
        )

    def _get_toolbox_credentials(self) -> tuple[str, str]:
        """Get Toolbox credentials from config.json with a fallback to accounts.json."""
        account_cfg = self.config_data.get("accounts", {}).get("toolbox", {}) if self.config_data else {}
        email = (
            account_cfg.get("email")
            or account_cfg.get("username")
            or self.accounts.get("toolbox", {}).get("email", "")
        )
        password = account_cfg.get("password") or self.accounts.get("toolbox", {}).get("password", "")
        return email, password

    def _prepare_toolbox_driver(self):
        """Launch the browser, navigate to Toolbox, and ensure login."""
        driver = create_headless_driver()
        dashboard_url = self._get_dashboard_url()
        log_message("Navigating to dashboard…")
        driver.get(dashboard_url)
        email, password = self._get_toolbox_credentials()
        ensure_logged_in(driver, email, password)
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.todo-task-list"))
            )
            log_message("Dashboard loaded.")
        except TimeoutException:
            driver.quit()
            raise
        return driver

    # ------------------------------------------------------------------ UI
    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        # Header (title + emails + sign-in)
        header_frame = tk.Frame(self, bg=PRIMARY_COLOR)
        header_frame.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(10, 0))

        title_label = tk.Label(
            header_frame,
            text="RE-IP Tool",
            font=("Segoe UI", 14, "bold"),
            bg=PRIMARY_COLOR,
            fg="white",
        )
        title_label.pack(side="top")

        email_frame = tk.Frame(header_frame, bg=PRIMARY_COLOR)
        email_frame.pack(side="right", padx=30)

        self.toolbox_label = tk.Label(
            email_frame, text="", bg=PRIMARY_COLOR, fg="white", font=("Segoe UI", 9)
        )
        self.toolbox_label.pack(anchor="e")

        self.cada_label = tk.Label(
            email_frame, text="", bg=PRIMARY_COLOR, fg="white", font=("Segoe UI", 9)
        )
        self.cada_label.pack(anchor="e")

        self.refresh_account_labels()

        signin_btn = ttk.Button(
            email_frame,
            text="Sign in / Update accounts",
            command=self.open_accounts_dialog,
        )
        signin_btn.pack(anchor="e", pady=(5, 0))

        # Left side: main buttons
        style = ttk.Style(self)
        style.configure("MainButton.TButton", font=("Segoe UI", 11), padding=(20, 10))
        style.configure("Task.TButton", font=("Segoe UI", 10), padding=(12, 8))
        style.configure("Task.TLabel", font=("Segoe UI", 10))

        left_frame = tk.Frame(self, bg="white")
        self.left_frame = left_frame

        batch_btn_frame = tk.Frame(left_frame, bg="white", padx=2, pady=2)
        batch_btn_frame.pack(pady=20)
        batch_btn_frame.configure(highlightbackground=PRIMARY_COLOR, highlightthickness=2, bd=0)

        batch_btn = ttk.Button(
            batch_btn_frame,
            text="Batch Start Tool",
            style="MainButton.TButton",
            command=self.on_batch_start,
        )
        batch_btn.pack()

        cada_btn_frame = tk.Frame(left_frame, bg="white", padx=2, pady=2)
        cada_btn_frame.pack(pady=20)
        cada_btn_frame.configure(highlightbackground=PRIMARY_COLOR, highlightthickness=2, bd=0)

        cada_btn = ttk.Button(
            cada_btn_frame,
            text="Cada Rules",
            style="MainButton.TButton",
            command=self.on_cada_rules,
        )
        cada_btn.pack()

        # Right side: tasks box
        right_frame = tk.Frame(self, bg="white")
        self.tasks_frame = right_frame

        outer_box = tk.Frame(right_frame, bg="white", padx=15, pady=15)
        outer_box.configure(highlightbackground=PRIMARY_COLOR, highlightthickness=2, bd=0)
        outer_box.pack()

        title_tasks = tk.Label(
            outer_box,
            text="Tasks for Today:",
            font=("Segoe UI", 11, "bold"),
            bg="white",
        )
        title_tasks.pack(anchor="w", pady=(0, 10))

        inner_box = tk.Frame(outer_box, bg="white", padx=15, pady=10)
        inner_box.configure(highlightbackground=PRIMARY_COLOR, highlightthickness=2, bd=0)
        inner_box.pack(fill="both", expand=True)

        inner_box.grid_columnconfigure(0, weight=1)
        inner_box.grid_columnconfigure(1, weight=1)

        self.tasks_container = inner_box
        self.task_widgets: list[tk.Widget] = []

        # Set initial layout: tasks are read-only until batch mode is entered.
        self.show_default_layout()
        self.refresh_tasks_async()

        # Footer: name
        footer_frame = tk.Frame(self, bg="white")
        footer_frame.grid(row=2, column=0, columnspan=2, sticky="sew", padx=40, pady=20)

        back_btn = ttk.Button(footer_frame, text="Back", command=self.on_back)
        back_btn.pack(side="left")

        name_label = tk.Label(
            footer_frame,
            text="Lis Krasniqi",
            font=("Segoe UI", 10),
            bg="white",
        )
        name_label.pack(side="right")

    def update_tasks(self, tasks: Iterable[str], clickable: bool = False) -> None:
        """Rebuild the Tasks for Today panel in either label or button mode."""
        for widget in self.task_widgets:
            widget.destroy()
        self.task_widgets.clear()

        columns = as_columns(list(tasks), columns=2)
        for col_index, col_tasks in enumerate(columns):
            for row_index, task_name in enumerate(col_tasks):
                if clickable:
                    widget = ttk.Button(
                        self.tasks_container,
                        text=task_name,
                        command=lambda t=task_name: self.on_task_clicked(t),
                        style="Task.TButton",
                    )
                else:
                    widget = ttk.Label(
                        self.tasks_container,
                        text=task_name,
                        anchor="w",
                        style="Task.TLabel",
                    )

                widget.grid(row=row_index, column=col_index, sticky="w", pady=2)
                self.task_widgets.append(widget)

    def show_default_layout(self) -> None:
        """Show the standard two-column layout with read-only tasks."""
        self.left_frame.grid(row=1, column=0, sticky="n", padx=40, pady=40)
        self.tasks_frame.grid(row=1, column=1, columnspan=1, sticky="n", padx=40, pady=40)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=2)
        self.update_tasks(self.tasks, clickable=False)

    def show_tasks_only(self) -> None:
        """Center the tasks panel and make tasks clickable (batch mode)."""
        self.left_frame.grid_remove()
        self.tasks_frame.grid(row=1, column=0, columnspan=2, sticky="n", padx=120, pady=40)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.update_tasks(self.tasks, clickable=True)

    def set_processing(self, processing: bool) -> None:
        """Toggle processing indicator on the tasks panel."""
        if processing:
            if self.processing_label is None:
                self.processing_label = ttk.Label(self.tasks_frame, text="Processing…", foreground="gray")
                self.processing_label.pack(side="top", pady=(0, 6))
        else:
            if self.processing_label is not None:
                self.processing_label.destroy()
                self.processing_label = None

    # ------------------------------------------------------------------ accounts
    def refresh_account_labels(self) -> None:
        """Update account email labels from stored accounts."""
        toolbox_email = self.accounts.get("toolbox", {}).get("email") or "toolbox account"
        cada_email = self.accounts.get("cada", {}).get("email") or "cada account"
        self.toolbox_label.config(text=toolbox_email)
        self.cada_label.config(text=cada_email)

    def open_accounts_dialog(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Accounts")
        dialog.configure(bg="white")
        dialog.resizable(False, False)

        tk.Label(dialog, text="Toolbox Email:", bg="white").grid(
            row=0, column=0, sticky="w", padx=10, pady=(10, 2)
        )
        toolbox_email_var = tk.StringVar(value=self.accounts["toolbox"]["email"])
        tk.Entry(dialog, textvariable=toolbox_email_var, width=35).grid(
            row=0, column=1, padx=10, pady=(10, 2)
        )

        tk.Label(dialog, text="Toolbox Password:", bg="white").grid(
            row=1, column=0, sticky="w", padx=10, pady=2
        )
        toolbox_pass_var = tk.StringVar(value=self.accounts["toolbox"]["password"])
        tk.Entry(dialog, textvariable=toolbox_pass_var, width=35, show="*").grid(
            row=1, column=1, padx=10, pady=2
        )

        tk.Label(dialog, text="Cada Email:", bg="white").grid(
            row=2, column=0, sticky="w", padx=10, pady=(10, 2)
        )
        cada_email_var = tk.StringVar(value=self.accounts["cada"]["email"])
        tk.Entry(dialog, textvariable=cada_email_var, width=35).grid(
            row=2, column=1, padx=10, pady=(10, 2)
        )

        tk.Label(dialog, text="Cada Password:", bg="white").grid(
            row=3, column=0, sticky="w", padx=10, pady=2
        )
        cada_pass_var = tk.StringVar(value=self.accounts["cada"]["password"])
        tk.Entry(dialog, textvariable=cada_pass_var, width=35, show="*").grid(
            row=3, column=1, padx=10, pady=2
        )

        def on_save() -> None:
            self.accounts["toolbox"]["email"] = toolbox_email_var.get().strip()
            self.accounts["toolbox"]["password"] = toolbox_pass_var.get().strip()
            self.accounts["cada"]["email"] = cada_email_var.get().strip()
            self.accounts["cada"]["password"] = cada_pass_var.get().strip()
            try:
                save_accounts(self.accounts, self.accounts_path)
            except IOError as exc:
                log_message(f"[Error] Failed to save accounts:\n{exc}")
                return

            self.refresh_account_labels()
            dialog.destroy()

        save_btn = ttk.Button(dialog, text="Save", command=on_save)
        save_btn.grid(row=4, column=0, columnspan=2, pady=15)

        dialog.grab_set()
        dialog.transient(self)

    # ------------------------------------------------------------------ callbacks
    def on_batch_start(self) -> None:
        # TODO: Hook up Selenium automation for toolbox.com using stored credentials.
        print("Batch Start Tool clicked")
        if not self.tasks:
            log_message(
                "[Task Automation] No tasks are currently loaded from Toolbox.\n\n"
                "Click 'Refresh Tasks' first. If that fails, check:\n"
                " - Toolbox login in the browser\n"
                " - VPN connection\n"
                " - Config.json paths\n"
            )
            return
        self.show_tasks_only()

    def on_cada_rules(self) -> None:
        # TODO: Hook up Cada login flow using stored credentials.
        print("Cada Rules clicked")

    def on_task_clicked(self, task_name: str) -> None:
        summary = next((s for s in self.task_summaries if s.title == task_name), None)
        if not summary:
            log_message(f"[Task Automation] Could not find task: {task_name}")
            return

        self.set_processing(True)

        def worker() -> None:
            driver = None
            try:
                driver = self._prepare_toolbox_driver()
                details = get_task_details(driver, summary.title)
                task_details = TaskDetails(
                    batch_name=summary.title,
                    cm_number=details.get("cm"),
                    sm_number=details.get("sm"),
                    open_cm_date=details.get("open_cm_date"),
                    migration_mode=None,
                    shared_folder=details.get("public_folder"),
                    engineer_name=None,
                )

                result = run_task_automation(task_details, str(self.output_root))

                def on_done() -> None:
                    self.set_processing(False)
                    log_message("[Task Automation] Task completed successfully and email draft created.")
                    print("Task automation result:", result)

                self.after(0, on_done)
            except Exception as exc:
                self.after(0, lambda e=exc: self.on_error(e))
            finally:
                if driver:
                    driver.quit()

        run_in_thread(worker)

    def on_back(self) -> None:
        """Return the tasks view to read-only mode."""
        self.show_default_layout()

    def on_error(self, exc: Exception) -> None:
        """Display errors from background operations."""
        import traceback

        self.set_processing(False)
        print("ERROR:", exc)
        traceback.print_exc()
        log_message(f"[Task Automation] An error occurred:\n{exc}")

    def refresh_tasks_async(self) -> None:
        """Fetch tasks from Toolbox without blocking the UI."""
        self.set_processing(True)

        def worker() -> None:
            driver = None
            try:
                driver = self._prepare_toolbox_driver()
                tasks = get_today_tasks(driver)
                def on_done() -> None:
                    self.tasks = tasks
                    self.task_summaries = [TaskSummary(title=t, batch_url="") for t in tasks]
                    self.update_tasks(self.tasks, clickable=False)
                    self.set_processing(False)
                self.after(0, on_done)
            except Exception as exc:
                self.after(0, lambda e=exc: self.on_error(e))
            finally:
                if driver:
                    driver.quit()

        run_in_thread(worker)


def run_app(accounts_path: str | Path | None = None, tasks: Sequence[str] | None = None) -> None:
    """Start the RE-IP Tkinter application."""
    cfg = load_config()
    if not cfg or not cfg.get("paths", {}).get("browser_path"):
        cfg = run_setup_wizard()
    if cfg is None:
        return

    # Ensure chromedriver is installed and update config accordingly.
    try:
        browser_path = cfg["paths"]["browser_path"]
        chromedriver_path = cfg["paths"].get("chromedriver_path", "") or cfg["paths"].get("driver_path", "")
        chromedriver_path = ensure_chromedriver(browser_path, chromedriver_path)
        cfg["paths"]["chromedriver_path"] = chromedriver_path
        cfg["paths"]["driver_path"] = chromedriver_path
        save_config(cfg)
    except Exception as exc:
        log_message(f"[Setup] Failed to prepare ChromeDriver:\n{exc}")
        return

    app = ReIpToolApp(accounts_path=accounts_path, tasks=tasks, config=cfg)
    app.mainloop()


if __name__ == "__main__":
    run_app()
