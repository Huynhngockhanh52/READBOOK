"""Which topic folder each book came from, replayed from the move log written during the cleanup."""
from __future__ import annotations

import csv
from pathlib import Path, PureWindowsPath

LOG_GLOB = "_log_di_chuyen_*.csv"
OLD_BOOKS_DIR = "BOOKS"     # the flat folder was later renamed to 'sources'


def load_origins(logs_dir: Path, root_dir: Path) -> dict[str, str]:
    """{file name in sources (lower case): old folder relative to the root, '' for the root itself}."""
    logs = sorted(logs_dir.glob(LOG_GLOB)) if logs_dir.is_dir() else []
    if not logs:
        return {}
    origin: dict[str, str] = {}
    with logs[0].open(encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if len(row) < 3 or row[0] == "loai":
                continue
            old, new = row[1].lower(), row[2].lower()
            # some files were moved into BOOKS\quaylai by hand before being restored
            first = origin.pop(old, None) or origin.pop(old.replace("\\quaylai\\", "\\"), None) or row[1]
            origin[new] = first

    books_prefix = str(PureWindowsPath(root_dir) / OLD_BOOKS_DIR).lower() + "\\"
    result = {}
    for path, first in origin.items():
        if path.startswith(books_prefix):
            folder = PureWindowsPath(first).parent
            try:
                rel = str(folder.relative_to(PureWindowsPath(root_dir)))
            except ValueError:
                rel = str(folder)
            result[path[len(books_prefix):]] = "" if rel == "." else rel
    return result
