import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.db import connect
from app.services import auth, opener
from management.services.startup import prepare

ADMIN_PASS = "admin-pass-123"


@pytest.fixture
def client(settings, monkeypatch):
    with connect(settings.db_path) as c:
        prepare(c, settings)
        auth.setAdmin(c, "admin", ADMIN_PASS)
    opened = []
    monkeypatch.setattr("management.services.books.open_with_default_app", lambda p: opened.append(p))
    test_client = TestClient(create_app(settings))
    assert test_client.post("/api/auth/login", json={"username": "admin", "password": ADMIN_PASS}).status_code == 200
    test_client.opened = opened
    return test_client


def first_book(client, stem):
    return next(b for b in client.get("/api/library").json()["books"] if b["stem"] == stem)


def test_library_lists_books_and_fields(client):
    data = client.get("/api/library").json()
    assert len(data["books"]) == 3
    assert data["max_fields_per_book"] == 5
    assert any(f["depth"] == 3 for f in data["fields"])


def test_update_status_note_and_fields(client):
    book = first_book(client, "Black Hat Bash (2024)")
    field_ids = [f["id"] for f in client.get("/api/library").json()["fields"][:3]]
    res = client.patch(f"/api/books/{book['id']}", json={"status": "dang_doc", "note": "chương 3", "field_ids": field_ids})
    assert res.status_code == 200
    body = res.json()
    assert (body["status"], body["note"], body["field_ids"], body["fields_auto"]) == ("dang_doc", "chương 3", field_ids, False)
    assert body["meta_by"] == "ban"


def test_more_than_five_fields_is_refused(client):
    book = first_book(client, "Black Hat Bash (2024)")
    field_ids = [f["id"] for f in client.get("/api/library").json()["fields"][:6]]
    assert client.patch(f"/api/books/{book['id']}", json={"field_ids": field_ids}).status_code == 422


def test_open_uses_the_requested_format(client, settings):
    book = first_book(client, "Black Hat Bash (2024)")
    assert client.post(f"/api/books/{book['id']}/open", json={"format": "epub"}).status_code == 200
    assert client.opened == [settings.sources_dir / "Black Hat Bash (2024).epub"]
    malware = first_book(client, "Malware Data Science (2018)")
    assert client.post(f"/api/books/{malware['id']}/open", json={"format": "epub"}).status_code == 422


def test_other_websites_cannot_change_data(client):
    book = first_book(client, "Black Hat Bash (2024)")
    res = client.patch(f"/api/books/{book['id']}", json={"status": "da_doc"}, headers={"Origin": "https://evil.example"})
    assert res.status_code == 403
    res = client.patch(f"/api/books/{book['id']}", json={"status": "da_doc"}, headers={"Origin": "http://testserver"})
    assert res.status_code == 200


def test_web_ui_and_covers_are_served(client):
    assert "<title>READBOOK</title>" in client.get("/").text
    cover = first_book(client, "Black Hat Bash (2024)")["cover"]
    assert client.get(f"/covers/{cover}").headers["content-type"] == "image/jpeg"


def test_unknown_book_is_404(client):
    assert client.get("/api/books/9999").status_code == 404


def test_opener_module_is_importable():
    assert callable(opener.open_with_default_app)


def test_web_files_are_always_revalidated(client):
    """A new version of the app shows up on a normal reload: no stale main.js / admin.js in the browser cache."""
    for path in ("/", "/js/main.js", "/css/app.css"):
        assert client.get(path).headers.get("cache-control") == "no-cache"
