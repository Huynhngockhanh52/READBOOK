-- Version 7: the admin's own marks on a book. Personal like status and note: hidden from viewers.
--   yeu_thich (favourite), chu_y (keep an eye on), quan_trong (important), xem_them (read more / later),
--   chua_day_du (incomplete file: an early-access edition, missing chapters...)

CREATE TABLE book_marks (
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    mark    TEXT    NOT NULL CHECK (mark IN ('yeu_thich', 'chu_y', 'quan_trong', 'xem_them', 'chua_day_du')),
    PRIMARY KEY (book_id, mark)
);

-- files whose name says the book is not finished ("… (chưa xong)") start marked incomplete
INSERT OR IGNORE INTO book_marks (book_id, mark) SELECT id, 'chua_day_du' FROM books WHERE stem LIKE '%chưa xong%';
