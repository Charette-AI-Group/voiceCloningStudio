# Voice Cloning Studio

Voice Cloning Studio desktop app (PySide6)

## One-time setup

```powershell
cd W:\projects\26VCS
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Daily workflow

```powershell
cd W:\projects\26VCS
.\.venv\Scripts\Activate.ps1
voice-cloning-studio
```

Or without the script entry point:

```powershell
python -m voiceCloningStudio.main
```

Or just double-click **`runApp.cmd`** in the project folder (needs the one-time setup done first).

## Tests and lint

```powershell
pytest
ruff check src tests
```

## Structure

| Layer | Folder | Purpose |
|-------|--------|---------|
| Entry | `src/voiceCloningStudio/main.py` | Start `QApplication`, show main window |
| Config | `src/voiceCloningStudio/appConfig.py` | Paths, defaults, app metadata |
| UI | `src/voiceCloningStudio/ui/` | Widgets and dialogs only |
| Services | `src/voiceCloningStudio/services/` | Business logic (no Qt widgets) |
| Models | `src/voiceCloningStudio/models/` | Plain Python data types |

See `AGENTS.md` for architecture and naming conventions (for you and AI agents).

---
*Created from the Qt App Template.*
