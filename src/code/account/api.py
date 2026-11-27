"""HTTP endpoints của trang Account: /api/account/*. Mọi route chỉ admin dùng."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends

from account import service
from account.schemas import FlagsIn, GrantsIn, NewClassIn, PasswordIn
from app.api.deps import get_con, get_settings, needAdmin
from app.config import Settings

router = APIRouter(prefix="/api/account")
ONE = "/accounts/{user_id}"


@router.get("/accounts")
def accounts(user: sqlite3.Row = Depends(needAdmin), con: sqlite3.Connection = Depends(get_con),
             settings: Settings = Depends(get_settings)):
    return service.listAll(con, settings)


@router.post("/accounts")
def create(body: NewClassIn, user: sqlite3.Row = Depends(needAdmin), con: sqlite3.Connection = Depends(get_con),
           settings: Settings = Depends(get_settings)):
    return service.create(con, settings, body.username, body.password)


@router.patch(ONE)
def patch(user_id: int, body: FlagsIn, user: sqlite3.Row = Depends(needAdmin),
          con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return service.patch(con, settings, user_id, body.model_dump(exclude_none=True))


@router.put(ONE + "/password")
def password(user_id: int, body: PasswordIn, user: sqlite3.Row = Depends(needAdmin),
             con: sqlite3.Connection = Depends(get_con)):
    service.setPassword(con, user_id, body.password)
    return {"ok": True}


@router.delete(ONE)
def delete(user_id: int, user: sqlite3.Row = Depends(needAdmin), con: sqlite3.Connection = Depends(get_con)):
    service.delete(con, user_id)
    return {"ok": True}


@router.get(ONE + "/chapters")
def chapters(user_id: int, user: sqlite3.Row = Depends(needAdmin), con: sqlite3.Connection = Depends(get_con),
             settings: Settings = Depends(get_settings)):
    return service.grantsOf(con, settings, user_id)


@router.put(ONE + "/chapters")
def set_chapters(user_id: int, body: GrantsIn, user: sqlite3.Row = Depends(needAdmin),
                 con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return service.setGrants(con, settings, user_id, [c.model_dump() for c in body.chapters])


@router.get("/catalog")
def catalog(user: sqlite3.Row = Depends(needAdmin), settings: Settings = Depends(get_settings)):
    return service.catalog(settings)
