"""Account endpoints: register (always a viewer), log in / out, who am I. The session lives in an HttpOnly cookie."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Request, Response

from app.api.deps import COOKIE, get_con, needUser, setCookie
from app.api.schemas import Credentials, UserOut
from app.services import auth
from app.services.access import accessOf

router = APIRouter()


@router.post("/api/auth/register", response_model=UserOut)
def register(body: Credentials, response: Response, con: sqlite3.Connection = Depends(get_con)):
    auth.register(con, body.username, body.password)
    token, user = auth.login(con, body.username, body.password)
    setCookie(response, token)
    return auth.publicUser(user, accessOf(con, user))


@router.post("/api/auth/login", response_model=UserOut)
def login(body: Credentials, response: Response, con: sqlite3.Connection = Depends(get_con)):
    token, user = auth.login(con, body.username, body.password)
    setCookie(response, token)
    return auth.publicUser(user, accessOf(con, user))


@router.post("/api/auth/logout")
def logout(request: Request, response: Response, con: sqlite3.Connection = Depends(get_con)):
    auth.logout(con, request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/api/auth/me", response_model=UserOut)
def me(user: sqlite3.Row = Depends(needUser), con: sqlite3.Connection = Depends(get_con)):
    return auth.publicUser(user, accessOf(con, user))
