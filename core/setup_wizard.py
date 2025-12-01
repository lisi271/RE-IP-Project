"""First-run setup wizard for configuring paths and accounts."""

from __future__ import annotations

import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

from core.utils.ui import log_message


CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"


def load_config() -> dict:
    """Load config.json if present; otherwise return empty dict."""
    if CONFIG_PATH.exists():
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {}
    # Ensure default dashboard URL
    data.setdefault("paths", {})
    data.setdefault("toolbox_dashboard_url", "https://c-toolbox.3cis.net/dashboard")
    return data


def save_config(data: dict) -> None:
    """Persist the configuration to config.json."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class SetupWizard(tk.Tk):
    """Simple Tkinter wizard to capture first-run configuration."""

    def __init__(self) -> None:
        super().__init__()
        self.title("RE-IP Tool - Setup Wizard")
        self.geometry("520x440")
        self.resizable(False, False)

        self.result: dict | None = None

        self.vars = {
            "output_folder": tk.StringVar(),
            "browser_path": tk.StringVar(),
            "excel_template": tk.StringVar(),
            "toolbox_username": tk.StringVar(),
            "toolbox_password": tk.StringVar(),
            "cada_username": tk.StringVar(),
            "cada_password": tk.StringVar(),
        }

        self.build_ui()

    def build_ui(self) -> None:
        pad = {"padx": 12, "pady": 6}
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Folder picker
        self._add_path_row(frame, "Output Folder", "output_folder", True, 0)
        self._add_path_row(frame, "Browser Executable (Chrome or Brave)", "browser_path", False, 1)
        self._add_path_row(frame, "Excel Template Path", "excel_template", False, 2)

        # Accounts
        ttk.Label(frame, text="Toolbox Username").grid(row=4, column=0, sticky="w", **pad)
        ttk.Entry(frame, textvariable=self.vars["toolbox_username"]).grid(row=4, column=1, sticky="ew", **pad)

        ttk.Label(frame, text="Toolbox Password").grid(row=5, column=0, sticky="w", **pad)
        ttk.Entry(frame, textvariable=self.vars["toolbox_password"], show="*").grid(row=5, column=1, sticky="ew", **pad)

        ttk.Label(frame, text="Cada Username").grid(row=6, column=0, sticky="w", **pad)
        ttk.Entry(frame, textvariable=self.vars["cada_username"]).grid(row=6, column=1, sticky="ew", **pad)

        ttk.Label(frame, text="Cada Password").grid(row=7, column=0, sticky="w", **pad)
        ttk.Entry(frame, textvariable=self.vars["cada_password"], show="*").grid(row=7, column=1, sticky="ew", **pad)

        frame.columnconfigure(1, weight=1)

        btn = ttk.Button(frame, text="Save & Continue", command=self.on_save)
        btn.grid(row=8, column=0, columnspan=2, pady=(18, 4))

    def _add_path_row(self, parent: ttk.Frame, label: str, key: str, is_dir: bool, row: int) -> None:
        pad = {"padx": 12, "pady": 6}
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", **pad)
        ttk.Entry(parent, textvariable=self.vars[key]).grid(row=row, column=1, sticky="ew", **pad)

        def pick() -> None:
            if is_dir:
                path = filedialog.askdirectory()
            else:
                path = filedialog.askopenfilename()
            if path:
                self.vars[key].set(path)

        ttk.Button(parent, text="Browse", command=pick).grid(row=row, column=2, sticky="w", padx=6)

    def on_save(self) -> None:
        browser_path = Path(self.vars["browser_path"].get())
        output_folder = Path(self.vars["output_folder"].get())
        excel_template = Path(self.vars["excel_template"].get())

        if not browser_path.exists():
            log_message(f"[Invalid Browser Path] Browser not found at: {browser_path}")
            return
        if browser_path.suffix.lower() != ".exe" or ("brave" not in browser_path.name.lower() and "chrome" not in browser_path.name.lower()):
            log_message(
                "[Invalid Selection] Please select brave.exe located inside the Brave 'Application' folder."
            )
            return

        output_folder.mkdir(parents=True, exist_ok=True)

        data = {
            "paths": {
                "output_folder": str(output_folder),
                "browser_path": str(browser_path),
                "excel_template": str(excel_template),
                "chromedriver_path": "",
                "driver_path": "",
            },
            "accounts": {
                "toolbox": {
                    "username": self.vars["toolbox_username"].get(),
                    "password": self.vars["toolbox_password"].get(),
                },
                "cada": {
                    "username": self.vars["cada_username"].get(),
                    "password": self.vars["cada_password"].get(),
                },
            },
        }

        save_config(data)
        self.result = data
        self.destroy()


def run_setup_wizard() -> dict | None:
    """Launch the setup wizard and return the saved config dict."""
    wizard = SetupWizard()
    wizard.mainloop()
    return wizard.result
