"""Account storage helpers for the RE-IP tool."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Dict, TypedDict

DEFAULT_ACCOUNTS_FILE = Path("accounts.json")


class AccountRecord(TypedDict, total=False):
    email: str
    password: str


Accounts = Dict[str, AccountRecord]

# Default structure used when no accounts file exists.
DEFAULT_ACCOUNTS: Accounts = {
    "toolbox": {"email": "", "password": ""},
    "cada": {"email": "", "password": ""},
}


def _normalize_accounts(data: Accounts | None) -> Accounts:
    """Ensure the accounts mapping contains known keys and strings."""
    normalized: Accounts = deepcopy(DEFAULT_ACCOUNTS)

    if not data:
        return normalized

    for name, creds in data.items():
        if name not in normalized or not isinstance(creds, dict):
            continue
        normalized[name]["email"] = str(creds.get("email", "")).strip()
        normalized[name]["password"] = str(creds.get("password", "")).strip()

    return normalized


def load_accounts(path: str | Path = DEFAULT_ACCOUNTS_FILE) -> Accounts:
    """Load accounts from disk, falling back to defaults on error."""
    path = Path(path)

    if not path.exists():
        return deepcopy(DEFAULT_ACCOUNTS)

    try:
        with path.open("r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as exc:  # pragma: no cover - logged for visibility
        print(f"Failed to load accounts from {path}: {exc}")
        return deepcopy(DEFAULT_ACCOUNTS)

    if not isinstance(raw, dict):
        return deepcopy(DEFAULT_ACCOUNTS)

    return _normalize_accounts(raw)


def save_accounts(accounts: Accounts, path: str | Path = DEFAULT_ACCOUNTS_FILE) -> None:
    """Write accounts to disk in a normalized form."""
    path = Path(path)
    normalized = _normalize_accounts(accounts)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
    except Exception as exc:  # pragma: no cover - re-raise for UI to surface
        raise IOError(f"Failed to write accounts to {path}") from exc
