"""Browser utilities for Selenium interactions using a single Chromium-based browser (Chrome or Brave)."""

from __future__ import annotations

import os
import json
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from core.chromedriver_installer import ensure_chromedriver
from core.utils.ui import log_message
from core.setup_wizard import save_config


def find_brave_executable() -> str | None:
    """Attempt to locate Brave browser in common installation paths."""
    possible_locations = [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"C:\Users\%USERNAME%\AppData\Local\BraveSoftware\Brave-Browser\Application\brave.exe",
    ]
    for path in possible_locations:
        expanded = os.path.expandvars(path)
        if os.path.isfile(expanded):
            return expanded
    return None


def _load_paths_from_config() -> dict:
    cfg_path = Path(__file__).resolve().parents[2] / "config.json"
    if not cfg_path.exists():
        raise FileNotFoundError(f"Missing config.json at: {cfg_path}")
    with cfg_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def create_headless_driver() -> "webdriver.Chrome":
    """
    Create and return a headless Chromium WebDriver using either Chrome or Brave.
    Browser path is read from config.json (paths.browser_path); ChromeDriver must match the browser version.
    """
    cfg = _load_paths_from_config()
    debug_flag = cfg.get("debug", False)
    headless = cfg.get("headless", True)
    browser_path = cfg.get("paths", {}).get("browser_path")
    chromedriver_path = cfg.get("paths", {}).get("chromedriver_path") or cfg.get("paths", {}).get("driver_path")

    if not browser_path or not os.path.isfile(browser_path) or not browser_path.lower().endswith(".exe"):
        auto_path = find_brave_executable()
        if auto_path:
            browser_path = auto_path
            log_message(f"[Browser] Auto-detected Brave: {browser_path}")
            cfg.setdefault("paths", {})["browser_path"] = browser_path
            save_config(cfg)
        else:
            log_message(
                "[Browser Not Found] Could not find brave.exe.\n"
                "Please set browser_path in config.json manually.\n"
                "Expected location:\n"
                "C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe"
            )
            raise FileNotFoundError("Brave browser executable not found.")

    log_message("Ensuring matching ChromeDriver…")
    chromedriver_path = ensure_chromedriver(browser_path, chromedriver_path)
    log_message(f"ChromeDriver ready at {chromedriver_path}")

    options = Options()
    options.binary_location = str(browser_path)
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--remote-allow-origins=*")
    options.add_argument("--disable-features=BraveAdblock,BraveShields")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,720")

    log_message("Launching Brave…")
    try:
        service = Service(executable_path=str(chromedriver_path))
        driver = webdriver.Chrome(service=service, options=options)
    except Exception as e:
        log_message(f"[Browser Error] Failed to launch Brave with ChromeDriver:\n{e}")
        raise
    log_message("Brave launched successfully.")
    if debug_flag:
        log_message(f"Driver path: {chromedriver_path}")
        log_message(f"Browser exe: {browser_path}")
    return driver
