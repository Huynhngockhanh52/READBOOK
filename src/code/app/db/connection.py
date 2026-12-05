"""Opening the SQLite database and applying schema migrations (tracked with PRAGMA user_version)."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_DIR = Path(__file__).resolve().parent

# Each entry upgrades the database by one version. Append new migrations; never edit old ones.
MIGRATIONS: list[str] = [
    (SCHEMA_DIR / "schema.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_002.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_003.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_004.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_005.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_006.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_007.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_008.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_009.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_010.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrate_011.sql").read_text(encoding="utf-8"),
]


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    migrate(con)
    return con


def migrate(con: sqlite3.Connection) -> None:
    version = con.execute("PRAGMA user_version").fetchone()[0]
    for number, script in enumerate(MIGRATIONS[version:], start=version + 1):
        con.executescript(f"BEGIN;\n{script}\nPRAGMA user_version = {number};\nCOMMIT;")


@contextmanager
def transaction(con: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Commit on success, roll back on any error."""
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
