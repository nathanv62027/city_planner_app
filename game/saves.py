"""Save files (spec.md: SAVE AND PAUSE MENU).

Phase 1 only needs to know whether any save exists, so the title screen can
enable or grey out Continue and Load. Saving and loading come in Phase 5.
"""

from pathlib import Path

# saves/ sits next to app.py, whatever folder the app is started from.
SAVES_DIR = Path(__file__).resolve().parent.parent / "saves"

SETTINGS_FILE = "settings.json"


def has_any_save(saves_dir=SAVES_DIR):
    """True if the saves folder holds at least one game save."""
    folder = Path(saves_dir)
    if not folder.is_dir():
        return False
    return any(
        p.is_file() and p.suffix == ".json" and p.name != SETTINGS_FILE
        for p in folder.iterdir()
    )
