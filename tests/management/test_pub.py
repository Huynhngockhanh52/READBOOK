"""Phát hành của một cuốn (migrate_011): đã xuất bản / bản nháp / bài báo, gợi ý lần đầu từ tên file; sửa qua update_book
mà không đổi nguồn thông tin (không phải nội dung)."""
import pytest

from app.errors import InvalidInput
from management.repositories import books
from management.services import books as book_service
from management.services.books import BookChanges


def add(con, stem, marker=None):
    con.execute("INSERT INTO books (stem, title, year, marker, added_at, updated_at) VALUES (?, ?, 2026, ?, '2026-01-01', '2026-01-01')", (stem, stem, marker))
    return con.execute("SELECT id FROM books WHERE stem = ?", (stem,)).fetchone()[0]


def test_migration_seeds_from_the_marker(con):
    from app.db.connection import MIGRATIONS
    script = MIGRATIONS[-1]
    assert "pub" in script
    ids = {m: add(con, f"B {m}", m) for m in ("MEAP", "chưa xong", "non", "paper", "tham khảo", None)}
    con.execute("UPDATE books SET pub = NULL")
    con.executescript(script.split("ALTER TABLE books ADD COLUMN pub_info TEXT;", 1)[1])     # the seeding UPDATE only
    got = {m: con.execute("SELECT pub FROM books WHERE id = ?", (i,)).fetchone()[0] for m, i in ids.items()}
    assert got == {"MEAP": "draft", "chưa xong": "draft", "non": "draft", "paper": "paper", "tham khảo": "pub", None: "pub"}


def test_set_publication(con, settings):
    bid = add(con, "Context Engineering (2026) MEAP", "MEAP")
    out = book_service.update_book(con, settings, bid, BookChanges(pub="draft", pub_info={"source": "MEAP", "upto": "chương 7", "date": "2026-10-02", "note": ""}))
    assert out["pub"] == "draft" and out["pub_info"]["upto"] == "chương 7"
    assert books.get_for_api(con, bid)["meta_by"] != "ban"          # publication is not content
    out = book_service.update_book(con, settings, bid, BookChanges(pub="pub"))
    assert out["pub"] == "pub" and out["pub_info"]["source"] == "MEAP"   # the details stay until replaced


def test_bad_publication(con, settings):
    bid = add(con, "X (2026)")
    with pytest.raises(InvalidInput):
        book_service.update_book(con, settings, bid, BookChanges(pub="soon"))
    with pytest.raises(InvalidInput):
        book_service.update_book(con, settings, bid, BookChanges(pub_info={"weird": "x"}))
