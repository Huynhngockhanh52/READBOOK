"""Queries on accounts and login sessions."""
from __future__ import annotations

import sqlite3


def findUser(con: sqlite3.Connection, name: str) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM users WHERE username = ?", (name,)).fetchone()


def adminUser(con: sqlite3.Connection) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM users WHERE role = 'admin'").fetchone()


def addUser(con: sqlite3.Connection, name: str, pw_hash: str, role: str) -> int:
    return con.execute("INSERT INTO users (username, pw_hash, role) VALUES (?, ?, ?)",
                       (name, pw_hash, role)).lastrowid


def setPassword(con: sqlite3.Connection, user_id: int, pw_hash: str) -> None:
    con.execute("UPDATE users SET pw_hash = ? WHERE id = ?", (pw_hash, user_id))


def addSession(con: sqlite3.Connection, token: str, user_id: int, expires_at: str) -> None:
    con.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)", (token, user_id, expires_at))


def sessionUser(con: sqlite3.Connection, token: str) -> sqlite3.Row | None:
    """The account behind a session token that has not expired (a locked class account has none)."""
    return con.execute(
        "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id LEFT JOIN accounts a ON a.user_id = u.id "
        "WHERE s.token = ? AND s.expires_at > datetime('now', 'localtime') AND COALESCE(a.locked, 0) = 0",
        (token,)).fetchone()


def dropSession(con: sqlite3.Connection, token: str) -> None:
    con.execute("DELETE FROM sessions WHERE token = ?", (token,))


def purgeSessions(con: sqlite3.Connection) -> None:
    con.execute("DELETE FROM sessions WHERE expires_at <= datetime('now', 'localtime')")
