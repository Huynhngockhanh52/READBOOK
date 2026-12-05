-- Version 11: publication of a book (Phát hành): pub (published), draft (MEAP, Early Release, unfinished…), paper
-- (an article, not a book), and the details of a draft as JSON ({source, upto, date, note}). Admin data, like marks.
ALTER TABLE books ADD COLUMN pub TEXT CHECK (pub IN ('pub', 'draft', 'paper'));
ALTER TABLE books ADD COLUMN pub_info TEXT;
UPDATE books SET pub = CASE
    WHEN lower(coalesce(marker, '')) = 'paper' THEN 'paper'
    WHEN lower(coalesce(marker, '')) IN ('meap', 'chưa xong', 'non') THEN 'draft'
    ELSE 'pub' END;
