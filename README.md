# RE-IP Tool

Tkinter-based desktop utility for managing RE-IP tasks and storing login credentials for toolbox and Cada.

## Layout
- `pyproject.toml` - project metadata
- `requirements.txt` - runtime/dev dependencies
- `run.py` - launch the GUI (adds `src/` to PYTHONPATH if needed)
- `src/reiptool/` - app code (accounts helpers, Tk UI)
- `tests/` - pytest suite (keeps `src/` on the path)

## Quick start
```bash
python -m venv .venv
source .venv/bin/activate  # .venv\Scripts\activate on Windows
pip install -U pip
pip install -r requirements.txt
python run.py
```

Run tests:
```bash
pytest -q
```
