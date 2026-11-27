"""FastAPI dependencies shared by the routers of every function (Management, Translate, ...): the settings, one
database connection per request, the logged-in account (needUser), the admin check (needAdmin), the session cookie."""
from __future__ import annotations

import sqlite3

from fastapi import Depends, Request, Response

from app.config import Settings
from app.services import auth

COOKIE = "lib_session"


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_con(request: Request):
    con = request.app.state.connect()
    try:
        yield con
    finally:
        con.close()


def needUser(request: Request, con: sqlite3.Connection = Depends(get_con)) -> sqlite3.Row:
    return auth.userFrom(con, request.cookies.get(COOKIE))


def needAdmin(user: sqlite3.Row = Depends(needUser)) -> sqlite3.Row:
    auth.needAdmin(user)
    return user


def setCookie(response: Response, token: str) -> None:
    response.set_cookie(COOKIE, token, max_age=auth.SESSION_DAYS * 86400, httponly=True, samesite="lax", path="/")
