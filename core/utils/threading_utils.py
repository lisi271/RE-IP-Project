"""Threading helpers."""

from __future__ import annotations

import threading
from typing import Any, Callable


def run_in_thread(func: Callable[..., Any], *args: Any, **kwargs: Any) -> threading.Thread:
    """Run the provided callable in a daemon thread and return the thread."""
    thread = threading.Thread(target=func, args=args, kwargs=kwargs, daemon=True)
    thread.start()
    return thread
