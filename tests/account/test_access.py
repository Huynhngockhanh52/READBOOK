"""Tài khoản lớp: bảng accounts / account_chapters (migration 010) và chỗ kiểm tra quyền duy nhất app/services/access.py."""
import sqlite3

from app.db import transaction
from app.db.connection import MIGRATIONS, migrate
from app.repositories import accounts
from app.services import access, auth


def classUser(con, name="lop-a", **flags):
    user = auth.register(con, name, "lop-pass-123")
    with transaction(con):
        accounts.addAccount(con, user["id"])
        if flags:
            accounts.setFlags(con, user["id"], flags)
    return user


def grant(con, user, *rows):
    with transaction(con):
        accounts.setGrants(con, user["id"], list(rows))


def test_migration_keeps_users_and_sessions(tmp_path):
    con = sqlite3.connect(tmp_path / "old.db")
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    for number, script in enumerate(MIGRATIONS[:9], start=1):
        con.executescript(f"BEGIN;\n{script}\nPRAGMA user_version = {number};\nCOMMIT;")
    con.execute("INSERT INTO users (username, pw_hash, role) VALUES ('lop', 'x', 'viewer')")
    con.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES ('t', 1, '2999-01-01 00:00:00')")
    con.commit()
    migrate(con)
    assert con.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
    assert con.execute("SELECT username FROM users").fetchall()[0][0] == "lop"
    assert con.execute("SELECT token FROM sessions").fetchall()[0][0] == "t"
    names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"accounts", "account_chapters"} <= names
    con.close()


def test_admin_can_everything(con):
    auth.setAdmin(con, "admin", "admin-pass-123")
    acc = access.accessOf(con, con.execute("SELECT * FROM users WHERE role = 'admin'").fetchone())
    assert acc.admin
    assert access.canRead(acc, "2024", "X", "01") and access.canView(acc, "2024", "X", "01")
    assert access.canPptx(acc, "2024", "X", "01")


def test_viewer_without_account_gets_nothing(con):
    user = auth.register(con, "khach", "khach-pass-1")
    assert access.accessOf(con, user) == access.Access(False, False, False, False, {})
    assert access.accessOf(con, None) == access.Access(False, False, False, False, {})


def test_class_grant_reads_and_views(con):
    user = classUser(con)
    grant(con, user, ("2024", "X", "01"))
    acc = access.accessOf(con, user)
    assert access.canRead(acc, "2024", "X", "01") and access.canView(acc, "2024", "X", "01")
    assert not access.canRead(acc, "2024", "X", "02") and not access.canView(acc, "2024", "X", "02")
    assert not access.canRead(acc, "2024", "Y", "01")
    assert not access.canPptx(acc, "2024", "X", "01")              # mặc định can_pptx = 0


def test_flags_turn_views_off(con):
    user = classUser(con, is_learn=0)
    grant(con, user, ("2024", "X", "01"))
    acc = access.accessOf(con, user)
    assert not access.canRead(acc, "2024", "X", "01") and access.canView(acc, "2024", "X", "01")
    with transaction(con):
        accounts.setFlags(con, user["id"], {"is_learn": 1, "is_lecture": 0})
    acc = access.accessOf(con, user)
    assert access.canRead(acc, "2024", "X", "01") and not access.canView(acc, "2024", "X", "01")
    assert not access.canPptx(acc, "2024", "X", "01")
    with transaction(con):
        accounts.setFlags(con, user["id"], {"is_lecture": 1, "can_pptx": 1})
    assert access.canPptx(access.accessOf(con, user), "2024", "X", "01")


def test_locked_gets_nothing(con):
    user = classUser(con, can_pptx=1, locked=1)
    grant(con, user, ("2024", "X", "01"))
    acc = access.accessOf(con, user)
    assert not any(f(acc, "2024", "X", "01") for f in (access.canRead, access.canView, access.canPptx))


def test_image_follows_chapter(con):
    user = classUser(con)
    grant(con, user, ("2024", "X", "01"), ("2024", "X", "_00"))
    acc = access.accessOf(con, user)
    assert access.canImage(acc, "2024", "X", "01.3.jpg")
    assert not access.canImage(acc, "2024", "X", "02.1.jpg")
    assert access.canImage(acc, "2024", "X", "00.1.jpg")
    assert not access.canImage(acc, "2024", "X", "cover.png")
    auth.setAdmin(con, "admin", "admin-pass-123")
    admin = access.accessOf(con, con.execute("SELECT * FROM users WHERE role = 'admin'").fetchone())
    assert access.canImage(admin, "2024", "X", "cover.png")


def test_books_of_by_view(con):
    user = classUser(con, is_learn=0)
    grant(con, user, ("2024", "X", "01"))
    assert access.booksOf(access.accessOf(con, user), lecture=False) == {}
    assert access.booksOf(access.accessOf(con, user), lecture=True) == {("2024", "X"): frozenset({"01"})}
    with transaction(con):
        accounts.setFlags(con, user["id"], {"is_learn": 1})
    assert access.booksOf(access.accessOf(con, user), lecture=False) == {("2024", "X"): frozenset({"01"})}


def test_grants_replace(con):
    user = classUser(con)
    grant(con, user, ("2024", "X", "01"), ("2024", "X", "02"))
    grant(con, user, ("2024", "Y", "01"))
    assert accounts.grantsOf(con, user["id"]) == [("2024", "Y", "01")]
