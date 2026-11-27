"""data/terminology/db/terminology.db: bảng tra, dựng lại được hoàn toàn từ file (không chứa định nghĩa).

terms     một thuật ngữ          key, name, category, level
mentions  một lần xuất hiện      key, book (stem), chapter, page (trang in), pdf (chỉ số trang), source (note | index),
                                 parent, status (chỉ note)
links     một quan hệ            a, b, type (see | sub | co), weight
aliases   một tên gọi khác       alias (normKey), key, name (cách viết)
notebooks một sổ tay đã đọc      book, hash, synced_at
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS terms (
    key TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT,
    level INTEGER
);
CREATE TABLE IF NOT EXISTS mentions (
    key TEXT NOT NULL,
    book TEXT NOT NULL,
    chapter TEXT,
    page INTEGER,                -- printed page
    pdf INTEGER,                 -- page index in the file (index rows; EPUB: page of the laid-out book)
    source TEXT NOT NULL CHECK (source IN ('note', 'index')),
    parent TEXT,
    status TEXT
);
CREATE INDEX IF NOT EXISTS mentions_key ON mentions(key);
CREATE INDEX IF NOT EXISTS mentions_book ON mentions(book);
CREATE TABLE IF NOT EXISTS links (
    a TEXT NOT NULL,
    b TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('see', 'sub', 'co')),
    weight INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (a, b, type)
);
CREATE TABLE IF NOT EXISTS aliases (
    alias TEXT PRIMARY KEY,      -- normKey of another name of the term
    key TEXT NOT NULL,
    name TEXT                    -- that name as a book or a notebook writes it
);
CREATE TABLE IF NOT EXISTS notebooks (
    book TEXT PRIMARY KEY,
    hash TEXT,
    synced_at TEXT
);
"""


VERSION = 2
TABLES = ("terms", "mentions", "links", "aliases", "notebooks")


def openDb(path: Path) -> sqlite3.Connection:
    """Mở (tạo) terminology.db. Bảng tra dựng lại được từ file, nên khi đổi cấu trúc thì xoá bảng cũ và tạo lại;
    bước sync / gộp sau đó điền lại. Một tiến trình khác đang ghi thì chờ tới 60 s thay vì báo lỗi."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=60)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    if con.execute("PRAGMA user_version").fetchone()[0] != VERSION:
        for t in TABLES:
            con.execute(f"DROP TABLE IF EXISTS {t}")
        con.executescript(SCHEMA)
        con.execute(f"PRAGMA user_version = {VERSION}")
        con.commit()
    return con
