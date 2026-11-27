"""Slide với tài khoản lớp: chỉ chương được cấp, chỉ thẻ Xem; PPTX chỉ khi được bật Tải PPTX."""
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.services.startup import prepare
from tests.slide.test_api import makeBook, url

A = "/api/account/accounts"


def logIn(app, name, password):
    c = TestClient(app)
    assert c.post("/api/auth/login", json={"username": name, "password": password}).status_code == 200
    return c


@pytest.fixture
def env(settings, con):
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    app = create_app(settings)
    admin = logIn(app, "admin", "admin-pass-123")
    folder = makeBook(settings)
    makeBook(settings, "Y")
    pdf = folder / "slide" / "pdf" / "X_01.pdf"
    pdf.parent.mkdir(parents=True)
    pdf.write_bytes(b"%PDF-1.4 fake")
    row = admin.post(A, json={"username": "lop-a", "password": "lop-pass-123"}).json()
    admin.put(f"{A}/{row['id']}/chapters", json={"chapters": [{"year": "2024", "title": "X", "key": "01"}]})
    return {"admin": admin, "lop": logIn(app, "lop-a", "lop-pass-123"), "id": row["id"]}


def test_class_lists_and_views_granted(env):
    lop = env["lop"]
    assert [(b["title"], b["chapters"], b["ready"]) for b in lop.get("/api/slide/books").json()] == [("X", 1, 1)]
    d = lop.get(url()).json()
    assert not {"template", "templates", "model"} & set(d)
    assert [c["key"] for c in d["chapters"]] == ["01"]
    ch = d["chapters"][0]
    assert ch["steps"] == {"pptx": True, "pdf": True} and ch["slides"] == 2 and "template" not in ch
    s = lop.get(url() + "/chapters/01/slides")
    assert s.status_code == 200 and "template" not in s.json() and s.json()["count"] == 2
    res = lop.get(url() + "/chapters/01/pdf")
    assert res.status_code == 200 and "inline" in res.headers["content-disposition"]
    assert lop.get(url("Y")).status_code == 403


def test_class_pptx_needs_flag(env):
    assert env["lop"].get(url() + "/chapters/01/pptx").status_code == 403
    env["admin"].patch(f"{A}/{env['id']}", json={"can_pptx": True})
    res = env["lop"].get(url() + "/chapters/01/pptx")
    assert res.status_code == 200 and res.headers["content-disposition"].startswith("attachment")


def test_class_ungranted_chapter_forbidden(env):
    env["admin"].patch(f"{A}/{env['id']}", json={"can_pptx": True})
    for part in ("slides", "pdf", "pptx"):
        assert env["lop"].get(url() + f"/chapters/02/{part}").status_code == 403, part


def test_class_without_lecture(env):
    env["admin"].patch(f"{A}/{env['id']}", json={"is_lecture": False})
    for path in ("/api/slide/books", url(), url() + "/chapters/01/slides", url() + "/chapters/01/pdf"):
        assert env["lop"].get(path).status_code == 403, path
    assert env["lop"].get("/api/translate/books").status_code == 200        # Đọc vẫn được (Review Focus 5)


def test_class_open_forbidden(env):
    assert env["lop"].post(url() + "/open", json={"what": "folder"}).status_code == 403


def test_book_with_only_stale_grants_is_hidden(env, con):
    con.execute("INSERT INTO account_chapters VALUES (?, '2024', 'Y', '99')", (env["id"],))
    con.commit()
    assert [b["title"] for b in env["lop"].get("/api/slide/books").json()] == ["X"]
    assert env["lop"].get(url("Y")).status_code == 403


def test_broken_pptx_error_hides_server_paths(env, settings):
    (settings.translate_dir / "2024" / "X" / "slide" / "pptx" / "X_01.pptx").write_bytes(b"not a pptx")
    res = env["lop"].get(url() + "/chapters/01/slides")
    assert res.status_code == 422
    assert "X_01.pptx" in res.json()["detail"] and ":\\" not in res.json()["detail"]
