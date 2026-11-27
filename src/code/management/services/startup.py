"""What runs every time the app starts (and on 'Quét lại'): fields, files, covers, first guesses,
summaries and learning paths written as Markdown files."""
from __future__ import annotations

import sqlite3
from typing import Callable

from app.config import Settings
from management.services import classifier, paths, scanner, summary, taxonomy, toc, workspace


def prepare(con: sqlite3.Connection, settings: Settings, log: Callable[[str], None] = lambda _: None) -> dict:
    new_fields = taxonomy.seed(con, settings.taxonomy_file)
    if new_fields:
        log(f"Thêm {new_fields} lĩnh vực từ taxonomy.txt")
    report = scanner.sync(con, settings, log)
    guessed = classifier.classify_unassigned(con)
    if guessed:
        log(f"Gợi ý lĩnh vực tự động cho {guessed} cuốn")
    toc.fillToc(con, settings, log)
    imported = summary.importAll(con, settings, log)["imported"]
    path_files = paths.importPaths(con, settings, log)
    workspace.importAll(con, settings, log)
    return {**report.as_dict(), "new_fields": new_fields, "guessed": guessed, "summaries": imported,
            "paths": path_files}
