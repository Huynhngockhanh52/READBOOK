"""The admin's marks on a book (yêu thích, chú ý, quan trọng, xem thêm, chưa đầy đủ)."""
import json

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.errors import InvalidInput
from management.repositories import books as books_repo
from app.services import auth
from management.services import metadata
from management.services.books import BookChanges, update_book
from management.services.startup import prepare


def bash_id(con):
    return books_repo.find_by_stem(con, "Black Hat Bash (2024)")["id"]


def test_marks_are_saved_without_marking_the_book_as_edited(con, settings):
    prepare(con, settings)
    book = update_book(con, settings, bash_id(con), BookChanges(marks=["yeu_thich", "chua_day_du", "yeu_thich"]))
    assert book["marks"] == ["chua_day_du", "yeu_thich"]
    assert books_repo.get(con, bash_id(con))["meta_by"] != "ban"          # a mark is not an edit of the content
    assert update_book(con, settings, bash_id(con), BookChanges(marks=[]))["marks"] == []
    with pytest.raises(InvalidInput):
        update_book(con, settings, bash_id(con), BookChanges(marks=["bi_mat"]))


def test_marks_survive_export_and_import(con, settings, tmp_path):
    prepare(con, settings)
    update_book(con, settings, bash_id(con), BookChanges(marks=["quan_trong"]))
    file = tmp_path / "backup.json"
    metadata.export_all(con, file)
    entry = next(b for b in json.loads(file.read_text(encoding="utf-8"))["books"] if b["stem"] == "Black Hat Bash (2024)")
    assert entry["marks"] == ["quan_trong"]
    update_book(con, settings, bash_id(con), BookChanges(marks=[]))
    metadata.import_file(con, file)
    assert books_repo.get_for_api(con, bash_id(con))["marks"] == ["quan_trong"]


def test_only_the_admin_sees_and_sets_marks(settings, con):
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    client = TestClient(create_app(settings))
    client.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"})
    res = client.patch(f"/api/books/{bash_id(con)}", json={"marks": ["xem_them"]})
    assert res.status_code == 200 and res.json()["marks"] == ["xem_them"]
    assert client.patch(f"/api/books/{bash_id(con)}", json={"marks": ["lung_tung"]}).status_code == 422
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    books = client.get("/api/library").json()["books"]
    assert all(b["marks"] is None for b in books)
    assert client.patch(f"/api/books/{bash_id(con)}", json={"marks": []}).status_code == 403


def test_reviewed_label_protects_and_can_be_changed_back(con, settings):
    from management.services import summary
    prepare(con, settings)
    book = bash_id(con)
    stem = "Black Hat Bash (2024)"
    data = {"fields": [], "level": "trung_cap", "tags": ["Bash"], "summary": "Về Bash.", "learn": "- a\n- b"}
    md = summary.mdPath(settings, stem)
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(summary.renderMd(stem, data, by="claude", model="m"), encoding="utf-8")
    summary.importAll(con, settings)
    after = update_book(con, settings, book, BookChanges(source="duyet"))
    assert after["reviewed"] is True and after["meta_by"] == "claude"
    text = md.read_text(encoding="utf-8")
    assert "by: claude\nreviewed: yes" in text and "Về Bash." in text
    assert stem not in [r["stem"] for r in summary.pickBooks(con, settings, 0, True, None)]     # kept from the LLM
    assert summary.importAll(con, settings)["imported"] == 0                                    # hash kept in step
    after = update_book(con, settings, book, BookChanges(source="claude"))
    assert after["reviewed"] is False and "reviewed:" not in md.read_text(encoding="utf-8")
    assert stem in [r["stem"] for r in summary.pickBooks(con, settings, 0, True, None)]
    assert update_book(con, settings, book, BookChanges(source="ban"))["meta_by"] == "ban"
    with pytest.raises(InvalidInput):
        update_book(con, settings, book, BookChanges(source="khac"))
