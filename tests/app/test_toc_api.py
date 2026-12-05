"""HTTP API của Mục lục duyệt được (/api/admin/toc*): chỉ admin; danh sách trạng thái, đọc, lưu nháp (409 khi file vừa
đổi), Tự sửa (chỉ gợi ý), Duyệt / Bỏ duyệt."""
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.services.startup import prepare

from ..terminology.fakebook import makeBook

STEM = "Agent Memory (2026)"


@pytest.fixture
def client(settings, con):
    makeBook(settings.sources_dir / f"{STEM}.pdf", body=40, labels=0)          # bookmarks: Chapter 1..3 (one level)
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    con.commit()
    c = TestClient(create_app(settings))
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"}).status_code == 200
    c.book_id = con.execute("SELECT id FROM books WHERE stem = ?", (STEM,)).fetchone()[0]
    return c


def test_viewer_forbidden(client):
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    for method, path in (("GET", "/api/admin/toc"), ("GET", f"/api/admin/toc/{client.book_id}"), ("PUT", f"/api/admin/toc/{client.book_id}"),
                         ("POST", f"/api/admin/toc/{client.book_id}/autofix"), ("POST", f"/api/admin/toc/{client.book_id}/approve")):
        assert client.request(method, path, json={}).status_code == 403, path


def test_list_read_save_approve(client, settings):
    rows = client.get("/api/admin/toc").json()
    row = next(r for r in rows if r["book_id"] == client.book_id)
    assert row["state"] in ("new", "bad") and row["stem"] == STEM
    toc = client.get(f"/api/admin/toc/{client.book_id}").json()
    assert toc["hash"] == "" and [i["title"] for i in toc["items"]][:1] == ["Chapter 1"] and toc["raw"]
    items = [{"level": 1, "kind": "chuong", "title": "1. Memory", "page": 3}, {"level": 2, "kind": "muc", "title": "Why", "page": 4}]
    saved = client.put(f"/api/admin/toc/{client.book_id}", json={"items": items, "hash": ""}).json()
    assert saved["state"] == "draft" and (settings.data_dir / "toc" / f"{STEM}.md").is_file()
    assert client.put(f"/api/admin/toc/{client.book_id}", json={"items": items, "hash": "stale"}).status_code == 409
    assert client.post(f"/api/admin/toc/{client.book_id}/approve", json={"hash": "stale"}).status_code == 409
    ok = client.post(f"/api/admin/toc/{client.book_id}/approve", json={"hash": saved["hash"]}).json()
    assert ok["state"] == "approved"
    assert next(r for r in client.get("/api/admin/toc").json() if r["book_id"] == client.book_id)["state"] == "approved"
    back = client.post(f"/api/admin/toc/{client.book_id}/unapprove", json={"hash": ok["hash"]}).json()
    assert back["state"] == "draft"


def test_bad_items_and_unknown_book(client):
    assert client.put(f"/api/admin/toc/{client.book_id}", json={"items": [{"level": 5, "kind": "muc", "title": "x"}], "hash": ""}).status_code == 422
    assert client.get("/api/admin/toc/999999").status_code == 404


def test_autofix_is_only_a_suggestion(client, settings):
    res = client.post(f"/api/admin/toc/{client.book_id}/autofix").json()
    assert res["items"] and not (settings.data_dir / "toc" / f"{STEM}.md").exists()
