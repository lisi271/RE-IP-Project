"""Helpers to detect browser version and fetch matching ChromeDriver on Windows."""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen, urlretrieve
from core.utils.ui import log_message


def _find_brave_exe() -> Path | None:
    candidates = [
        Path(r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"),
        Path(r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _get_file_version(exe_path: str) -> str:
    """Read file version without launching the browser."""
    if not os.path.isfile(exe_path):
        raise FileNotFoundError(f"Browser path is not a valid file: {exe_path}")
    if not exe_path.lower().endswith(".exe"):
        log_message(
            "[Invalid Browser Path] The configured browser_path is a folder, not brave.exe.\n"
            "Please correct it in config.json."
        )
        raise ValueError(f"Browser path must point to brave.exe, not a shortcut or directory: {exe_path}")

    try:
        import win32api  # type: ignore

        try:
            info = win32api.GetFileVersionInfo(exe_path, "\\")
        except Exception:
            raise RuntimeError(
                "Could not read version info from Brave executable. "
                "Ensure browser_path in config.json points to: "
                "C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe"
            )
        ms = info["FileVersionMS"]
        ls = info["FileVersionLS"]
        version = f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"
        return version
    except Exception as e:
        log_message("[Scraper Error] Could not read Brave version\n\n" + str(e))
        raise


def get_browser_version(browser_path: str | None) -> str:
    """
    Return the browser version (Brave via file version).
    No subprocess execution of the browser binary.
    """
    if not browser_path:
        brave = _find_brave_exe()
        if not brave:
            raise FileNotFoundError("Browser path not provided and Brave not found in default locations.")
        browser_path = str(brave)
    return _get_file_version(browser_path)


def _latest_driver_version_for_major(major: str) -> str:
    url = "https://googlechromelabs.github.io/chrome-for-testing/known-good-versions.json"
    try:
        with urlopen(url) as resp:
            data = json.load(resp)
    except Exception as e:
        log_message("[Scraper Error] Could not retrieve ChromeDriver versions\n\n" + str(e))
        raise

    versions = data.get("versions", [])
    matches = [v["version"] for v in versions if v.get("version", "").startswith(f"{major}.")]
    if not matches:
        log_message(f"[Scraper Error] Could not find matching ChromeDriver for version {major}")
        raise RuntimeError(f"No matching ChromeDriver for major {major}")
    # pick the latest matching version
    return matches[-1]


def download_chromedriver(version: str, target_folder: str | Path) -> Path:
    """Download and extract ChromeDriver for the given version into target_folder."""
    target_folder = Path(target_folder)
    target_folder.mkdir(parents=True, exist_ok=True)

    url = f"https://edgedl.me.gvt1.com/edgedl/chrome/chrome-for-testing/{version}/win64/chromedriver-win64.zip"
    log_message(f"[DRIVER] Downloading ChromeDriver {version} from {url}")

    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = Path(tmpdir) / "chromedriver.zip"
        try:
            urlretrieve(url, zip_path)
        except Exception as e:
            log_message("[Scraper Error] ChromeDriver download failed\n\n" + str(e))
            raise

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                members = [m for m in zf.namelist() if m.endswith("chromedriver.exe")]
                if not members:
                    raise FileNotFoundError("chromedriver.exe not found in archive.")
                zf.extract(members[0], tmpdir)
                extracted = Path(tmpdir) / members[0]
                dest = target_folder / "chromedriver.exe"
                shutil.copy2(extracted, dest)
                log_message(f"[DRIVER] Downloaded and extracted ChromeDriver to: {dest}")
                return dest
        except Exception as e:
            log_message("[Scraper Error] ChromeDriver unzip failed\n\n" + str(e))
            raise


def ensure_chromedriver(browser_path: str | None, chromedriver_path: str | None) -> str:
    """
    Ensure a matching ChromeDriver is present for the given browser executable.
    Uses file version (no subprocess) and downloads/replaces driver if needed.
    """
    if browser_path:
        browser_path = os.path.normpath(browser_path)
        if not os.path.exists(browser_path):
            raise FileNotFoundError(f"Browser not found at: {browser_path}")

    needed_version = get_browser_version(browser_path)
    major = needed_version.split(".")[0]
    driver_version = _latest_driver_version_for_major(major)

    target = (
        Path(chromedriver_path)
        if chromedriver_path
        else Path(__file__).resolve().parent / "drivers" / "chromedriver.exe"
    )
    target.parent.mkdir(parents=True, exist_ok=True)

    needs_download = True
    if target.exists():
        try:
            with os.popen(f"\"{target}\" --version") as proc:
                out = proc.read().strip()
            m = re.search(r"(\d+\.\d+\.\d+\.\d+)", out)
            current_version = m.group(1) if m else None
            if current_version and current_version.split(".")[0] == major:
                needs_download = False
        except Exception:
            needs_download = True

    if needs_download:
        download_chromedriver(driver_version, target.parent)

    log_message(f"[DRIVER] Installed ChromeDriver: {target}")
    log_message("[ChromeDriver] ChromeDriver installation completed")
    return str(target)
