-- Version 9: the admin checked a book's information and it is fine ("Đã duyệt"). Like a hand edit, a reviewed
-- book is never rewritten by the LLM. A separate column, because books.meta_by has a CHECK constraint that
-- SQLite cannot change without rebuilding the table (which would cascade-delete every row that points at it).

ALTER TABLE books ADD COLUMN reviewed INTEGER NOT NULL DEFAULT 0;
