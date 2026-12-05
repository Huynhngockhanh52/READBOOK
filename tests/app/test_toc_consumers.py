"""Mục lục đã duyệt thay bookmark: cửa sổ sách (GET /api/books/{id}) và khung chương của sổ tay thuật ngữ mới tạo."""
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.services import tocedit
from management.services.startup import prepare

from ..terminology.fakebook import makeBook

STEM = "Agent Memory (2026)"
ITEMS = [tocedit.Item(1, "bo_qua", "Cover", 1), tocedit.Item(1, "chuong", "1. Memory basics", 3), tocedit.Item(2, "muc", "Why", 4),
         tocedit.Item(1, "phu_luc", "Afterword", 30)]


@pytest.fixture
def client(settings, con):
    makeBook(settings.sources_dir / f"{STEM}.pdf", body=40, labels=0)
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    con.commit()
    c = TestClient(create_app(settings))
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"}).status_code == 200
    c.book_id = con.execute("SELECT id FROM books WHERE stem = ?", (STEM,)).fetchone()[0]
    return c


def approve(settings):
    saved = tocedit.saveDraft(settings, STEM, ITEMS, "")
    tocedit.setApproved(settings, STEM, saved["hash"], True)


def test_book_window_uses_the_bookmarks_until_approved(client, settings):
    book = client.get(f"/api/books/{client.book_id}").json()
    assert book["toc_approved"] is False and [r[1] for r in book["toc"]][:1] == ["Chapter 1"]
    approve(settings)
    book = client.get(f"/api/books/{client.book_id}").json()
    assert book["toc_approved"] is True
    assert book["toc"] == [[1, "1. Memory basics", 3], [2, "Why", 4], [1, "Afterword", 30]]       # bỏ qua rows are left out


def test_new_notebook_takes_the_approved_chapters(client, settings):
    approve(settings)
    nb = client.get(f"/api/terms/notes/{STEM}").json()
    assert nb["chapters"] == ["1. Memory basics", "Afterword"]
