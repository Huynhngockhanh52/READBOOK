"""Queries on books, their files, fields and tags."""
from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from typing import Any

EDITABLE_COLUMNS = {"status", "note", "summary", "learn", "meta_by", "cover", "origin", "toc", "level", "meta_hash", "reviewed", "pub", "pub_info"}


# ---------- books ----------

def find_by_stem(con: sqlite3.Connection, stem: str) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM books WHERE stem = ?", (stem,)).fetchone()


def get(con: sqlite3.Connection, book_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()


def create(con: sqlite3.Connection, stem: str, title: str, year: int | None,
           marker: str | None, origin: str | None) -> int:
    return con.execute("INSERT INTO books (stem, title, year, marker, origin) VALUES (?, ?, ?, ?, ?)",
                       (stem, title, year, marker, origin)).lastrowid


def update(con: sqlite3.Connection, book_id: int, **values: Any) -> None:
    unknown = set(values) - EDITABLE_COLUMNS
    if unknown:
        raise ValueError(f"not editable: {unknown}")
    if not values:
        return
    sets = ", ".join(f"{k} = ?" for k in values)
    con.execute(f"UPDATE books SET {sets}, updated_at = datetime('now', 'localtime') WHERE id = ?",
                (*values.values(), book_id))


def refresh_missing(con: sqlite3.Connection) -> None:
    con.execute("UPDATE books SET missing = CASE WHEN id IN (SELECT book_id FROM files) THEN 0 ELSE 1 END")


def active_covers(con: sqlite3.Connection) -> list[sqlite3.Row]:
    """(id, cover) of every book that still has a file."""
    return con.execute("SELECT id, cover FROM books WHERE missing = 0").fetchall()


def needToc(con: sqlite3.Connection) -> list[sqlite3.Row]:
    """Books still on disk whose table of contents was never read."""
    return con.execute("SELECT id FROM books WHERE missing = 0 AND toc IS NULL").fetchall()


def without_fields(con: sqlite3.Connection) -> list[sqlite3.Row]:
    return con.execute("SELECT id, title, origin FROM books "
                       "WHERE id NOT IN (SELECT book_id FROM book_fields)").fetchall()


# ---------- files ----------

def all_files(con: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    return {r["filename"].lower(): r for r in con.execute("SELECT * FROM files")}


def files_of(con: sqlite3.Connection, book_id: int) -> list[sqlite3.Row]:
    return con.execute("SELECT * FROM files WHERE book_id = ? ORDER BY format DESC", (book_id,)).fetchall()


def add_file(con: sqlite3.Connection, book_id: int, filename: str, fmt: str, size: int,
             pages: int | None, has_text: bool | None) -> None:
    con.execute("INSERT INTO files (book_id, filename, format, size, pages, has_text) VALUES (?, ?, ?, ?, ?, ?)",
                (book_id, filename, fmt, size, pages, None if has_text is None else int(has_text)))


def delete_file(con: sqlite3.Connection, file_id: int) -> None:
    con.execute("DELETE FROM files WHERE id = ?", (file_id,))


def setPages(con: sqlite3.Connection, file_id: int, pages: int | None) -> None:
    con.execute("UPDATE files SET pages = ? WHERE id = ?", (pages, file_id))


# ---------- fields & tags ----------

def set_fields(con: sqlite3.Connection, book_id: int, field_ids: list[int], auto: bool) -> None:
    con.execute("DELETE FROM book_fields WHERE book_id = ?", (book_id,))
    con.executemany("INSERT INTO book_fields (book_id, field_id) VALUES (?, ?)",
                    [(book_id, f) for f in dict.fromkeys(field_ids)])
    con.execute("UPDATE books SET fields_auto = ? WHERE id = ?", (int(auto), book_id))


def set_marks(con: sqlite3.Connection, book_id: int, marks: list[str]) -> None:
    con.execute("DELETE FROM book_marks WHERE book_id = ?", (book_id,))
    con.executemany("INSERT OR IGNORE INTO book_marks (book_id, mark) VALUES (?, ?)", [(book_id, m) for m in marks])


def set_tags(con: sqlite3.Connection, book_id: int, names: list[str]) -> None:
    con.execute("DELETE FROM book_tags WHERE book_id = ?", (book_id,))
    for name in dict.fromkeys(n.strip() for n in names if n and n.strip()):
        con.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
        tag_id = con.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()["id"]
        con.execute("INSERT OR IGNORE INTO book_tags (book_id, tag_id) VALUES (?, ?)", (book_id, tag_id))
    con.execute("DELETE FROM tags WHERE id NOT IN (SELECT tag_id FROM book_tags)")


# ---------- read models for the API ----------

def _assemble(con: sqlite3.Connection, books: list[sqlite3.Row], with_toc: bool = False) -> list[dict]:
    if not books:
        return []
    ids = [b["id"] for b in books]
    marks = ",".join("?" * len(ids))
    files, fields, tags, flags = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for f in con.execute(f"SELECT * FROM files WHERE book_id IN ({marks}) ORDER BY format DESC", ids):
        files[f["book_id"]].append({k: f[k] for k in ("format", "filename", "size", "pages", "has_text")})
    for r in con.execute(f"SELECT book_id, field_id FROM book_fields WHERE book_id IN ({marks}) ORDER BY rowid", ids):
        fields[r["book_id"]].append(r["field_id"])
    for r in con.execute(f"SELECT bt.book_id, t.name FROM book_tags bt JOIN tags t ON t.id = bt.tag_id "
                         f"WHERE bt.book_id IN ({marks}) ORDER BY t.name", ids):
        tags[r["book_id"]].append(r["name"])
    for r in con.execute(f"SELECT book_id, mark FROM book_marks WHERE book_id IN ({marks}) ORDER BY mark", ids):
        flags[r["book_id"]].append(r["mark"])
    return [{
        **{k: b[k] for k in ("id", "stem", "title", "year", "marker", "summary", "learn", "meta_by",
                             "status", "note", "origin", "cover", "added_at", "level")},
        "toc": json.loads(b["toc"]) if with_toc and b["toc"] else ([] if with_toc else None),
        "fields_auto": bool(b["fields_auto"]),
        "reviewed": bool(b["reviewed"]),
        "files": files[b["id"]],
        "field_ids": fields[b["id"]],
        "tags": tags[b["id"]],
        "marks": flags[b["id"]],
        "pub": b["pub"] if "pub" in b.keys() else None,
        "pub_info": json.loads(b["pub_info"]) if "pub_info" in b.keys() and b["pub_info"] else None,
    } for b in books]


def list_for_api(con: sqlite3.Connection) -> list[dict]:
    return _assemble(con, con.execute("SELECT * FROM books WHERE missing = 0 ORDER BY title COLLATE NOCASE").fetchall())


def get_for_api(con: sqlite3.Connection, book_id: int) -> dict | None:
    rows = _assemble(con, con.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchall(), with_toc=True)
    return rows[0] if rows else None
