"""HTTP API của trang Translate (/api/translate/*): chỉ admin, đường dẫn lạ bị chặn."""
from urllib.parse import quote

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.services.startup import prepare


def makePdf(path):
    doc = pymupdf.open()
    for i in range(6):
        doc.new_page().insert_text((72, 72), f"page {i + 1}")
    doc.set_toc([[1, "Preface", 1], [1, "Chapter 1. Intro", 3], [1, "Chapter 2. More", 5]])
    doc.save(path)


@pytest.fixture
def client(settings, con):
    prepare(con, settings)
    makePdf(settings.sources_dir / "X (2024).pdf")
    makePdf(settings.sources_dir / "C# & Tips' v1.0 (2024).pdf")
    auth.setAdmin(con, "admin", "admin-pass-123")
    c = TestClient(create_app(settings))
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"}).status_code == 200
    return c


def url(title, year="2024"):
    return f"/api/translate/books/{quote(year, safe='')}/{quote(title, safe='')}"


def test_create_list_detail(client):
    res = client.post("/api/translate/books", json={"stem": "X (2024)", "format": "pdf"})
    assert res.status_code == 200 and [c["key"] for c in res.json()["chapters"]] == ["preface", "01", "02"]
    assert [b["title"] for b in client.get("/api/translate/books").json()] == ["X"]
    assert client.get(url("X")).json()["kind"] == "pdf"


def test_special_title_round_trip(client):
    client.post("/api/translate/books", json={"stem": "C# & Tips' v1.0 (2024)", "format": "pdf"})
    res = client.get(url("C# & Tips' v1.0"))
    assert res.status_code == 200 and res.json()["stem"] == "C# & Tips' v1.0 (2024)"


@pytest.mark.parametrize("path", ["/api/translate/books/2024/..%2F..%2Fx", "/api/translate/books/../X",
                                  "/api/translate/books/2024/%2E%2E", "/api/translate/books/abcd/X",
                                  "/api/translate/books/2024/X/img/..%2Fbook.toml", "/api/translate/books/2024/X/img/x.exe",
                                  "/api/translate/books/2024/X/chapters/99"])
def test_bad_paths_rejected(client, path):
    client.post("/api/translate/books", json={"stem": "X (2024)", "format": "pdf"})
    assert client.get(path).status_code in (404, 422)


def test_save_chapters_and_validation(client):
    client.post("/api/translate/books", json={"stem": "X (2024)", "format": "pdf"})
    ok = client.put(url("X") + "/chapters", json={"chapters": [{"key": "01", "title": "A", "pages": [3, 4]}]})
    assert ok.status_code == 200 and ok.json()["warnings"] == []
    bad = client.put(url("X") + "/chapters", json={"chapters": [{"key": "01", "pages": [4, 3]}]})
    assert bad.status_code == 422


def test_read_chapter_and_review(client, settings):
    client.post("/api/translate/books", json={"stem": "X (2024)", "format": "pdf"})
    md = settings.translate_dir / "2024" / "X" / "trans" / "md" / "01.md"
    md.parent.mkdir(parents=True)
    md.write_text("# Một", encoding="utf-8")
    res = client.get(url("X") + "/chapters/01").json()
    assert (res["source"], res["md"]) == ("md", "# Một")
    assert client.post(url("X") + "/chapters/01/review").status_code == 422      # chưa có DOCX


def test_queue_validation_and_remember(client, settings):
    """Lượt dịch đi qua hàng đợi chung /api/queue (kind "translate"); route cũ /api/translate/queue không còn."""
    client.post("/api/translate/books", json={"stem": "X (2024)", "format": "pdf"})
    run = {"kind": "translate", "year": "2024", "title": "X", "steps": "5", "model": "codex"}
    assert client.post("/api/queue", json=run).status_code == 422
    assert client.post("/api/queue", json={**run, "title": "Nope", "steps": "1"}).status_code == 404
    snap = client.get("/api/queue").json()
    assert all(ln["state"] == "idle" and ln["waiting"] == [] for ln in snap["lanes"].values())
    assert client.get("/api/translate/queue").status_code in (404, 405)
    assert client.post("/api/translate/queue", json=run).status_code in (404, 405)


def test_viewer_forbidden(client):
    client.post("/api/translate/books", json={"stem": "X (2024)", "format": "pdf"})
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    for method, path in (("GET", "/api/translate/books"), ("GET", url("X")), ("GET", url("X") + "/chapters/01"),
                         ("GET", "/api/queue"), ("POST", "/api/queue/stop")):
        assert client.request(method, path).status_code == 403, path


def test_source_and_outline_routes(client):
    client.post("/api/translate/books", json={"stem": "X (2024)", "format": "pdf"})
    res = client.get(url("X") + "/source")
    assert res.status_code == 200 and res.headers["content-type"] == "application/pdf"
    assert "inline" in res.headers.get("content-disposition", "")
    assert client.get(url("X") + "/outline").json() == {"kind": "pdf", "pages": 6}
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={"username": "khach2", "password": "khach-pass-2"})
    assert client.get(url("X") + "/source").status_code == 403
