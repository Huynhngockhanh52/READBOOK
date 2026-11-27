"""Đăng nhập biết tài khoản bị khoá; /api/auth/me cho web biết loại tài khoản và quyền."""
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.db import transaction
from app.repositories import accounts
from app.services import auth
from management.services.startup import prepare
from tests.account.test_access import classUser


@pytest.fixture
def app(settings, con):
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    return create_app(settings)


def logIn(app, name, password):
    c = TestClient(app)
    res = c.post("/api/auth/login", json={"username": name, "password": password})
    return c, res


def test_locked_cannot_login(app, con):
    classUser(con, "lop-a", locked=1)
    _, res = logIn(app, "lop-a", "lop-pass-123")
    assert res.status_code == 401 and res.json()["detail"] == "Tài khoản này đang bị khoá"


def test_locked_session_stops_working(app, con):
    user = classUser(con, "lop-a")
    c, res = logIn(app, "lop-a", "lop-pass-123")
    assert res.status_code == 200 and c.get("/api/auth/me").status_code == 200
    with transaction(con):
        accounts.setFlags(con, user["id"], {"locked": 1})        # sessions kept on purpose: the lock alone must stop them
    assert c.get("/api/auth/me").status_code == 401


def test_me_reports_kind(app, con):
    c, _ = logIn(app, "admin", "admin-pass-123")
    assert c.get("/api/auth/me").json() == {"username": "admin", "role": "admin", "kind": "admin",
                                            "learn": True, "lecture": True, "pptx": True}
    v = TestClient(app)
    v.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    assert v.get("/api/auth/me").json() == {"username": "khach", "role": "viewer", "kind": "viewer",
                                            "learn": False, "lecture": False, "pptx": False}
    classUser(con, "lop-a")
    c, res = logIn(app, "lop-a", "lop-pass-123")
    assert res.json()["kind"] == "class"
    assert c.get("/api/auth/me").json() == {"username": "lop-a", "role": "viewer", "kind": "class",
                                            "learn": True, "lecture": True, "pptx": False}
