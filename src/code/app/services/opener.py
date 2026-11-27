"""Opening a book in the default reader of the computer."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def open_with_default_app(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - local file chosen from the database, not from user input
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
