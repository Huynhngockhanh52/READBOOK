"""Management (the library) HTTP endpoints under /api, plus the cover images. Accounts: app/api/auth.py.

Everybody must log in. Viewers can browse the catalogue (summaries, table of contents, learning paths) but
cannot open files, change anything or see the admin's reading status and notes; every other action, including
the tools of the admin page and editing the learning-path arrows, needs the admin account."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse

from app.config import FORMATS, Settings
from app.errors import NotFound
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.repositories import links as links_repo
from app.api.deps import get_con, get_settings, needAdmin, needUser
from app.services import auth
from management.services import fieldedit, paths, tocedit, workspace
from management.services import books as book_service
from management.services.ingest import ADDS
from management.services.startup import prepare
from management.schemas import (BookOut, BookUpdate, CustomPathIn, CustomPathOut, CustomPathPatch, JobRequest,
                                LibraryOut, LinkIn, LinkOut, OpenRequest, OpenResult, PathBookIn, PathLinkIn, PathOrderIn,
                                SyncResult)

router = APIRouter()
PRIVATE = ("note", "status", "marks", "pub_info")   # the admin's own data (reading, marks, draft notes), hidden from viewers


def forUser(book: dict, user: sqlite3.Row) -> dict:
    if user["role"] == auth.ADMIN:
        return book
    return {**book, **{k: None for k in PRIVATE}}


# ---------- library (any logged-in account) ----------

@router.get("/api/library", response_model=LibraryOut)
def library(user: sqlite3.Row = Depends(needUser), con: sqlite3.Connection = Depends(get_con),
            settings: Settings = Depends(get_settings)):
    books = [forUser(b, user) for b in books_repo.list_for_api(con)]
    return {"books": books, "fields": [dict(r) for r in fields_repo.list_all(con)],
            "links": links_repo.listLinks(con), "branch_of": paths.branchMap(con),
            "branch_by": links_repo.allBranches(con), "custom_paths": workspace.allOut(con),
            "branch_layout": links_repo.listLayout(con),
            "branch_columns": {fid: paths.parseColumns(text) for fid, text in links_repo.allColumns(con).items()},
            "field_style": fieldedit.readStyles(settings)}


@router.get("/api/books/{book_id}", response_model=BookOut)
def get_book(book_id: int, user: sqlite3.Row = Depends(needUser), con: sqlite3.Connection = Depends(get_con),
             settings: Settings = Depends(get_settings)):
    book = book_service.get_book(con, book_id)
    approved = tocedit.approvedItems(settings, book["stem"])
    if approved is not None:                     # the approved table of contents replaces the bookmarks (bỏ qua rows left out)
        book = {**book, "toc": [[i.level, i.title, i.page] for i in approved if i.kind != "bo_qua"], "toc_approved": True}
    return forUser(book, user)


@router.get("/covers/{name}")
def cover(name: str, user: sqlite3.Row = Depends(needUser), settings: Settings = Depends(get_settings)):
    path = (settings.covers_dir / name).resolve()
    if path.parent != settings.covers_dir.resolve() or not path.is_file():
        raise NotFound("Không có ảnh bìa này")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


# ---------- admin only ----------

@router.patch("/api/books/{book_id}", response_model=BookOut)
def update_book(book_id: int, body: BookUpdate, user: sqlite3.Row = Depends(needAdmin),
                con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    changes = book_service.BookChanges(**body.model_dump(exclude_unset=True))
    return book_service.update_book(con, settings, book_id, changes)


@router.post("/api/books/{book_id}/open", response_model=OpenResult)
def open_book(book_id: int, body: OpenRequest, user: sqlite3.Row = Depends(needAdmin),
              con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return {"opened": book_service.open_book(con, settings, book_id, body.format)}


@router.post("/api/sync", response_model=SyncResult)
def sync(user: sqlite3.Row = Depends(needAdmin), con: sqlite3.Connection = Depends(get_con),
         settings: Settings = Depends(get_settings)):
    return prepare(con, settings)


# ---------- admin page: tools and learning-path arrows ----------

@router.get("/api/admin/overview")
def overview(request: Request, user: sqlite3.Row = Depends(needAdmin), con: sqlite3.Connection = Depends(get_con),
             settings: Settings = Depends(get_settings)):
    inbox = settings.sources_dir / ADDS
    adds = sorted(p.name for p in inbox.iterdir()
                  if p.is_file() and p.suffix.lower().lstrip(".") in FORMATS) if inbox.is_dir() else []
    counts = con.execute("SELECT COUNT(*) AS books, SUM(COALESCE(summary, '') != '') AS summarized, "
                         "SUM(level IS NOT NULL) AS leveled, SUM(meta_by = 'ban') AS edited "
                         "FROM books WHERE missing = 0").fetchone()
    return {"adds": adds, "counts": {k: counts[k] or 0 for k in counts.keys()},
            "branches": paths.branchList(con), "job": request.app.state.tools.snapshot()}


@router.get("/api/admin/jobs")
def job_status(request: Request, user: sqlite3.Row = Depends(needAdmin)):
    return {"job": request.app.state.tools.snapshot()}


@router.post("/api/admin/jobs")
def start_job(body: JobRequest, request: Request, user: sqlite3.Row = Depends(needAdmin)):
    params = body.model_dump(exclude={"kind"})
    return {"job": request.app.state.tools.start(body.kind, params)}


@router.post("/api/admin/jobs/stop")
def stop_job(request: Request, user: sqlite3.Row = Depends(needAdmin)):
    return {"job": request.app.state.tools.stop()}


@router.post("/api/admin/links", response_model=list[LinkOut])
def add_link(body: LinkIn, user: sqlite3.Row = Depends(needAdmin), con: sqlite3.Connection = Depends(get_con),
             settings: Settings = Depends(get_settings)):
    paths.addArrow(con, settings, body.field_id, body.from_id, body.to_id, (body.note or "").strip() or None)
    return [dict(r) for r in links_repo.branchLinks(con, body.field_id)]


@router.put("/api/admin/branches/{field_id}/layout")
def branch_layout(field_id: int, body: PathOrderIn, user: sqlite3.Row = Depends(needAdmin),
                  con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    layout = paths.saveLayout(con, settings, field_id, body.book_ids, body.steps or {}, body.columns)
    return {"field_id": field_id, "layout": layout, "columns": paths.parseColumns(links_repo.branchInfo(con, field_id)["columns"])}


@router.delete("/api/admin/links/{link_id}", response_model=list[LinkOut])
def drop_link(link_id: int, user: sqlite3.Row = Depends(needAdmin), con: sqlite3.Connection = Depends(get_con),
              settings: Settings = Depends(get_settings)):
    link = links_repo.getLink(con, link_id)
    paths.dropArrow(con, settings, link_id)
    return [dict(r) for r in links_repo.branchLinks(con, link["field_id"])]


# ---------- admin page: learning paths built by hand (services/workspace.py) ----------

@router.post("/api/admin/custom-paths", response_model=CustomPathOut)
def create_custom_path(body: CustomPathIn, user: sqlite3.Row = Depends(needAdmin),
                       con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return workspace.createPath(con, settings, body.title, body.note, body.from_field)


@router.patch("/api/admin/custom-paths/{path_id}", response_model=CustomPathOut)
def update_custom_path(path_id: int, body: CustomPathPatch, user: sqlite3.Row = Depends(needAdmin),
                       con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return workspace.updatePath(con, settings, path_id, body.title, body.note)


@router.delete("/api/admin/custom-paths/{path_id}")
def delete_custom_path(path_id: int, user: sqlite3.Row = Depends(needAdmin),
                       con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    workspace.deletePath(con, settings, path_id)
    return {"ok": True}


@router.post("/api/admin/custom-paths/{path_id}/books", response_model=CustomPathOut)
def add_path_book(path_id: int, body: PathBookIn, user: sqlite3.Row = Depends(needAdmin),
                  con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return workspace.addBook(con, settings, path_id, body.book_id)


@router.delete("/api/admin/custom-paths/{path_id}/books/{book_id}", response_model=CustomPathOut)
def remove_path_book(path_id: int, book_id: int, user: sqlite3.Row = Depends(needAdmin),
                     con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return workspace.removeBook(con, settings, path_id, book_id)


@router.put("/api/admin/custom-paths/{path_id}/order", response_model=CustomPathOut)
def order_path_books(path_id: int, body: PathOrderIn, user: sqlite3.Row = Depends(needAdmin),
                     con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return workspace.reorder(con, settings, path_id, body.book_ids, body.steps, body.columns)


@router.post("/api/admin/custom-paths/{path_id}/links", response_model=CustomPathOut)
def add_path_link(path_id: int, body: PathLinkIn, user: sqlite3.Row = Depends(needAdmin),
                  con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return workspace.addLink(con, settings, path_id, body.from_id, body.to_id, body.note)


@router.delete("/api/admin/custom-paths/{path_id}/links/{link_id}", response_model=CustomPathOut)
def drop_path_link(path_id: int, link_id: int, user: sqlite3.Row = Depends(needAdmin),
                   con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    return workspace.dropLink(con, settings, path_id, link_id)
