"""HTTP API của Terminology: /api/terms/* (chỉ admin).

Sổ tay: GET tạo khung chương từ mục lục nếu chưa có file; PUT / DELETE gửi kèm `hash` của file lúc tải — file đã bị
sửa ở nơi khác thì trả 409 và không ghi. Tra cứu, bản đồ, gộp / không gộp, nhật ký đọc terminology.db và các file
trong data/terminology/. Mở sách: trả file PDF (trình duyệt tự nhảy tới #page=N).
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import asdict
from pathlib import Path

import pymupdf
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.api.deps import get_settings, needAdmin
from app.config import Settings
from app.errors import InvalidInput, NotFound
from management.services import tocedit
from terminology.aifilter import readProposal
from terminology.changelog import fold, logChange, readLog
from terminology.db import openDb
from terminology.extract import chapterOf, pageMap
from terminology.keys import aliasForms, normKey
from terminology.merge import mergeAll, saveMerge, saveSplit
from terminology.notes import dropEntry, fillKeys, makeSkeleton, normStatus, parseNotes, setEntry
from terminology.paths import TermPaths, readText, writeAtomic
from terminology.termfile import SECTIONS, parseTerm
from terminology.scope import bookFile, booksOf, fieldTree
from terminology.sync import sha1, syncNotes

router = APIRouter(prefix="/api/terms", dependencies=[Depends(needAdmin)])
EDITABLE = ("page", "category", "status", "definition")
STATUS_ORDER = {"NON": 0, "CHUA": 1, "HIEU": 2}
STALE = "File vừa được sửa ở nơi khác, tải lại"
GONE = "File sổ tay không còn (đã xoá hay đổi tên?), tải lại"
FILTER_CHAPTER = "AI đề xuất"                       # the chapter that takes the terms accepted from an AI filter
INDEX_CACHE: dict[str, tuple] = {}        # index JSON path -> (mtime, how, entries)
BACK_MATTER = {"index", "bibliography", "references", "about the author", "about the authors", "colophon"}


class NoteIn(BaseModel):
    hash: str = Field(..., max_length=64)
    chapter: str = Field(..., max_length=300)
    name: str = Field(..., max_length=300)
    old: str | None = Field(None, max_length=300)
    fields: dict[str, str] = Field(default_factory=dict)


class MergeIn(BaseModel):
    alias: str = Field(..., max_length=300)
    target: str = Field(..., max_length=300)


class SplitIn(BaseModel):
    a: str = Field(..., max_length=300)
    b: str = Field(..., max_length=300)


def pathsOf(settings: Settings) -> TermPaths:
    return TermPaths(settings.term_dir).make()


def libraryBook(settings: Settings, stem: str) -> dict:
    hit = next((b for b in booksOf(settings.db_path, None) if b["stem"] == stem), None)
    if hit is None:
        raise NotFound(f"Không có sách: {stem}")
    return hit


def ensureNotes(settings: Settings, p: TermPaths, stem: str) -> Path:
    book = libraryBook(settings, stem)
    f = p.notes / f"{stem}.md"
    if not f.is_file():
        chapters: list[str] = []
        approved = tocedit.approvedItems(settings, stem)          # Mục lục đã duyệt wins over the PDF bookmarks
        src = None if approved is not None else bookFile(settings.sources_dir, book["files"])
        if approved is not None:
            chapters = tocedit.chapters(approved)
        if src is not None:
            with pymupdf.open(src) as doc:
                chapters = [t for _, t in chapterOf(doc.get_toc()) if t.strip().lower() not in BACK_MATTER]
        writeAtomic(f, makeSkeleton(stem, chapters))
        logChange(p, "notes", stem, "TẠO SỔ", f"{len(chapters)} chương từ {"mục lục đã duyệt" if approved is not None else "mục lục"}")
    return f


def notePayload(p: TermPaths, f: Path, warn: list[str] | None = None) -> dict:
    text = readText(f)
    nb = parseNotes(text)
    return {"book_id": nb.book_id, "chapters": nb.chapters, "entries": [asdict(e) for e in nb.entries],
            "dups": nb.dups, "hash": sha1(text), "warn": warn or []}


def syncOnly(p: TermPaths, stem: str) -> list[str]:
    """Đồng bộ một sổ vào DB; lỗi (DB bận quá lâu…) trả về để trang báo, file đã ghi vẫn là nguồn."""
    con = openDb(p.db_file)
    try:
        return syncNotes(p, con, only=[stem])["errors"]
    finally:
        con.close()


def notesFile(settings: Settings, p: TermPaths, stem: str) -> Path:
    """File sổ tay đã có (PUT / DELETE không tạo khung mới: file biến mất thì 409)."""
    libraryBook(settings, stem)
    f = p.notes / f"{stem}.md"
    if not f.is_file():
        raise HTTPException(status_code=409, detail=GONE)
    return f


def indexInfo(path: Path) -> tuple:
    """(how, entries) of an index JSON, parsed once per file version."""
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return None, 0
    hit = INDEX_CACHE.get(str(path))
    if hit and hit[0] == mtime:
        return hit[1], hit[2]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        info = (data.get("how"), len(data.get("entries") or []))
    except (OSError, ValueError):
        info = (None, 0)
    INDEX_CACHE[str(path)] = (mtime, *info)
    return info


@router.get("/fields")
def fields(settings: Settings = Depends(get_settings)):
    return fieldTree(settings.db_path)


@router.get("/books")
def bookList(field: int | None = None, settings: Settings = Depends(get_settings)):
    p = pathsOf(settings)
    con = openDb(p.db_file)
    try:
        counts = {r["book"]: (r["n"], r["chua"]) for r in con.execute(
            "SELECT book, COUNT(*) AS n, SUM(status = 'CHUA') AS chua FROM mentions WHERE source = 'note' GROUP BY book")}
    finally:
        con.close()
    out = []
    for b in booksOf(settings.db_path, field):
        how, n = indexInfo(p.index / f"{b['stem']}.json")
        notes_n, chua = counts.get(b["stem"], (0, 0))
        out.append({**b, "index": how, "entries": n, "txt": (p.index / f"{b['stem']}.txt").is_file(),
                    "notes": notes_n, "chua": chua or 0})
    return out


@router.get("/notes/{stem}")
def getNotes(stem: str, settings: Settings = Depends(get_settings)):
    p = pathsOf(settings)
    f = ensureNotes(settings, p, stem)
    return notePayload(p, f, syncOnly(p, stem))


@router.put("/notes/{stem}")
def putNote(stem: str, body: NoteIn, settings: Settings = Depends(get_settings)):
    p = pathsOf(settings)
    name, chapter = body.name.strip(), body.chapter.strip()
    if not name or "\n" in name or "\n" in chapter or (body.old is None and not chapter):
        raise InvalidInput("Tên mục không được trống; mục mới cần chương; không xuống dòng")
    bad = set(body.fields) - set(EDITABLE)
    if bad:
        raise InvalidInput(f"Trường không hợp lệ: {', '.join(sorted(bad))}")
    vals = {k: str(v) for k, v in body.fields.items()}
    if "status" in vals:
        vals["status"] = normStatus(vals["status"])
    f = notesFile(settings, p, stem)
    text = readText(f)
    if sha1(text) != body.hash:
        raise HTTPException(status_code=409, detail=STALE)
    renamed = body.old is None or normKey(body.old) != normKey(name)
    if renamed and any(normKey(e.name) == normKey(name) for e in parseNotes(text).entries):
        raise InvalidInput(f"Đã có mục “{name}” trong sổ này: sửa mục đó thay vì thêm mới")
    new, _ = fillKeys(setEntry(text, chapter, name, vals, old=body.old))
    writeAtomic(f, new)
    if body.old and normKey(body.old) != normKey(name):
        logChange(p, "notes", stem, chapter, f"{body.old} → {name}", "ĐỔI TÊN (trong app)")
    return notePayload(p, f, syncOnly(p, stem))


@router.delete("/notes/{stem}")
def deleteNote(stem: str, name: str, hash: str, settings: Settings = Depends(get_settings)):
    """`name` đi theo query (?name=…): tên như CI/CD, TCP/IP có dấu / không đặt được trong đường dẫn."""
    p = pathsOf(settings)
    f = notesFile(settings, p, stem)
    text = readText(f)
    if sha1(text) != hash:
        raise HTTPException(status_code=409, detail=STALE)
    writeAtomic(f, dropEntry(text, name))
    return notePayload(p, f, syncOnly(p, stem))


class AcceptIn(BaseModel):
    names: list[str] = Field(..., max_length=300)
    chapter: str = Field(FILTER_CHAPTER, min_length=1, max_length=200)


@router.get("/filter/{stem}")
def getFilter(stem: str, settings: Settings = Depends(get_settings)):
    """Đề xuất của AI lọc thuật ngữ (bước f) cho cuốn `stem`, mỗi mục kèm in_notes (đã có trong sổ tay chưa)."""
    p = pathsOf(settings)
    libraryBook(settings, stem)
    prop = readProposal(p, stem) or {"book": stem, "terms": [], "at": None}
    f = p.notes / f"{stem}.md"
    have = knownForms(parseNotes(readText(f)).entries) if f.is_file() else set()
    for t in prop["terms"]:
        t["in_notes"] = bool(set(aliasForms(t["name"])) & have)
    return prop


def knownForms(entries) -> set[str]:
    """Every form of the notebook's names ("MCP (Model Context Protocol)" also stands for "Model Context Protocol (MCP)")."""
    return {f for e in entries for f in aliasForms(e.name)}


@router.post("/filter/{stem}/accept")
def acceptFilter(stem: str, body: AcceptIn, settings: Settings = Depends(get_settings)):
    """Ghi các mục đề xuất được chọn vào sổ tay của cuốn (chương "AI đề xuất"; trang, nhóm như AI đề xuất); mục đã có thì
    bỏ qua. Trả lại sổ tay như GET /notes, thêm `added`."""
    p = pathsOf(settings)
    f = ensureNotes(settings, p, stem)
    want = {normKey(n) for n in body.names}
    text = readText(f)
    have = knownForms(parseNotes(text).entries)
    added = []
    for t in (readProposal(p, stem) or {}).get("terms", []):
        forms = set(aliasForms(t["name"]))
        if normKey(t["name"]) in want and not forms & have:
            fields = {name: str(v) for name, v in (("page", t.get("page")), ("category", t.get("category"))) if v}
            text = setEntry(text, body.chapter.strip(), t["name"], fields)
            have |= forms
            added.append(t["name"])
    if added:
        text, _ = fillKeys(text)
        writeAtomic(f, text)
        logChange(p, "notes", stem, body.chapter.strip(), f"{len(added)} mục: {', '.join(added)[:500]}", "THÊM MỤC (từ đề xuất AI lọc)")
    return {**notePayload(p, f, syncOnly(p, stem)), "added": added}


def scopeStems(settings: Settings, field: int | None) -> list[str] | None:
    return None if field is None else [b["stem"] for b in booksOf(settings.db_path, field)]


@router.get("/list")
def termList(field: int | None = None, q: str = "", source: str = "", status: str = "", book: str = "",
             limit: int = 500, settings: Settings = Depends(get_settings)):
    p = pathsOf(settings)
    stems = scopeStems(settings, field)
    where, args = [], []
    if stems is not None:
        where.append("m.book IN (SELECT value FROM json_each(?))")
        args.append(json.dumps(stems))
    sql = ("SELECT t.key, t.name, t.category, COUNT(DISTINCT m.book) AS books, GROUP_CONCAT(DISTINCT m.source) AS sources, "
           "MAX(CASE WHEN m.source = 'note' THEN CASE COALESCE(m.status, 'NON') WHEN 'HIEU' THEN 2 WHEN 'CHUA' THEN 1 ELSE 0 END END) AS st, "
           "MAX(m.book = ?) AS has_book FROM mentions m JOIN terms t ON t.key = m.key "
           + ("WHERE " + " AND ".join(where) + " " if where else "") + "GROUP BY t.key")
    con = openDb(p.db_file)
    try:
        rows = con.execute(sql, [book, *args]).fetchall()
        aliases: dict[str, list[str]] = {}
        if q.strip():
            for r in con.execute("SELECT alias, key FROM aliases"):
                aliases.setdefault(r["key"], []).append(r["alias"])
    finally:
        con.close()
    levels = {0: "NON", 1: "CHUA", 2: "HIEU"}
    pages = pageKeys(p)
    want_q, want_k = fold(q.strip()), normKey(q.strip())
    out = []
    for r in rows:
        srcs = sorted(set((r["sources"] or "").split(",")) - {""})
        st = levels.get(r["st"]) if r["st"] is not None else None
        if source and source not in srcs:
            continue
        if status and st != status.upper():
            continue
        if book and not r["has_book"]:
            continue
        if want_q and want_q not in fold(r["name"]) and not any(want_k in a for a in aliases.get(r["key"], [])):
            continue
        out.append({"key": r["key"], "name": r["name"], "category": r["category"], "books": r["books"], "sources": srcs,
                    "status": st, "page": r["key"] in pages})
    out.sort(key=lambda t: (-t["books"], fold(t["name"])))
    return out[:max(1, min(limit, 5000))]


@router.get("/item/{key}")
def termItem(key: str, settings: Settings = Depends(get_settings)):
    p = pathsOf(settings)
    titles = {b["stem"]: b["title"] for b in booksOf(settings.db_path, None)}
    con = openDb(p.db_file)
    try:
        t = con.execute("SELECT key, name, category FROM terms WHERE key = ?", (key,)).fetchone()
        if t is None:
            raise NotFound("Không có thuật ngữ này")
        names = {r["key"]: r["name"] for r in con.execute("SELECT key, name FROM terms")}
        mentions = [{"book": r["book"], "title": titles.get(r["book"], r["book"]), "chapter": r["chapter"],
                     "page": r["page"], "pdf": r["pdf"], "source": r["source"], "status": r["status"],
                     "parent": names.get(r["parent"]) if r["parent"] else None}
                    for r in con.execute("SELECT * FROM mentions WHERE key = ? ORDER BY book, page", (key,))]
        links = []
        for r in con.execute("SELECT a, b, type, weight FROM links WHERE a = ? OR b = ?", (key, key)):
            other = r["b"] if r["a"] == key else r["a"]
            links.append({"key": other, "name": names.get(other, other), "type": r["type"], "weight": r["weight"],
                          "dir": "out" if r["a"] == key else "in"})
        path, cur = [], key
        for _ in range(5):
            up = con.execute("SELECT a FROM links WHERE b = ? AND type = 'sub' ORDER BY a LIMIT 1", (cur,)).fetchone()
            if up is None or up["a"] in path or up["a"] == key:
                break
            path.insert(0, names.get(up["a"], up["a"]))
            cur = up["a"]
        aliases = sorted({r["name"] or r["alias"] for r in con.execute("SELECT alias, name FROM aliases WHERE key = ?", (key,))},
                         key=fold)
    finally:
        con.close()
    return {"key": key, "name": t["name"], "category": t["category"], "aliases": aliases, "mentions": mentions,
            "links": links, "path": path, "page": key in pageKeys(p)}


KEY_RE = re.compile(r"^[0-9a-f]{10}$")


def pageKeys(p: TermPaths) -> set[str]:
    """Keys that have a study page (terms/<key>.md, written by step 4)."""
    return {f.stem for f in p.terms.glob("*.md")} if p.terms.is_dir() else set()


@router.get("/pages")
def termPages(settings: Settings = Depends(get_settings)):
    """Every study page: key, name, category, scope (from the front matter of terms/<key>.md)."""
    p = pathsOf(settings)
    out = []
    for f in sorted(p.terms.glob("*.md")) if p.terms.is_dir() else []:
        meta, _ = parseTerm(readText(f))
        out.append({"key": f.stem, "name": meta.get("name", f.stem), "category": meta.get("category", ""), "scope": meta.get("scope", ""),
                    "learn": meta.get("learn", "")})
    return sorted(out, key=lambda r: fold(r["name"]))


@router.get("/page/{key}")
def termPage(key: str, settings: Settings = Depends(get_settings)):
    """The study page of a term: front matter and its sections in the fixed order of the design."""
    if not KEY_RE.match(key):
        raise NotFound("Không có thuật ngữ này")
    f = pathsOf(settings).terms / f"{key}.md"
    if not f.is_file():
        return {"key": key, "exists": False}
    meta, sec = parseTerm(readText(f))
    return {"key": key, "exists": True, "meta": meta,
            "sections": [{"key": k, "title": t, "text": sec[k]} for k, t in SECTIONS if sec.get(k)]}


@router.get("/graph")
def graph(field: int | None = None, min_books: int = 1, settings: Settings = Depends(get_settings)):
    p = pathsOf(settings)
    tree = fieldTree(settings.db_path)
    stems = scopeStems(settings, field)
    scope = set(stems) if stems is not None else None
    con = openDb(p.db_file)
    try:
        per: dict[str, set[str]] = {}
        for r in con.execute("SELECT key, book FROM mentions"):
            if scope is None or r["book"] in scope:
                per.setdefault(r["key"], set()).add(r["book"])
        names = {r["key"]: (r["name"], r["category"]) for r in con.execute("SELECT key, name, category FROM terms")}
        links = [dict(r) for r in con.execute("SELECT a, b, type, weight FROM links")]
    finally:
        con.close()
    keys = sorted((k for k, b in per.items() if len(b) >= max(1, min_books)), key=lambda k: (-len(per[k]), k))[:600]
    keep = set(keys)
    links = [ln for ln in links if ln["a"] in keep and ln["b"] in keep]
    parent: dict[str, str] = {}
    for ln in links:
        if ln["type"] == "sub":
            parent.setdefault(ln["b"], ln["a"])
    kids = [f for f in tree if f["parent"] == field] if field is not None else [f for f in tree if f["depth"] == 1]
    kid_books = {f["id"]: {b["stem"] for b in booksOf(settings.db_path, f["id"])} for f in kids}
    total = len(scope) if scope is not None else len(booksOf(settings.db_path, None))
    top = max(2, min(14, math.ceil(0.28 * total)))
    nodes, used = [], {}
    for k in keys:
        counts = [(len(per[k] & kid_books[f["id"]]), -n, f["id"]) for n, f in enumerate(kids)]
        best = max(counts) if counts else (0, 0, "other")
        cid = best[2] if best[0] > 0 else "other"
        used[cid] = used.get(cid, 0) + 1
        lvl = 3 if k in parent and parent[k] in parent else 2 if k in parent else 1 if len(per[k]) >= top else 2
        nodes.append({"key": k, "name": names.get(k, (k, None))[0], "category": names.get(k, (k, None))[1],
                      "books": len(per[k]), "cluster": cid, "level": lvl})
    order = [f["id"] for f in kids if f["id"] in used]
    if len(order) > 8:
        big = set(sorted(order, key=lambda c: -used[c])[:8])
        for n in nodes:
            if n["cluster"] not in big:
                n["cluster"] = "other"
        order = [c for c in order if c in big]
    label = {f["id"]: f["name"] for f in kids}
    clusters = [{"id": c, "name": label[c]} for c in order]
    if any(n["cluster"] == "other" for n in nodes):
        clusters.append({"id": "other", "name": "Khác"})
    return {"nodes": nodes, "links": links, "clusters": clusters}


@router.post("/merge")
def merge(body: MergeIn, settings: Settings = Depends(get_settings)):
    if not body.alias.strip() or normKey(body.alias) == normKey(body.target):
        raise InvalidInput("Chọn hai thuật ngữ khác nhau để gộp")
    p = pathsOf(settings)
    saveMerge(p, body.alias.strip(), body.target.strip())
    return mergeAll(p)


@router.post("/khonggop")
def khongGop(body: SplitIn, settings: Settings = Depends(get_settings)):
    if not body.a.strip() or normKey(body.a) == normKey(body.b):
        raise InvalidInput("Chọn hai thuật ngữ khác nhau")
    p = pathsOf(settings)
    saveSplit(p, body.a.strip(), body.b.strip())
    return mergeAll(p)


@router.get("/stats")
def stats(settings: Settings = Depends(get_settings)):
    """The numbers of the Terminology title card: terms, mentions, books with terms, notebooks, links."""
    con = openDb(pathsOf(settings).db_file)
    try:
        one = lambda sql: con.execute(sql).fetchone()[0]
        return {"terms": one("SELECT COUNT(*) FROM terms"), "mentions": one("SELECT COUNT(*) FROM mentions"),
                "books": one("SELECT COUNT(DISTINCT book) FROM mentions"),
                "notes": one("SELECT COUNT(DISTINCT book) FROM mentions WHERE source = 'note'"),
                "links": one("SELECT COUNT(*) FROM links"), "pages": len(pageKeys(pathsOf(settings)))}
    finally:
        con.close()


@router.get("/log")
def changeLog(q: str = "", limit: int = 300, settings: Settings = Depends(get_settings)):
    return readLog(pathsOf(settings), q=q, limit=max(1, min(limit, 2000)))


@router.get("/open")
def openBook(book: str, page: int = 0, settings: Settings = Depends(get_settings)):
    src = bookFile(settings.sources_dir, libraryBook(settings, book)["files"])
    if src is None:
        raise NotFound(f"Không thấy file sách: {book}")
    if src.suffix.lower() != ".pdf":
        raise HTTPException(status_code=415, detail="Sách EPUB chưa mở được theo trang (giai đoạn C)")
    return FileResponse(src, media_type="application/pdf", content_disposition_type="inline", filename=src.name,
                        headers={"Cache-Control": "private, max-age=3600"})


@router.get("/where")
def where(book: str, label: int, settings: Settings = Depends(get_settings)):
    """Trang in `label` (sổ tay ghi trang in) -> chỉ số trang trong file PDF, để mở #page=N."""
    src = bookFile(settings.sources_dir, libraryBook(settings, book)["files"])
    if src is None or src.suffix.lower() != ".pdf":
        return {"pdf": None}
    with pymupdf.open(src) as doc:
        return {"pdf": pageMap(doc)(label)}
