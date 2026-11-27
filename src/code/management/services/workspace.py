"""Learning paths the admin builds by hand in the path workspace (admin page), next to the LLM path of each branch.

A custom path has a title, any books from any field, and arrows "read A before B" between its books.
Like the summaries and the branch paths, the Markdown file is the source of truth:

    data/paths/custom/<slug>.md
    ---
    title: Lộ trình pentest của tôi
    by: ban
    date: 2026-11-14 01:00
    ---
    # Lộ trình pentest của tôi
    ## Ghi chú
    (optional)
    ## Sách
    - Linux Basics for Hackers (2019)
    - Black Hat Bash (2024)
    ## Lộ trình
    - Linux Basics for Hackers (2019) -> Black Hat Bash (2024): nền Linux trước

Every change made in the app rewrites the file; files edited outside the app are read on start / rescan.
A book's level is not stored here: moving a book to another level column changes the book itself
(services/books.update_book, which marks it as edited by hand).
"""
from __future__ import annotations

import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from app.config import Settings
from app.db import transaction
from app.errors import InvalidInput, NotFound
from management.repositories import books as books_repo
from management.repositories import custom_paths as repo
from management.repositories import links as links_repo
from management.services import paths
from management.services.summary import bullets, parseMd, textHash

FOLDER = "custom"
H_NOTE, H_BOOKS = "Ghi chú", "Sách"
MAX_TITLE = 120


def folderOf(settings: Settings) -> Path:
    return settings.data_dir / "paths" / FOLDER


def slugOf(title: str) -> str:
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", title)
    text = re.sub(r"\s+", " ", text).strip(" .")
    return text[:80] or "Lộ trình"


def freeSlug(con: sqlite3.Connection, settings: Settings, title: str) -> str:
    base, n = slugOf(title), 1
    slug = base
    while repo.findBySlug(con, slug) or (folderOf(settings) / f"{slug}.md").exists():
        n += 1
        slug = f"{base} ({n})"
    return slug


def cleanTitle(title: str) -> str:
    title = (title or "").strip()
    if not title:
        raise InvalidInput("Lộ trình cần có tên")
    return title[:MAX_TITLE]


# ---------- data out ----------

def pathOut(con: sqlite3.Connection, path_id: int) -> dict:
    row = repo.getPath(con, path_id)
    if row is None:
        raise NotFound(f"Không có lộ trình #{path_id}")
    return {"id": row["id"], "title": row["title"], "note": row["note"], "slug": row["slug"],
            "books": repo.bookIds(con, path_id), "steps": repo.bookSteps(con, path_id),
            "columns": paths.parseColumns(row["columns"]),
            "links": [dict(r) for r in repo.links(con, path_id)]}


def allOut(con: sqlite3.Connection) -> list[dict]:
    return [pathOut(con, r["id"]) for r in repo.listPaths(con)]


# ---------- Markdown ----------

def renderMd(title: str, note: str | None, stems: list[str], edges: list[tuple[str, str, str | None]],
             steps: dict[str, int] | None = None, columns: str | None = None) -> str:
    lines = ["---", f"title: {title}", "by: ban", *([f"columns: {columns}"] if columns else []),
             f"date: {datetime.now():%Y-%m-%d %H:%M}", "---", "", f"# {title}", ""]
    if note:
        lines += [f"## {H_NOTE}", note.strip(), ""]
    lines += [f"## {H_BOOKS}", *[paths.stepLine(s, (steps or {}).get(s, 0)) for s in stems], "", f"## {paths.H_PATH}"]
    lines += [f"- {a} -> {b}" + (f": {n}" if n else "") for a, b, n in edges]
    return "\n".join(lines) + "\n"


def saveMd(con: sqlite3.Connection, settings: Settings, path_id: int) -> None:
    """Write a path's current books and arrows to its file."""
    row = repo.getPath(con, path_id)
    stems = {r["id"]: r["stem"] for r in con.execute("SELECT id, stem FROM books")}
    edges = [(stems[r["from_id"]], stems[r["to_id"]], r["note"]) for r in repo.links(con, path_id)]
    steps = {stems[b]: s for b, s in repo.bookSteps(con, path_id).items()}
    text = renderMd(row["title"], row["note"], [stems[b] for b in repo.bookIds(con, path_id)], edges, steps,
                    row["columns"])
    folderOf(settings).mkdir(parents=True, exist_ok=True)
    (folderOf(settings) / f"{row['slug']}.md").write_text(text, encoding="utf-8", newline="\n")
    repo.setHash(con, path_id, textHash(text))


def readMd(con: sqlite3.Connection, text: str, fallback: str) -> tuple[str, str | None, list[int], list[tuple], dict]:
    """(title, note, book ids, arrows, {book id: column}) of a path file; unknown books are skipped.
    The lane columns (front matter "columns:") are read by importAll."""
    meta, parts = parseMd(text)
    title = meta.get("title") or fallback
    placed = paths.readSteps(con, parts.get(H_BOOKS, ""))
    ids: list[int] = [b for b, _ in placed]
    steps = {b: s for b, s in placed if s > 0}
    edges = []
    for line in parts.get(paths.H_PATH, "").splitlines():
        m = paths.STEM_EDGE.match(line.strip())
        a = books_repo.find_by_stem(con, m[1]) if m else None
        b = books_repo.find_by_stem(con, m[2]) if m else None
        if a and b:
            edges.append((a["id"], b["id"], (m[3] or "").strip()[:120] or None))
            ids += [a["id"], b["id"]]
    return title[:MAX_TITLE], parts.get(H_NOTE) or None, list(dict.fromkeys(ids)), paths.dropCycles(edges), steps


def importAll(con: sqlite3.Connection, settings: Settings, log=lambda _: None) -> int:
    """Read every changed file in data/paths/custom; forget paths whose file was deleted."""
    adoptLegacy(con, settings, log)
    folder = folderOf(settings)
    files = {f.stem: f for f in sorted(folder.glob("*.md"))} if folder.is_dir() else {}
    done = 0
    with transaction(con):
        for row in repo.listPaths(con):
            if row["slug"] not in files:
                repo.deletePath(con, row["id"])
        for slug, file in files.items():
            text = file.read_text(encoding="utf-8")
            row = repo.findBySlug(con, slug)
            if row and row["md_hash"] == textHash(text):
                continue
            title, note, ids, edges, steps = readMd(con, text, slug)
            path_id = row["id"] if row else repo.createPath(con, slug, title, note)
            repo.updatePath(con, path_id, title, note)
            repo.setBooks(con, path_id, ids, steps)
            repo.setColumns(con, path_id, paths.columnsText(paths.parseColumns(parseMd(text)[0].get("columns"))))
            repo.replaceLinks(con, path_id, edges)
            repo.setHash(con, path_id, textHash(text))
            done += 1
    if done:
        log(f"Nhập {done} lộ trình riêng từ data/paths/{FOLDER}")
    return done


def adoptLegacy(con: sqlite3.Connection, settings: Settings, log=lambda _: None) -> int:
    """Hand-made branch paths kept aside by `retaxonomy` (data/paths/_legacy) become custom paths, once."""
    legacy = settings.data_dir / "paths" / "_legacy"
    if not legacy.is_dir():
        return 0
    done = 0
    for file in sorted(legacy.glob("*.md")):
        text = file.read_text(encoding="utf-8")
        meta, _ = parseMd(text)
        field = meta.get("field") or file.stem
        title = f"{field.split('/')[-1]} (chỉnh tay trên cây lĩnh vực cũ)"
        _, _, ids, edges, _ = readMd(con, text, title)
        stems = {r["id"]: r["stem"] for r in con.execute("SELECT id, stem FROM books")}
        slug = freeSlug(con, settings, title)
        folderOf(settings).mkdir(parents=True, exist_ok=True)
        (folderOf(settings) / f"{slug}.md").write_text(
            renderMd(title, f"Chuyển từ lộ trình nhánh cũ \"{field}\".", [stems[i] for i in ids],
                     [(stems[a], stems[b], n) for a, b, n in edges]), encoding="utf-8", newline="\n")
        (legacy / "adopted").mkdir(exist_ok=True)
        shutil.move(str(file), legacy / "adopted" / file.name)
        done += 1
    if done:
        log(f"Chuyển {done} lộ trình chỉnh tay cũ thành lộ trình riêng")
    return done


# ---------- changes from the admin page ----------

def createPath(con: sqlite3.Connection, settings: Settings, title: str, note: str | None = None,
               from_field: int | None = None) -> dict:
    """A new path, empty or copied from a branch's books and arrows (from_field)."""
    title = cleanTitle(title)
    with transaction(con):
        path_id = repo.createPath(con, freeSlug(con, settings, title), title, (note or "").strip() or None)
        if from_field is not None:
            books = paths.branchBooks(con, from_field)
            if not books:
                raise InvalidInput("Nhánh này chưa có sách")
            placed = {r["book_id"]: r for r in links_repo.branchLayout(con, from_field)}
            order = sorted(books, key=lambda b: (placed[b["id"]]["sort"] if b["id"] in placed else 10**6, b["title"]))
            repo.setBooks(con, path_id, [b["id"] for b in order],
                          {b: r["step"] for b, r in placed.items() if r["step"] > 0})
            info = links_repo.branchInfo(con, from_field)
            repo.setColumns(con, path_id, info["columns"] if info else None)
            repo.replaceLinks(con, path_id, [(r["from_id"], r["to_id"], r["note"])
                                             for r in links_repo.branchLinks(con, from_field)])
        saveMd(con, settings, path_id)
    return pathOut(con, path_id)


def updatePath(con: sqlite3.Connection, settings: Settings, path_id: int, title: str, note: str | None) -> dict:
    pathOut(con, path_id)
    with transaction(con):
        repo.updatePath(con, path_id, cleanTitle(title), (note or "").strip() or None)
        saveMd(con, settings, path_id)
    return pathOut(con, path_id)


def deletePath(con: sqlite3.Connection, settings: Settings, path_id: int) -> None:
    """Forget a path; its file goes to data/backup/deleted_paths (never deleted outright)."""
    row = repo.getPath(con, path_id)
    if row is None:
        raise NotFound(f"Không có lộ trình #{path_id}")
    file = folderOf(settings) / f"{row['slug']}.md"
    if file.exists():
        target = settings.data_dir / "backup" / "deleted_paths"
        target.mkdir(parents=True, exist_ok=True)
        shutil.move(str(file), target / f"{row['slug']} {datetime.now():%Y-%m-%d_%H%M%S}.md")
    with transaction(con):
        repo.deletePath(con, path_id)


def addBook(con: sqlite3.Connection, settings: Settings, path_id: int, book_id: int) -> dict:
    pathOut(con, path_id)
    if books_repo.get(con, book_id) is None:
        raise NotFound(f"Không có sách #{book_id}")
    with transaction(con):
        repo.addBook(con, path_id, book_id)
        saveMd(con, settings, path_id)
    return pathOut(con, path_id)


def removeBook(con: sqlite3.Connection, settings: Settings, path_id: int, book_id: int) -> dict:
    pathOut(con, path_id)
    with transaction(con):
        repo.removeBook(con, path_id, book_id)
        saveMd(con, settings, path_id)
    return pathOut(con, path_id)


def reorder(con: sqlite3.Connection, settings: Settings, path_id: int, book_ids: list[int],
            steps: dict[int, int] | None = None, columns: dict[str, int] | None = None) -> dict:
    """Save the order of the books, their column inside each level and the lane columns (None keeps them)."""
    data = pathOut(con, path_id)
    if sorted(book_ids) != sorted(data["books"]):
        raise InvalidInput("Danh sách sách không khớp với lộ trình, hãy tải lại trang")
    with transaction(con):
        repo.setBooks(con, path_id, book_ids, data["steps"] if steps is None else steps)
        if columns is not None:
            repo.setColumns(con, path_id, paths.columnsText(columns))
        saveMd(con, settings, path_id)
    return pathOut(con, path_id)


def addLink(con: sqlite3.Connection, settings: Settings, path_id: int, from_id: int, to_id: int,
            note: str | None) -> dict:
    data = pathOut(con, path_id)
    if from_id not in data["books"] or to_id not in data["books"]:
        raise InvalidInput("Cả hai cuốn phải nằm trong lộ trình")
    if from_id == to_id:
        raise InvalidInput("Không nối một cuốn với chính nó")
    current = [(l["from_id"], l["to_id"], l["note"]) for l in data["links"]]
    if (from_id, to_id) in {(a, b) for a, b, _ in current}:
        raise InvalidInput("Đã có mũi tên này")
    if len(paths.dropCycles(current + [(from_id, to_id, note)])) == len(paths.dropCycles(current)):
        raise InvalidInput(f"Mũi tên này tạo thành vòng lặp, hoặc cuốn đích đã có {paths.MAX_IN} mũi tên vào")
    with transaction(con):
        repo.addLink(con, path_id, from_id, to_id, (note or "").strip()[:120] or None)
        saveMd(con, settings, path_id)
    return pathOut(con, path_id)


def dropLink(con: sqlite3.Connection, settings: Settings, path_id: int, link_id: int) -> dict:
    link = repo.getLink(con, link_id)
    if link is None or link["path_id"] != path_id:
        raise NotFound(f"Không có mũi tên #{link_id}")
    with transaction(con):
        repo.dropLink(con, link_id)
        saveMd(con, settings, path_id)
    return pathOut(con, path_id)
