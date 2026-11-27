-- Version 2: table of contents, reading level, LLM summary files, accounts.

ALTER TABLE books ADD COLUMN toc TEXT;          -- JSON [[level, title, page], ...]; '[]' when the book has none
ALTER TABLE books ADD COLUMN level TEXT CHECK (level IN ('co_ban', 'trung_cap', 'nang_cao'));
ALTER TABLE books ADD COLUMN meta_hash TEXT;    -- hash of data/summaries/<stem>.md last imported

CREATE TABLE users (
    id         INTEGER PRIMARY KEY,
    username   TEXT NOT NULL UNIQUE COLLATE NOCASE,
    pw_hash    TEXT NOT NULL,                   -- scrypt$n$r$p$salt$hash, never the password itself
    role       TEXT NOT NULL CHECK (role IN ('admin', 'viewer')),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Exactly one account can be admin.
CREATE UNIQUE INDEX users_one_admin ON users(role) WHERE role = 'admin';

CREATE TABLE sessions (
    token      TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL
);
