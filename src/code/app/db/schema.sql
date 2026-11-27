-- Library schema, version 1. Limits here must match library/config.py.

CREATE TABLE books (
    id          INTEGER PRIMARY KEY,
    stem        TEXT    NOT NULL UNIQUE COLLATE NOCASE,   -- file name without extension; the PDF and EPUB share it
    title       TEXT    NOT NULL,
    year        INTEGER,
    marker      TEXT,                                     -- your note in the file name: MEAP, chưa xong, paper ...
    summary     TEXT,                                     -- what the book is about
    learn       TEXT,                                     -- what you learn by reading it
    meta_by     TEXT    CHECK (meta_by IN ('auto', 'claude', 'ban')),
    fields_auto INTEGER NOT NULL DEFAULT 0,               -- 1 = fields guessed by rules, not reviewed yet
    status      TEXT    NOT NULL DEFAULT 'chua_doc' CHECK (status IN ('chua_doc', 'dang_doc', 'da_doc')),
    note        TEXT,
    origin      TEXT,                                     -- topic folder the book lived in before the cleanup
    cover       TEXT,                                     -- file name inside data/covers
    missing     INTEGER NOT NULL DEFAULT 0,               -- 1 = no file of this book left in sources
    added_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT
);

CREATE TABLE files (
    id       INTEGER PRIMARY KEY,
    book_id  INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    filename TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    format   TEXT    NOT NULL CHECK (format IN ('pdf', 'epub')),
    size     INTEGER,
    pages    INTEGER,
    has_text INTEGER                                      -- 0 = scanned PDF without a text layer
);
CREATE INDEX files_book ON files(book_id);

CREATE TABLE fields (
    id        INTEGER PRIMARY KEY,
    name      TEXT    NOT NULL CHECK (instr(name, '/') = 0),   -- '/' separates levels in field paths
    parent_id INTEGER REFERENCES fields(id) ON DELETE CASCADE,
    depth     INTEGER NOT NULL CHECK (depth BETWEEN 1 AND 3),
    sort      INTEGER NOT NULL DEFAULT 0,
    UNIQUE (parent_id, name)
);

CREATE TABLE book_fields (
    book_id  INTEGER NOT NULL REFERENCES books(id)  ON DELETE CASCADE,
    field_id INTEGER NOT NULL REFERENCES fields(id) ON DELETE CASCADE,
    PRIMARY KEY (book_id, field_id)
);

CREATE TABLE tags (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE
);

CREATE TABLE book_tags (
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id)  ON DELETE CASCADE,
    PRIMARY KEY (book_id, tag_id)
);

-- A book belongs to at most 5 fields.
CREATE TRIGGER book_fields_max BEFORE INSERT ON book_fields
WHEN (SELECT COUNT(*) FROM book_fields WHERE book_id = NEW.book_id) >= 5
BEGIN
    SELECT RAISE(ABORT, 'book_fields_max');
END;

-- A field sits exactly one level below its parent, so the tree never goes deeper than 3.
CREATE TRIGGER fields_depth BEFORE INSERT ON fields
WHEN NEW.depth != COALESCE((SELECT depth FROM fields WHERE id = NEW.parent_id), 0) + 1
BEGIN
    SELECT RAISE(ABORT, 'fields_depth');
END;
