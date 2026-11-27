"""Queries on the learning paths the admin builds by hand (custom_paths, custom_path_books, custom_path_links)."""
from __future__ import annotations

import sqlite3


def listPaths(con: sqlite3.Connection) -> list[sqlite3.Row]:
    return con.execute("SELECT * FROM custom_paths ORDER BY title COLLATE NOCASE, id").fetchall()


def getPath(con: sqlite3.Connection, path_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM custom_paths WHERE id = ?", (path_id,)).fetchone()


def findBySlug(con: sqlite3.Connection, slug: str) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM custom_paths WHERE slug = ?", (slug,)).fetchone()


def createPath(con: sqlite3.Connection, slug: str, title: str, note: str | None) -> int:
    return con.execute("INSERT INTO custom_paths (slug, title, note, updated_at) VALUES (?, ?, ?, datetime('now', 'localtime'))",
                       (slug, title, note)).lastrowid


def updatePath(con: sqlite3.Connection, path_id: int, title: str, note: str | None) -> None:
    con.execute("UPDATE custom_paths SET title = ?, note = ?, updated_at = datetime('now', 'localtime') WHERE id = ?",
                (title, note, path_id))


def setColumns(con: sqlite3.Connection, path_id: int, text: str | None) -> None:
    con.execute("UPDATE custom_paths SET columns = ? WHERE id = ?", (text or None, path_id))


def setHash(con: sqlite3.Connection, path_id: int, md_hash: str) -> None:
    con.execute("UPDATE custom_paths SET md_hash = ? WHERE id = ?", (md_hash, path_id))


def deletePath(con: sqlite3.Connection, path_id: int) -> None:
    con.execute("DELETE FROM custom_paths WHERE id = ?", (path_id,))


def bookIds(con: sqlite3.Connection, path_id: int) -> list[int]:
    return [r["book_id"] for r in con.execute(
        "SELECT book_id FROM custom_path_books WHERE path_id = ? ORDER BY sort, rowid", (path_id,))]


def bookSteps(con: sqlite3.Connection, path_id: int) -> dict[int, int]:
    """{book id: step} for the books not in the first step of their level."""
    return {r["book_id"]: r["step"] for r in con.execute(
        "SELECT book_id, step FROM custom_path_books WHERE path_id = ? AND step > 0", (path_id,))}


def links(con: sqlite3.Connection, path_id: int) -> list[sqlite3.Row]:
    return con.execute("SELECT id, path_id, from_id, to_id, note FROM custom_path_links WHERE path_id = ? ORDER BY id",
                       (path_id,)).fetchall()


def getLink(con: sqlite3.Connection, link_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM custom_path_links WHERE id = ?", (link_id,)).fetchone()


def setBooks(con: sqlite3.Connection, path_id: int, book_ids: list[int], steps: dict[int, int] | None = None) -> None:
    steps = steps or {}
    con.execute("DELETE FROM custom_path_books WHERE path_id = ?", (path_id,))
    con.executemany("INSERT INTO custom_path_books (path_id, book_id, sort, step) VALUES (?, ?, ?, ?)",
                    [(path_id, b, i, max(0, int(steps.get(b, 0)))) for i, b in enumerate(dict.fromkeys(book_ids))])


def addBook(con: sqlite3.Connection, path_id: int, book_id: int) -> None:
    sort = con.execute("SELECT COALESCE(MAX(sort), -1) + 1 FROM custom_path_books WHERE path_id = ?", (path_id,)).fetchone()[0]
    con.execute("INSERT OR IGNORE INTO custom_path_books (path_id, book_id, sort) VALUES (?, ?, ?)", (path_id, book_id, sort))


def removeBook(con: sqlite3.Connection, path_id: int, book_id: int) -> None:
    """Take a book out of the path, with every arrow that touches it."""
    con.execute("DELETE FROM custom_path_books WHERE path_id = ? AND book_id = ?", (path_id, book_id))
    con.execute("DELETE FROM custom_path_links WHERE path_id = ? AND (from_id = ? OR to_id = ?)", (path_id, book_id, book_id))


def replaceLinks(con: sqlite3.Connection, path_id: int, edges: list[tuple[int, int, str | None]]) -> None:
    con.execute("DELETE FROM custom_path_links WHERE path_id = ?", (path_id,))
    con.executemany("INSERT OR IGNORE INTO custom_path_links (path_id, from_id, to_id, note) VALUES (?, ?, ?, ?)",
                    [(path_id, a, b, n) for a, b, n in edges])


def addLink(con: sqlite3.Connection, path_id: int, from_id: int, to_id: int, note: str | None) -> None:
    con.execute("INSERT OR IGNORE INTO custom_path_links (path_id, from_id, to_id, note) VALUES (?, ?, ?, ?)",
                (path_id, from_id, to_id, note))


def dropLink(con: sqlite3.Connection, link_id: int) -> None:
    con.execute("DELETE FROM custom_path_links WHERE id = ?", (link_id,))
