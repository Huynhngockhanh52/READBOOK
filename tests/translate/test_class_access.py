"""Translate với tài khoản lớp: chỉ những cuốn và chương được cấp, chỉ thẻ Đọc, không bao giờ bản md/ thô."""
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.services.startup import prepare
from tests.slide.test_pipeline import simpleDocx
from tests.translate.test_api import makePdf
from translate.status import bookFrom
from translate.workspace import readBook

A = "/api/account/accounts"


def url(title="X", year="2024"):
    return f"/api/translate/books/{quote(year, safe='')}/{quote(title, safe='')}"


def logIn(app, name, password):
    c = TestClient(app)
    assert c.post("/api/auth/login", json={"username": name, "password": password}).status_code == 200
    return c


@pytest.fixture
def env(settings, con):
    prepare(con, settings)
    makePdf(settings.sources_dir / "X (2024).pdf")
    makePdf(settings.sources_dir / "Y (2024).pdf")
    auth.setAdmin(con, "admin", "admin-pass-123")
    app = create_app(settings)
    admin = logIn(app, "admin", "admin-pass-123")
    for stem in ("X (2024)", "Y (2024)"):
        assert admin.post("/api/translate/books", json={"stem": stem, "format": "pdf"}).status_code == 200
    folder = settings.translate_dir / "2024" / "X"
    book = bookFrom(folder, readBook(folder))
    simpleDocx(book.docxPath("01"), "Bản dịch chương một")
    md = book.tranPath("02")
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text("# Bản thô", encoding="utf-8")
    row = admin.post(A, json={"username": "lop-a", "password": "lop-pass-123"}).json()
    admin.put(f"{A}/{row['id']}/chapters", json={"chapters": [{"year": "2024", "title": "X", "key": k} for k in ("01", "02")]})
    return {"app": app, "admin": admin, "lop": logIn(app, "lop-a", "lop-pass-123"), "id": row["id"], "book": book}


def test_class_sees_only_granted_books(env):
    books = env["lop"].get("/api/translate/books").json()
    assert [(b["title"], b["chapters"], b["ready"]) for b in books] == [("X", 2, 1)]
    assert [b["title"] for b in env["admin"].get("/api/translate/books").json()] == ["X", "Y"]


def test_class_detail_hides_admin_fields(env):
    d = env["lop"].get(url()).json()
    assert not {"source", "options", "source_ok"} & set(d)
    assert d["stem"] == "X (2024)"
    assert [c["key"] for c in d["chapters"]] == ["01", "02"]
    assert {c["key"]: c["reader"] for c in d["chapters"]} == {"01": "docx", "02": None}
    assert env["lop"].get(url("Y")).status_code == 403


def test_class_reads_granted_docx_only(env):
    res = env["lop"].get(url() + "/chapters/01")
    assert res.status_code == 200 and res.json()["source"] == "docx" and "chương một" in res.json()["md"]
    res = env["lop"].get(url() + "/chapters/02")
    assert res.status_code == 404 and res.json()["detail"] == "Chương này chưa có bản để đọc"
    assert env["lop"].get(url() + "/chapters/preface").status_code == 403
    assert env["admin"].get(url() + "/chapters/02").json()["source"] == "md"          # admin vẫn thấy bản thô


def test_class_image_rule(env):
    img = env["book"].read_dir / "img"
    img.mkdir(parents=True, exist_ok=True)
    for name in ("01.1.jpg", "preface.1.jpg"):
        (img / name).write_bytes(b"\xff\xd8 fake jpeg")
    assert env["lop"].get(url() + "/img/01.1.jpg").status_code == 200
    assert env["lop"].get(url() + "/img/preface.1.jpg").status_code == 403
    assert env["admin"].get(url() + "/img/preface.1.jpg").status_code == 200


def test_class_without_learn(env):
    env["admin"].patch(f"{A}/{env['id']}", json={"is_learn": False})
    for path in ("/api/translate/books", url(), url() + "/chapters/01"):
        assert env["lop"].get(path).status_code == 403, path


def test_class_admin_routes_forbidden(env):
    lop = env["lop"]
    for method, path, body in (("POST", "/api/translate/books", {"stem": "X (2024)", "format": "pdf"}),
                               ("GET", url() + "/suggest", None), ("GET", url() + "/source", None),
                               ("GET", url() + "/outline", None), ("PUT", url() + "/chapters", {"chapters": []}),
                               ("POST", url() + "/chapters/01/review", None), ("DELETE", url() + "/chapters/01/review", None),
                               ("POST", url() + "/open", {"what": "folder"}), ("GET", "/api/queue", None),
                               ("POST", "/api/queue", {"kind": "translate", "year": "2024", "title": "X", "steps": "4",
                                                       "model": "codex"})):
        assert lop.request(method, path, json=body).status_code == 403, (method, path)


def test_many_readers_at_once(env, settings):
    """A whole class opens a chapter whose DOCX just changed: every request converts-or-waits, none fails."""
    import threading
    from concurrent.futures import ThreadPoolExecutor

    from translate import service

    for round_n in range(3):
        simpleDocx(env["book"].docxPath("01"), f"Bản dịch lần {round_n}")      # new DOCX: the reading copy is rebuilt
        gate = threading.Barrier(24)

        def readOne(_):
            gate.wait()
            return service.readChapter(settings, "2024", "X", "01", raw=False)["md"]

        with ThreadPoolExecutor(24) as pool:
            texts = list(pool.map(readOne, range(24)))
        assert all(f"lần {round_n}" in t for t in texts)


def test_book_with_only_stale_grants_is_hidden(env, con):
    """Grants left on a chapter that no longer exists do not show the book (list) nor open it (403)."""
    con.execute("INSERT INTO account_chapters VALUES (?, '2024', 'Y', '99')", (env["id"],))
    con.commit()
    assert [b["title"] for b in env["lop"].get("/api/translate/books").json()] == ["X"]
    assert env["lop"].get(url("Y")).status_code == 403


def test_broken_docx_error_hides_server_paths(env, settings):
    env["book"].docxPath("01").write_bytes(b"not a docx")
    res = env["lop"].get(url() + "/chapters/01")
    assert res.status_code == 422
    assert "X_01.docx" in res.json()["detail"] and ":\\" not in res.json()["detail"] and str(settings.translate_dir) not in res.json()["detail"]


def test_underscore_key_from_a_hand_made_book_toml(env, settings):
    """book.toml written by hand with a key like "_00": it is read as "00" (normKey), and its reader images are named
    00.<n>.jpg, so granting "00" shows them."""
    from translate.workspace import BookCfg, Chapter, writeBook

    folder = settings.translate_dir / "2024" / "Z"
    writeBook(folder, BookCfg("Z", "Z (2024)", "BOOKS/Z (2024).pdf", "pdf", {}, [Chapter("_00", "Lời nói đầu", pages=[1, 1])]))
    cat = {b["title"]: [c["key"] for c in b["chapters"]] for b in env["admin"].get("/api/account/catalog").json()}
    assert cat["Z"] == ["00"]
    assert env["admin"].put(f"/api/account/accounts/{env['id']}/chapters", json={"chapters": [
        {"year": "2024", "title": "Z", "key": "00"}]}).status_code == 200
    img = folder / "trans" / "read" / "img"
    img.mkdir(parents=True)
    (img / "00.1.jpg").write_bytes(b"\xff\xd8 fake")
    assert env["lop"].get(url("Z") + "/img/00.1.jpg").status_code == 200
