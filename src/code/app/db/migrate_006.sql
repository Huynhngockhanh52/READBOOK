-- Version 6: steps inside a level. In the path workspace a level lane can hold several sub-columns
-- ("bước"): read the books of step 0 first, then step 1, ... A step is a layout choice of one path only;
-- the book's level itself stays in books.level.

ALTER TABLE custom_path_books ADD COLUMN step INTEGER NOT NULL DEFAULT 0;

-- Layout of a branch path (the LLM path of a level-2 field) when the admin arranges it by hand.
CREATE TABLE branch_layout (
    field_id INTEGER NOT NULL REFERENCES fields(id) ON DELETE CASCADE,
    book_id  INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    step     INTEGER NOT NULL DEFAULT 0,
    sort     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (field_id, book_id)
);
