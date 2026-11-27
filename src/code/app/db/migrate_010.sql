-- Version 10: class accounts (Account). A class account is a users row with role 'viewer' plus a row here with
-- is_sv = 1 (users.role has a CHECK constraint that SQLite cannot change without rebuilding the table, which would
-- cascade-delete every session). Granting a chapter lets the account read its translation and view its slides.

CREATE TABLE accounts (
    user_id    INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    is_sv      INTEGER NOT NULL DEFAULT 1,   -- class account (made by the admin)
    is_learn   INTEGER NOT NULL DEFAULT 1,   -- may read translations
    is_lecture INTEGER NOT NULL DEFAULT 1,   -- may view slides
    can_pptx   INTEGER NOT NULL DEFAULT 0,   -- may download the PPTX
    locked     INTEGER NOT NULL DEFAULT 0    -- cannot log in; its sessions stop working
);

CREATE TABLE account_chapters (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    year    TEXT NOT NULL,                   -- year folder in data/
    title   TEXT NOT NULL,                   -- book folder
    chapter TEXT NOT NULL,                   -- chapter key of book.toml ("01", "_00"...)
    PRIMARY KEY (user_id, year, title, chapter)
);
