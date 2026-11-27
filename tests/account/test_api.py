"""API trang Account (/api/account/*): chỉ admin; tạo tài khoản lớp, công tắc, khoá, mật khẩu, xoá, cấp chương."""
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.services.startup import prepare
from translate.status import bookFrom
from translate.workspace import BookCfg, Chapter, readBook, writeBook

A = "/api/account/accounts"


def makeBook(settings, title="X", keys=("01", "02")):
    folder = settings.translate_dir / "2024" / title
    writeBook(folder, BookCfg(title, f"{title} (2024)", f"BOOKS/{title} (2024).pdf", "pdf", {},
                              [Chapter(k, f"Chương {k}", pages=[i + 1, i + 1]) for i, k in enumerate(keys)]))
    return folder


@pytest.fixture
def app(settings, con):
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    return create_app(settings)


def logIn(app, name, password):
    c = TestClient(app)
    res = c.post("/api/auth/login", json={"username": name, "password": password})
    assert res.status_code == 200, res.text
    return c


@pytest.fixture
def client(app):
    return logIn(app, "admin", "admin-pass-123")


def newClass(client, name="lop-a", password="lop-pass-123"):
    res = client.post(A, json={"username": name, "password": password})
    assert res.status_code == 200, res.text
    return res.json()


def adminId(client):
    return next(a["id"] for a in client.get(A).json() if a["kind"] == "admin")


def test_create_class_account(client):
    row = newClass(client)
    assert (row["username"], row["kind"], row["learn"], row["lecture"], row["pptx"], row["locked"]) == \
        ("lop-a", "class", True, True, False, False)
    assert not any("pass" in k for k in row)
    assert client.post(A, json={"username": "lop-a", "password": "lop-pass-123"}).status_code == 422
    assert client.post(A, json={"username": "lop-b", "password": "1234567"}).status_code == 422
    assert [a["username"] for a in client.get(A).json()] == ["admin", "lop-a"]


def test_non_admin_forbidden(app, client):
    row = newClass(client)
    v = TestClient(app)
    v.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    for c in (v, logIn(app, "lop-a", "lop-pass-123")):
        for method, path in (("GET", A), ("POST", A), ("PATCH", f"{A}/{row['id']}"), ("PUT", f"{A}/{row['id']}/password"),
                             ("DELETE", f"{A}/{row['id']}"), ("GET", f"{A}/{row['id']}/chapters"),
                             ("PUT", f"{A}/{row['id']}/chapters"), ("GET", "/api/account/catalog")):
            assert c.request(method, path, json={}).status_code == 403, (method, path)


def test_patch_flags_and_lock_drops_sessions(app, client, settings):
    makeBook(settings)
    row = newClass(client)
    client.put(f"{A}/{row['id']}/chapters", json={"chapters": [{"year": "2024", "title": "X", "key": "01"}]})
    res = client.patch(f"{A}/{row['id']}", json={"can_pptx": True, "is_learn": False})
    assert res.status_code == 200 and (res.json()["pptx"], res.json()["learn"]) == (True, False)
    lop = logIn(app, "lop-a", "lop-pass-123")
    assert client.patch(f"{A}/{row['id']}", json={"locked": True}).json()["locked"] is True
    assert lop.get("/api/auth/me").status_code == 401
    assert client.patch(f"{A}/{row['id']}", json={"locked": False}).status_code == 200
    assert logIn(app, "lop-a", "lop-pass-123").get("/api/auth/me").status_code == 200
    assert client.get(f"{A}/{row['id']}/chapters").json()["chapters"] == [{"year": "2024", "title": "X", "key": "01"}]
    assert client.patch(f"{A}/{row['id']}", json={"is_sv": False}).status_code == 422      # not a flag of the page


def test_password_change_drops_sessions(app, client):
    row = newClass(client)
    lop = logIn(app, "lop-a", "lop-pass-123")
    assert client.put(f"{A}/{row['id']}/password", json={"password": "short"}).status_code == 422
    assert client.put(f"{A}/{row['id']}/password", json={"password": "moi-pass-456"}).status_code == 200
    assert lop.get("/api/auth/me").status_code == 401
    assert TestClient(app).post("/api/auth/login", json={"username": "lop-a", "password": "lop-pass-123"}).status_code == 401
    logIn(app, "lop-a", "moi-pass-456")


def test_admin_is_untouchable(app, client):
    me = adminId(client)
    assert client.patch(f"{A}/{me}", json={"locked": True}).status_code in (403, 422)
    assert client.put(f"{A}/{me}/password", json={"password": "hacked-pass-1"}).status_code in (403, 422)
    assert client.delete(f"{A}/{me}").status_code in (403, 422)
    assert client.get("/api/auth/me").status_code == 200
    logIn(app, "admin", "admin-pass-123")
    v = TestClient(app)
    v.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    vid = next(a["id"] for a in client.get(A).json() if a["username"] == "khach")
    assert client.patch(f"{A}/{vid}", json={"can_pptx": True}).status_code == 422          # a viewer has no switches
    assert client.put(f"{A}/{vid}/chapters", json={"chapters": []}).status_code == 422
    assert client.patch(f"{A}/9999", json={"locked": True}).status_code == 404


def test_delete_class_and_viewer(app, client, con, settings):
    makeBook(settings)
    row = newClass(client)
    client.put(f"{A}/{row['id']}/chapters", json={"chapters": [{"year": "2024", "title": "X", "key": "01"}]})
    lop = logIn(app, "lop-a", "lop-pass-123")
    assert client.delete(f"{A}/{row['id']}").status_code == 200
    assert lop.get("/api/auth/me").status_code == 401
    assert con.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM account_chapters").fetchone()[0] == 0
    TestClient(app).post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    vid = next(a["id"] for a in client.get(A).json() if a["username"] == "khach")
    assert client.delete(f"{A}/{vid}").status_code == 200
    assert [a["username"] for a in client.get(A).json()] == ["admin"]


def test_grants_replace_and_validate(client, settings):
    makeBook(settings)
    row = newClass(client)
    put = lambda *keys, title="X": client.put(f"{A}/{row['id']}/chapters", json={"chapters": [
        {"year": "2024", "title": title, "key": k} for k in keys]})
    assert put("01").status_code == 200
    assert client.get(f"{A}/{row['id']}/chapters").json()["chapters"] == [{"year": "2024", "title": "X", "key": "01"}]
    put("02")
    assert [c["key"] for c in client.get(f"{A}/{row['id']}/chapters").json()["chapters"]] == ["02"]
    assert put("99").status_code == 422
    assert put("01", title="Không có").status_code == 422
    assert [c["key"] for c in client.get(f"{A}/{row['id']}/chapters").json()["chapters"]] == ["02"]


def test_catalog_marks_read_and_slide(client, settings):
    folder = makeBook(settings)
    book = bookFrom(folder, readBook(folder))
    for path in (book.docxPath("01"), book.pdfPath("01")):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
    cat = client.get("/api/account/catalog").json()
    assert [(b["year"], b["title"]) for b in cat] == [("2024", "X")]
    chs = {c["key"]: c for c in cat[0]["chapters"]}
    assert (chs["01"]["read"], chs["01"]["slide"], chs["01"]["title"]) == (True, True, "Chương 01")
    assert (chs["02"]["read"], chs["02"]["slide"]) == (False, False)


def test_list_counts_and_stale_grants(client, con, settings):
    makeBook(settings)
    makeBook(settings, "Y", keys=("01",))
    row = newClass(client)
    client.put(f"{A}/{row['id']}/chapters", json={"chapters": [{"year": "2024", "title": "X", "key": "01"},
                                                               {"year": "2024", "title": "X", "key": "02"},
                                                               {"year": "2024", "title": "Y", "key": "01"}]})
    con.execute("INSERT INTO account_chapters VALUES (?, '2024', 'Gone', '01')", (row["id"],))
    con.commit()
    lop = next(a for a in client.get(A).json() if a["username"] == "lop-a")
    assert (lop["books"], lop["chapters"]) == (2, 3)
    client.put(f"{A}/{row['id']}/chapters", json={"chapters": [{"year": "2024", "title": "X", "key": "01"}]})
    assert con.execute("SELECT COUNT(*) FROM account_chapters WHERE title = 'Gone'").fetchone()[0] == 0


def test_saving_after_folder_rename(client, settings):
    """The dialog sends back what GET returned plus the new ticks: a grant on a renamed folder must not block saving."""
    makeBook(settings)
    old = makeBook(settings, "Old", keys=("01",))
    row = newClass(client)
    client.put(f"{A}/{row['id']}/chapters", json={"chapters": [{"year": "2024", "title": "X", "key": "01"},
                                                               {"year": "2024", "title": "Old", "key": "01"}]})
    old.rename(old.with_name("New"))
    got = client.get(f"{A}/{row['id']}/chapters").json()["chapters"]
    assert got == [{"year": "2024", "title": "X", "key": "01"}]                # the stale grant is not offered back
    res = client.put(f"{A}/{row['id']}/chapters", json={"chapters": got + [{"year": "2024", "title": "New", "key": "01"}]})
    assert res.status_code == 200, res.text
    assert [c["title"] for c in res.json()["chapters"]] == ["New", "X"]


def test_password_limit_matches_login(app, client):
    """A password the login form refuses must not be accepted when the account is made."""
    assert client.post(A, json={"username": "lop-long", "password": "x" * 201}).status_code == 422
    row = newClass(client, "lop-long", "y" * 200)
    assert client.put(f"{A}/{row['id']}/password", json={"password": "z" * 201}).status_code == 422
    logIn(app, "lop-long", "y" * 200)
