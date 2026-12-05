"""Accounts: one admin with every right; registered viewers can only browse."""
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.db import connect
from app.errors import InvalidInput, Unauthorized
from app.services import auth
from management.services.startup import prepare


@pytest.fixture
def app_client(settings):
    with connect(settings.db_path) as c:
        prepare(c, settings)
        auth.setAdmin(c, "admin", "admin-pass-123")
    return TestClient(create_app(settings))


def first_id(client):
    return client.get("/api/library").json()["books"][0]["id"]


def test_password_is_hashed_and_checked(con):
    stored = auth.hashPass("bí mật 123")
    assert "bí mật" not in stored and stored.startswith("scrypt$")
    assert auth.checkPass("bí mật 123", stored) and not auth.checkPass("sai", stored)


def test_only_one_admin(con):
    auth.setAdmin(con, "admin", "admin-pass-123")
    with pytest.raises(InvalidInput):
        auth.setAdmin(con, "boss", "another-pass")
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO users (username, pw_hash, role) VALUES ('x', 'h', 'admin')")
    auth.setAdmin(con, "admin", "new-password-1")          # same name: password reset
    auth.login(con, "admin", "new-password-1")


def test_registration_creates_viewers_only(con):
    user = auth.register(con, "khach", "khach-pass-1")
    assert user["role"] == auth.VIEWER
    with pytest.raises(InvalidInput):
        auth.register(con, "khach", "other-pass-1")         # name taken
    with pytest.raises(InvalidInput):
        auth.register(con, "a", "x")                        # too short


def test_wrong_password_is_refused(con):
    auth.register(con, "khach", "khach-pass-1")
    with pytest.raises(Unauthorized):
        auth.login(con, "khach", "wrong-pass")


def test_everything_needs_login(app_client):
    assert app_client.get("/api/library").status_code == 401
    assert app_client.get("/covers/1.jpg").status_code == 401
    assert app_client.get("/").status_code == 200           # the login page itself is public


def test_viewer_does_not_get_the_admin_publication_note(app_client, con):
    con.execute("UPDATE books SET pub = 'draft', pub_info = ?", ('{"source": "MEAP", "upto": "", "date": "", "note": "riêng tư"}',))
    con.commit()
    app_client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    data = app_client.get("/api/library").json()
    assert data["books"] and all(b["pub_info"] is None for b in data["books"])
    assert app_client.get(f"/api/books/{data['books'][0]['id']}").json()["pub_info"] is None


def test_viewer_can_browse_but_not_open_or_edit(app_client):
    res = app_client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    assert res.status_code == 200 and res.json()["role"] == "viewer"
    data = app_client.get("/api/library").json()
    assert data["books"] and all(b["note"] is None and b["status"] is None for b in data["books"])
    book_id = data["books"][0]["id"]
    assert app_client.get(f"/api/books/{book_id}").status_code == 200
    assert app_client.post(f"/api/books/{book_id}/open", json={"format": "pdf"}).status_code == 403
    assert app_client.patch(f"/api/books/{book_id}", json={"status": "da_doc"}).status_code == 403
    assert app_client.post("/api/sync").status_code == 403


def test_admin_can_edit_and_logout_ends_session(app_client):
    assert app_client.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"}).status_code == 200
    assert app_client.get("/api/auth/me").json() == {"username": "admin", "role": "admin", "kind": "admin",
                                                     "learn": True, "lecture": True, "pptx": True}
    assert app_client.patch(f"/api/books/{first_id(app_client)}", json={"status": "dang_doc"}).status_code == 200
    app_client.post("/api/auth/logout")
    assert app_client.get("/api/auth/me").status_code == 401
