# Storage Audit + Cleanup Planner

Local-first Windows 11 + Synology SMB storage audit dashboard.

## Milestone 1 (current)
- FastAPI app scaffold with dashboard skeleton.
- Static HTML/CSS/JS UI placeholders for required pages.
- Health endpoint for runtime verification.
- Default JSON config scaffold.

## Requirements
- Python 3.11+

## Setup (venv)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[dev]
```

## Run

### Standard mode (FastAPI + Uvicorn, when dependencies are installed)
```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Offline fallback mode (no external dependencies)
```powershell
python -m app.main
```

Open http://127.0.0.1:8000

## Checks
```powershell
pytest
```
