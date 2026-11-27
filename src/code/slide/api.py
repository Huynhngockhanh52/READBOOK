"""HTTP endpoints of the Slide page: /api/slide/*. A book is addressed by its folders data/<year>/<title>/ (the same
books as Translate). Every route is admin-only, except what the "Xem" tab needs (book list, one book, a chapter's
slide list, PDF and PPTX): a class account (Account page) gets those for the chapters granted to it, the PPTX only
when "Tải PPTX" is on, through app/services/access.py. Runs (steps 1-5) go through the shared queue /api/queue with
kind "slide"."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.deps import get_con, get_settings, needAdmin, needUser
from app.config import Settings
from app.errors import Forbidden
from app.services import access
from app.services.opener import open_with_default_app
from slide import service
from slide.schemas import OpenIn

router = APIRouter(prefix="/api/slide")
BOOK = "/books/{year}/{title}"
CHAPTER = BOOK + "/chapters/{key}"
PPTX_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
NO_VIEW = "Tài khoản này chưa được xem slide"


def viewable(con: sqlite3.Connection, user: sqlite3.Row, year: str, title: str, key: str) -> access.Access:
    acc = access.accessOf(con, user)
    if not access.canView(acc, year, title, key):
        raise Forbidden(NO_VIEW)
    return acc


@router.get("/books")
def books(user: sqlite3.Row = Depends(needUser), con: sqlite3.Connection = Depends(get_con),
          settings: Settings = Depends(get_settings)):
    acc = access.accessOf(con, user)
    if acc.admin:
        return service.listForWeb(settings)
    if not acc.lecture:
        raise Forbidden(NO_VIEW)
    return service.listForClass(settings, access.booksOf(acc, lecture=True))


@router.get(BOOK)
def detail(year: str, title: str, user: sqlite3.Row = Depends(needUser), con: sqlite3.Connection = Depends(get_con),
           settings: Settings = Depends(get_settings)):
    acc = access.accessOf(con, user)
    if acc.admin:
        return service.detail(settings, year, title)
    keys = access.booksOf(acc, lecture=True).get((year, title))
    if not keys:
        raise Forbidden(NO_VIEW)
    out = service.detailForClass(settings, year, title, keys)
    if not out["chapters"]:                              # only grants on chapters that are gone
        raise Forbidden(NO_VIEW)
    return out


@router.get(CHAPTER + "/slides")
def slides(year: str, title: str, key: str, user: sqlite3.Row = Depends(needUser),
           con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    acc = viewable(con, user, year, title, key)
    out = service.slides(settings, year, title, key)
    return out if acc.admin else {k: v for k, v in out.items() if k != "template"}


@router.get(CHAPTER + "/pdf")
def pdf(year: str, title: str, key: str, user: sqlite3.Row = Depends(needUser),
        con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    viewable(con, user, year, title, key)
    # no-cache: the browser asks again each time (a 304 while the file is unchanged), so a PDF exported again shows up
    path = service.pdfFile(settings, year, title, key)
    return FileResponse(path, media_type="application/pdf", content_disposition_type="inline", filename=path.name,
                        headers={"Cache-Control": "no-cache"})


@router.get(CHAPTER + "/pptx")
def pptx(year: str, title: str, key: str, user: sqlite3.Row = Depends(needUser),
         con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    acc = viewable(con, user, year, title, key)
    if not access.canPptx(acc, year, title, key):
        raise Forbidden("Tài khoản này chưa được tải PPTX")
    path = service.pptxFile(settings, year, title, key)
    return FileResponse(path, media_type=PPTX_TYPE, filename=path.name, headers={"Cache-Control": "no-cache"})


@router.post(BOOK + "/open")
def open_file(year: str, title: str, body: OpenIn, user: sqlite3.Row = Depends(needAdmin),
              settings: Settings = Depends(get_settings)):
    path = service.openPath(settings, year, title, body.what, body.key, open_with_default_app)
    return {"opened": path.name}
