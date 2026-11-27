"""Queries on the field tree (lĩnh vực)."""
from __future__ import annotations

import sqlite3

SEP = "/"


def list_all(con: sqlite3.Connection) -> list[sqlite3.Row]:
    return con.execute("SELECT id, name, parent_id, depth, grp FROM fields ORDER BY sort, id").fetchall()


def paths(con: sqlite3.Connection) -> dict[int, str]:
    """{field_id: 'Level 1/Level 2/Level 3'}."""
    rows = {r["id"]: r for r in list_all(con)}

    def path_of(fid: int) -> str:
        parts = []
        while fid is not None:
            parts.append(rows[fid]["name"])
            fid = rows[fid]["parent_id"]
        return SEP.join(reversed(parts))

    return {fid: path_of(fid) for fid in rows}


def id_by_path(con: sqlite3.Connection) -> dict[str, int]:
    """{'level 1/level 2' (lower case): field_id}."""
    return {p.lower(): fid for fid, p in paths(con).items()}


def find_child(con: sqlite3.Connection, name: str, parent_id: int | None) -> int | None:
    row = con.execute("SELECT id FROM fields WHERE name = ? AND parent_id IS ?", (name, parent_id)).fetchone()
    return row["id"] if row else None


def create(con: sqlite3.Connection, name: str, parent_id: int | None, sort: int = 0) -> int:
    depth = 1
    if parent_id is not None:
        depth = con.execute("SELECT depth FROM fields WHERE id = ?", (parent_id,)).fetchone()["depth"] + 1
    return con.execute("INSERT INTO fields (name, parent_id, depth, sort) VALUES (?, ?, ?, ?)",
                       (name, parent_id, depth, sort)).lastrowid


def existing_ids(con: sqlite3.Connection, ids: list[int]) -> set[int]:
    if not ids:
        return set()
    marks = ",".join("?" * len(ids))
    return {r["id"] for r in con.execute(f"SELECT id FROM fields WHERE id IN ({marks})", ids)}


def place(con: sqlite3.Connection, field_id: int, sort: int, group: str | None) -> None:
    """Order in the tree and, for a top-level field, its tab group (both follow taxonomy.txt)."""
    con.execute("UPDATE fields SET sort = ?, grp = ? WHERE id = ?", (sort, group, field_id))


def delete_ids(con: sqlite3.Connection, ids: list[int]) -> None:
    """Delete fields; their sub-fields, book links and learning-path rows go with them (ON DELETE CASCADE)."""
    con.executemany("DELETE FROM fields WHERE id = ?", [(i,) for i in ids])
