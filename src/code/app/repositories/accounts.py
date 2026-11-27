"""Queries on class accounts (accounts) and the chapters granted to them (account_chapters). Callers wrap writes in a
transaction."""
from __future__ import annotations

import sqlite3
from typing import Iterable

FLAGS = ("is_learn", "is_lecture", "can_pptx", "locked")


def accountOf(con: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM accounts WHERE user_id = ?", (user_id,)).fetchone()


def addAccount(con: sqlite3.Connection, user_id: int) -> None:
    con.execute("INSERT INTO accounts (user_id) VALUES (?)", (user_id,))


def setFlags(con: sqlite3.Connection, user_id: int, flags: dict) -> None:
    bad = set(flags) - set(FLAGS)
    if bad:
        raise ValueError(f"unknown account flags: {sorted(bad)}")
    for name, val in flags.items():                     # names come from FLAGS only, never from the request
        con.execute(f"UPDATE accounts SET {name} = ? WHERE user_id = ?", (1 if val else 0, user_id))


def grantsOf(con: sqlite3.Connection, user_id: int) -> list[tuple[str, str, str]]:
    rows = con.execute("SELECT year, title, chapter FROM account_chapters WHERE user_id = ? ORDER BY year, title, chapter",
                       (user_id,))
    return [tuple(r) for r in rows]


def setGrants(con: sqlite3.Connection, user_id: int, rows: Iterable[tuple[str, str, str]]) -> None:
    """Replace every chapter granted to the account."""
    con.execute("DELETE FROM account_chapters WHERE user_id = ?", (user_id,))
    con.executemany("INSERT OR IGNORE INTO account_chapters (user_id, year, title, chapter) VALUES (?, ?, ?, ?)",
                    [(user_id, *r) for r in rows])


def listAccounts(con: sqlite3.Connection) -> list[sqlite3.Row]:
    """Every user, with its class-account row when it has one (columns of accounts are NULL otherwise)."""
    return con.execute(
        "SELECT u.id, u.username, u.role, u.created_at, a.is_sv, a.is_learn, a.is_lecture, a.can_pptx, a.locked "
        "FROM users u LEFT JOIN accounts a ON a.user_id = u.id ORDER BY u.role = 'admin' DESC, u.username").fetchall()


def dropSessions(con: sqlite3.Connection, user_id: int) -> None:
    con.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
