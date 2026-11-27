"""HTTP endpoints of the Translate page: /api/translate/*. A book is addressed by its folders data/<year>/<title>/.

Every route is admin-only, except the four the "Đọc" tab needs (book list, one book, a chapter, its images): a class
account (Account page) gets them too, filtered to the chapters granted to it, through app/services/access.py.
Runs (steps 1-4) go through the shared queue /api/queue (kind "translate")."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.deps import get_con, get_settings, needAdmin, needUser
from app.config import Settings
from app.errors import Forbidden
from app.services import access
from app.services.opener import open_with_default_app
from translate import service
from translate.schemas import ChaptersIn, CreateIn, OpenIn

router = APIRouter(prefix="/api/translate")
BOOK = "/books/{year}/{title}"


NO_READ = "Tài khoản này chưa được đọc bản dịch"


def grantedKeys(acc: access.Access, year: str, title: str) -> frozenset[str]:
    keys = access.booksOf(acc, lecture=False).get((year, title))
    if not keys:
        raise Forbidden(NO_READ)
    return keys


# ---------- books ----------

@router.get("/books")
def books(user: sqlite3.Row = Depends(needUser), con: sqlite3.Connection = Depends(get_con),
          settings: Settings = Depends(get_settings)):
    acc = access.accessOf(con, user)
    if acc.admin:
        return service.listForWeb(settings)
    if not acc.learn:
        raise Forbidden(NO_READ)
    return service.listForClass(settings, access.booksOf(acc, lecture=False))


@router.post("/books")
def create(body: CreateIn, user: sqlite3.Row = Depends(needAdmin), settings: Settings = Depends(get_settings)):
    return service.createFromLibrary(settings, body.stem, body.format)


@router.get(BOOK)
def detail(year: str, title: str, user: sqlite3.Row = Depends(needUser), con: sqlite3.Connection = Depends(get_con),
           settings: Settings = Depends(get_settings)):
    acc = access.accessOf(con, user)
    if acc.admin:
        return service.detail(settings, year, title)
    out = service.detailForClass(settings, year, title, grantedKeys(acc, year, title))
    if not out["chapters"]:                              # only grants on chapters that are gone
        raise Forbidden(NO_READ)
    return out


@router.get(BOOK + "/suggest")
def suggest(year: str, title: str, user: sqlite3.Row = Depends(needAdmin), settings: Settings = Depends(get_settings)):
    return service.suggestFor(settings, year, title)


@router.get(BOOK + "/source")
def source(year: str, title: str, user: sqlite3.Row = Depends(needAdmin), settings: Settings = Depends(get_settings)):
    path = service.sourceFile(settings, year, title)
    media = "application/pdf" if path.suffix.lower() == ".pdf" else "application/epub+zip"
    return FileResponse(path, media_type=media, content_disposition_type="inline", filename=path.name,
                        headers={"Cache-Control": "private, max-age=3600"})


@router.get(BOOK + "/outline")
def book_outline(year: str, title: str, user: sqlite3.Row = Depends(needAdmin), settings: Settings = Depends(get_settings)):
    return service.outline(settings, year, title)


@router.put(BOOK + "/chapters")
def save_chapters(year: str, title: str, body: ChaptersIn, user: sqlite3.Row = Depends(needAdmin),
                  settings: Settings = Depends(get_settings)):
    return service.saveChapters(settings, year, title, [c.model_dump() for c in body.chapters])


@router.get(BOOK + "/chapters/{key}")
def chapter(year: str, title: str, key: str, user: sqlite3.Row = Depends(needUser),
            con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    acc = access.accessOf(con, user)
    if not access.canRead(acc, year, title, key):
        raise Forbidden(NO_READ)
    return service.readChapter(settings, year, title, key, raw=acc.admin)     # a class never gets the raw md/


@router.get(BOOK + "/img/{name}")
def image(year: str, title: str, name: str, user: sqlite3.Row = Depends(needUser),
          con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    if not access.canImage(access.accessOf(con, user), year, title, name):
        raise Forbidden(NO_READ)
    return FileResponse(service.imagePath(settings, year, title, name), headers={"Cache-Control": "private, max-age=300"})


@router.post(BOOK + "/chapters/{key}/review")
def review(year: str, title: str, key: str, user: sqlite3.Row = Depends(needAdmin),
           settings: Settings = Depends(get_settings)):
    return service.review(settings, year, title, key)


@router.delete(BOOK + "/chapters/{key}/review")
def unreview(year: str, title: str, key: str, user: sqlite3.Row = Depends(needAdmin),
             settings: Settings = Depends(get_settings)):
    return service.unreview(settings, year, title, key)


@router.post(BOOK + "/open")
def open_file(year: str, title: str, body: OpenIn, user: sqlite3.Row = Depends(needAdmin),
              settings: Settings = Depends(get_settings)):
    path = service.openPath(settings, year, title, body.what, body.key, open_with_default_app)
    return {"opened": path.name}
