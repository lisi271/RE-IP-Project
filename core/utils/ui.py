"""UI helpers for thread-safe logging to the GUI console."""

from __future__ import annotations

log_subscribers: list = []


def register_log_callback(cb):
    """Register callback from GUI to receive log messages."""
    log_subscribers.append(cb)


def log_message(msg: str):
    """Send log message to all listeners."""
    print(msg)
    for cb in log_subscribers:
        try:
            cb(msg)
        except Exception:
            pass


def safe_popup(title, msg):
    log_message(f"[{title}] {msg}")
