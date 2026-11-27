"""HTTP API của trang Slide (/api/slide/*): chỉ admin, đường dẫn lạ bị chặn, PDF xem trong trang, PPTX tải về."""
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.services.startup import prepare
from tests.slide.test_deck import makeDeck
from translate.workspace import BookCfg, Chapter, writeBook


@pytest.fixture
def client(settings, con):
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    c = TestClient(create_app(settings))
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"}).status_code == 200
    return c


def makeBook(settings, title="X"):
    folder = settings.translate_dir / "2024" / title
    writeBook(folder, BookCfg(title, f"{title} (2024)", f"BOOKS/{title} (2024).pdf", "pdf", {},
                              [Chapter("01", "Một", pages=[1, 2]), Chapter("02", "Hai", pages=[3, 4])]))
    pptx = folder / "slide" / "pptx" / f"{title}_01.pptx"
    pptx.parent.mkdir(parents=True)
    makeDeck(pptx, "template:base_red")
    return folder


def url(title="X", year="2024"):
    return f"/api/slide/books/{quote(year, safe='')}/{quote(title, safe='')}"


def test_viewer_forbidden(client, settings):
    makeBook(settings)
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    for method, path in (("GET", "/api/slide/books"), ("GET", url()), ("GET", url() + "/chapters/01/slides"),
                         ("GET", url() + "/chapters/01/pdf"), ("GET", url() + "/chapters/01/pptx"),
                         ("POST", url() + "/open")):
        assert client.request(method, path, json={"what": "folder"}).status_code == 403, path


def test_detail_and_files(client, settings):
    folder = makeBook(settings)
    assert [b["title"] for b in client.get("/api/slide/books").json()] == ["X"]
    d = client.get(url()).json()
    assert d["template"] == "base_red" and [c["key"] for c in d["chapters"]] == ["01", "02"]
    assert client.get(url() + "/chapters/01/pdf").status_code == 404                    # chưa xuất PDF
    pdf = folder / "slide" / "pdf" / "X_01.pdf"
    pdf.parent.mkdir(parents=True)
    pdf.write_bytes(b"%PDF-1.4 fake")
    res = client.get(url() + "/chapters/01/pdf")
    assert res.status_code == 200 and res.headers["content-type"] == "application/pdf"
    assert "inline" in res.headers["content-disposition"] and res.headers["cache-control"] == "no-cache"
    res = client.get(url() + "/chapters/01/pptx")
    assert res.status_code == 200 and res.headers["content-disposition"].startswith("attachment")
    assert 'filename="X_01.pptx"' in res.headers["content-disposition"]
    s = client.get(url() + "/chapters/01/slides").json()
    assert s["count"] == 2 and s["slides"][1]["title"] == "Chỉ có chữ"
    assert client.get(url() + "/chapters/02/slides").status_code == 404


def test_special_title_download(client, settings):
    makeBook(settings, "C# & Tips' v1.0")
    assert client.get(url("C# & Tips' v1.0")).status_code == 200
    res = client.get(url("C# & Tips' v1.0") + "/chapters/01/pptx")
    assert res.status_code == 200 and res.content[:2] == b"PK"
    assert "Tips" in res.headers["content-disposition"] and "_01.pptx" in res.headers["content-disposition"]


@pytest.mark.parametrize("path", ["/api/slide/books/2024/..%2F..%2Fx", "/api/slide/books/2024/X/chapters/99/pdf",
                                  "/api/slide/books/2024/X/chapters/..%2Fbook.toml/pdf", "/api/slide/books/abcd/X",
                                  "/api/slide/books/2024/X/chapters/..%2F..%2F..%2Fbook/pptx"])
def test_bad_paths_rejected(client, settings, path):
    makeBook(settings)
    assert client.get(path).status_code in (404, 422)


def test_open(client, settings, monkeypatch):
    from slide import api

    folder = makeBook(settings)
    opened = []
    monkeypatch.setattr(api, "open_with_default_app", opened.append)
    assert client.post(url() + "/open", json={"what": "folder"}).json() == {"opened": "slide"}
    assert client.post(url() + "/open", json={"what": "pptx", "key": "01"}).status_code == 200
    assert client.post(url() + "/open", json={"what": "section", "key": "01"}).status_code == 404
    assert client.post(url() + "/open", json={"what": "book.toml"}).status_code == 422
    assert opened == [folder / "slide", folder / "slide" / "pptx" / "X_01.pptx"]
