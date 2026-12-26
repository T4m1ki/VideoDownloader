from pathlib import Path

from PyQt6.QtGui import QIcon


ICON_DIR = Path(__file__).parent / "icons"

def icon(name: str) -> QIcon:

    return QIcon(str(ICON_DIR / name))