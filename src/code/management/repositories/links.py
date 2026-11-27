"""Queries on learning-path arrows (book_links) and who owns each branch's path (path_branches)."""
from __future__ import annotations

import sqlite3


def listLinks(con: sqlite3.Connection) -> list[dict]:
    rows = con.execute("SELECT id, field_id, from_id, to_id, note FROM book_links ORDER BY field_id, id")
    return [dict(r) for r in rows]


def branchLinks(con: sqlite3.Connection, field_id: int) -> list[sqlite3.Row]:
    return con.execute("SELECT * FROM book_links WHERE field_id = ? ORDER BY id", (field_id,)).fetchall()


def getLink(con: sqlite3.Connection, link_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM book_links WHERE id = ?", (link_id,)).fetchone()


def addLink(con: sqlite3.Connection, field_id: int, from_id: int, to_id: int, note: str | None) -> int:
    return con.execute("INSERT OR IGNORE INTO book_links (field_id, from_id, to_id, note) VALUES (?, ?, ?, ?)",
                       (field_id, from_id, to_id, note)).lastrowid


def dropLink(con: sqlite3.Connection, link_id: int) -> None:
    con.execute("DELETE FROM book_links WHERE id = ?", (link_id,))


def replaceLinks(con: sqlite3.Connection, field_id: int, edges: list[tuple[int, int, str | None]]) -> None:
    con.execute("DELETE FROM book_links WHERE field_id = ?", (field_id,))
    con.executemany("INSERT OR IGNORE INTO book_links (field_id, from_id, to_id, note) VALUES (?, ?, ?, ?)",
                    [(field_id, a, b, n) for a, b, n in edges])


def branchInfo(con: sqlite3.Connection, field_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM path_branches WHERE field_id = ?", (field_id,)).fetchone()


def allBranches(con: sqlite3.Connection) -> dict[int, str]:
    return {r["field_id"]: r["by"] for r in con.execute("SELECT field_id, by FROM path_branches")}


def listLayout(con: sqlite3.Connection) -> list[dict]:
    rows = con.execute("SELECT field_id, book_id, step, sort FROM branch_layout ORDER BY field_id, sort")
    return [dict(r) for r in rows]


def branchLayout(con: sqlite3.Connection, field_id: int) -> list[sqlite3.Row]:
    return con.execute("SELECT book_id, step, sort FROM branch_layout WHERE field_id = ? ORDER BY sort", (field_id,)).fetchall()


def replaceLayout(con: sqlite3.Connection, field_id: int, items: list[tuple[int, int]]) -> None:
    """items: [(book id, step)] in board order."""
    con.execute("DELETE FROM branch_layout WHERE field_id = ?", (field_id,))
    con.executemany("INSERT OR IGNORE INTO branch_layout (field_id, book_id, step, sort) VALUES (?, ?, ?, ?)",
                    [(field_id, b, max(0, int(s)), i) for i, (b, s) in enumerate(items)])


def allColumns(con: sqlite3.Connection) -> dict[int, str]:
    return {r["field_id"]: r["columns"] for r in con.execute("SELECT field_id, columns FROM path_branches WHERE columns IS NOT NULL")}


def setBranchColumns(con: sqlite3.Connection, field_id: int, text: str | None) -> None:
    """Columns of a branch's lanes; creates the branch row when the branch had no path yet."""
    con.execute("INSERT INTO path_branches (field_id, by, columns) VALUES (?, 'ban', ?) "
                "ON CONFLICT(field_id) DO UPDATE SET columns = excluded.columns", (field_id, text or None))


def markBranch(con: sqlite3.Connection, field_id: int, by: str, md_hash: str | None) -> None:
    con.execute("INSERT INTO path_branches (field_id, by, md_hash, updated_at) VALUES (?, ?, ?, datetime('now', 'localtime')) "
                "ON CONFLICT(field_id) DO UPDATE SET by = excluded.by, md_hash = excluded.md_hash, updated_at = excluded.updated_at",
                (field_id, by, md_hash))
