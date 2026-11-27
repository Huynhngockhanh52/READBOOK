-- Version 5: learning paths the admin builds by hand in the path workspace (any books from any field),
-- next to the one LLM path per branch (book_links). Source of truth: data/paths/custom/<slug>.md.

CREATE TABLE custom_paths (
    id         INTEGER PRIMARY KEY,
    slug       TEXT NOT NULL UNIQUE,                                     -- file name without .md
    title      TEXT NOT NULL,
    note       TEXT,
    md_hash    TEXT,                                                     -- hash of the file last read or written
    updated_at TEXT
);

CREATE TABLE custom_path_books (
    path_id INTEGER NOT NULL REFERENCES custom_paths(id) ON DELETE CASCADE,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    sort    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (path_id, book_id)
);

CREATE TABLE custom_path_links (
    id      INTEGER PRIMARY KEY,
    path_id INTEGER NOT NULL REFERENCES custom_paths(id) ON DELETE CASCADE,
    from_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,  -- read this first ...
    to_id   INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,  -- ... then this
    note    TEXT,
    CHECK (from_id != to_id),
    UNIQUE (path_id, from_id, to_id)
);
CREATE INDEX custom_path_links_path ON custom_path_links(path_id);
