-- Version 3: learning-path arrows between books ("read A before B"), grouped by branch (a level-2 field).

CREATE TABLE book_links (
    id       INTEGER PRIMARY KEY,
    field_id INTEGER NOT NULL REFERENCES fields(id) ON DELETE CASCADE,   -- the branch this arrow belongs to
    from_id  INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,    -- read this first ...
    to_id    INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,    -- ... then this
    note     TEXT,                                                       -- why, in a few words
    CHECK (from_id != to_id),
    UNIQUE (field_id, from_id, to_id)
);
CREATE INDEX book_links_field ON book_links(field_id);

-- Who wrote a branch's path: the LLM ('claude') or the admin by hand ('ban'; never overwritten by the LLM).
CREATE TABLE path_branches (
    field_id   INTEGER PRIMARY KEY REFERENCES fields(id) ON DELETE CASCADE,
    by         TEXT NOT NULL DEFAULT 'claude' CHECK (by IN ('claude', 'ban')),
    md_hash    TEXT,                                                     -- hash of data/paths/<branch>.md last imported
    updated_at TEXT
);
