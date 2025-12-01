from pathlib import Path
import json

from reiptool.accounts import DEFAULT_ACCOUNTS, load_accounts, save_accounts


def test_load_accounts_when_missing(tmp_path: Path):
    path = tmp_path / "accounts.json"
    accounts = load_accounts(path)

    assert accounts == DEFAULT_ACCOUNTS
    assert accounts is not DEFAULT_ACCOUNTS  # ensure we got a copy


def test_save_and_reload_accounts(tmp_path: Path):
    path = tmp_path / "accounts.json"
    sample = {
        "toolbox": {"email": "tool@example.com", "password": "secret"},
        "cada": {"email": "cada@example.com", "password": "other"},
    }

    save_accounts(sample, path)
    round_trip = load_accounts(path)

    assert round_trip == sample
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written == sample
