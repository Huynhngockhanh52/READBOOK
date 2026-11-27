"""Learning paths: arrows "read A before B" between the books of one branch (a level-2 field).

Like the summaries, every branch's path is a Markdown file, data/paths/<branch>.md:
- `runPaths` asks the model (READBOOK's utils/llm.py, prompt src/instructions/book_path.md) and writes the file;
- `importPaths` loads changed files into the database at every start / rescan;
- `savePathMd` writes the file back after the admin edits the arrows; such a branch is marked 'ban' and the
  model never overwrites it unless forced.
"""
from __future__ import annotations

import re
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Callable

from app.config import PROMPT_DIR, Settings
from app.db import transaction
from app.errors import InvalidInput, NotFound
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.repositories import links as links_repo
from management.services.summary import LEVEL_NAMES, MODEL_NAMES, USER_STOP, parseMd, textHash

PROMPT_FILE = PROMPT_DIR / "book_path.md"
H_PATH = "Lộ trình"
H_LAYOUT = "Bố cục"        # optional: the admin's arrangement, "- [bước 2] Stem" (step 1 has no tag)
STEP_LINE = re.compile(r"^[-*]\s*(?:\[(?:cột|bước)\s*(\d+)\]\s*)?(.+?)\s*$")   # "[bước N]" = older files
COL_KEYS, MAX_COLS = ("co_ban", "trung_cap", "nang_cao", "none"), 6   # lane columns; "none" = books without a level
ID_EDGE = re.compile(r"^[-*]\s*B(\d+)\s*(?:->|→|=>)\s*B(\d+)\s*(?::\s*(.*))?$")
STEM_EDGE = re.compile(r"^[-*]\s*(.+?)\s+->\s+(.+?)(?::\s+(.*))?$")   # file names cannot contain ':'
MAX_IN = 3
Notify = Callable[[str], None]


# ---------- which branch a book belongs to ----------

def branchMap(con: sqlite3.Connection) -> dict[int, int]:
    """{book_id: branch field id}: the level-2 field above the book's main (first) field, or its top field."""
    parent = {r["id"]: r["parent_id"] for r in fields_repo.list_all(con)}

    def branch(fid: int) -> int:
        trail = []
        while fid is not None:
            trail.insert(0, fid)
            fid = parent[fid]
        return trail[1] if len(trail) > 1 else trail[0]

    first: dict[int, int] = {}
    for r in con.execute("SELECT bf.book_id, bf.field_id FROM book_fields bf JOIN books b ON b.id = bf.book_id "
                         "WHERE b.missing = 0 ORDER BY bf.rowid"):
        first.setdefault(r["book_id"], r["field_id"])
    return {book: branch(fid) for book, fid in first.items()}


def branchBooks(con: sqlite3.Connection, field_id: int, bmap: dict[int, int] | None = None) -> list[sqlite3.Row]:
    bmap = bmap if bmap is not None else branchMap(con)
    ids = [b for b, f in bmap.items() if f == field_id]
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    return con.execute(f"SELECT id, stem, title, year, level, summary FROM books WHERE id IN ({marks}) "
                       f"ORDER BY year, title", ids).fetchall()


# ---------- model answer -> arrows ----------

def dropCycles(edges: list[tuple[int, int, str | None]]) -> list[tuple[int, int, str | None]]:
    """Keep arrows in order, skipping any that would close a loop or give a book more than MAX_IN arrows in."""
    out, nxt, incoming = [], defaultdict(set), defaultdict(int)

    def reaches(a: int, b: int) -> bool:
        todo, seen = [a], set()
        while todo:
            cur = todo.pop()
            if cur == b:
                return True
            if cur not in seen:
                seen.add(cur)
                todo.extend(nxt[cur])
        return False

    for a, b, note in edges:
        if a == b or b in nxt[a] or reaches(b, a) or incoming[b] >= MAX_IN:
            continue
        nxt[a].add(b)
        incoming[b] += 1
        out.append((a, b, note))
    return out


def parseEdges(text: str, ids: set[int]) -> list[tuple[int, int, str | None]]:
    edges = []
    for line in text.splitlines():
        m = ID_EDGE.match(line.strip())
        if m and int(m[1]) in ids and int(m[2]) in ids:
            edges.append((int(m[1]), int(m[2]), (m[3] or "").strip()[:120] or None))
    return dropCycles(edges)


# ---------- Markdown files ----------

def slugOf(path: str) -> str:
    return re.sub(r'[<>:"|?*\\]', "", path.replace("/", " - "))


def mdFile(settings: Settings, path: str) -> Path:
    return settings.data_dir / "paths" / f"{slugOf(path)}.md"


def stepLine(stem: str, step: int) -> str:
    return f"- [cột {step + 1}] {stem}" if step > 0 else f"- {stem}"


def parseColumns(text: str | None) -> dict[str, int]:
    """"trung_cap=3,nang_cao=2" -> {"trung_cap": 3, "nang_cao": 2}; a level with 1 column is left out."""
    out = {}
    for part in (text or "").split(","):
        key, _, value = part.partition("=")
        key, value = key.strip(), value.strip()
        if key in COL_KEYS and value.isdigit() and int(value) > 1:
            out[key] = min(int(value), MAX_COLS)
    return out


def columnsText(columns: dict | None) -> str | None:
    clean = parseColumns(",".join(f"{k}={v}" for k, v in (columns or {}).items()))
    return ",".join(f"{k}={clean[k]}" for k in COL_KEYS if k in clean) or None


def readSteps(con: sqlite3.Connection, text: str) -> list[tuple[int, int]]:
    """[(book id, step)] from "- [bước N] Stem" lines; unknown books are skipped."""
    out = []
    for line in text.splitlines():
        m = STEP_LINE.match(line.strip())
        book = books_repo.find_by_stem(con, m[2]) if m else None
        if book:
            out.append((book["id"], int(m[1]) - 1 if m[1] else 0))
    return out


def renderPath(path: str, edges: list[tuple[str, str, str | None]], by: str, model: str = "",
               layout: list[tuple[str, int]] | None = None, columns: str | None = None) -> str:
    head = ["---", f"field: {path}", f"by: {by}"] + ([f"model: {model}"] if model else []) + ([f"columns: {columns}"] if columns else [])
    lines = head + [f"date: {datetime.now():%Y-%m-%d %H:%M}", "---", "", f"# {path}", "", f"## {H_PATH}"]
    lines += [f"- {a} -> {b}" + (f": {n}" if n else "") for a, b, n in edges]
    if layout:
        lines += ["", f"## {H_LAYOUT}", *[stepLine(stem, step) for stem, step in layout]]
    return "\n".join(lines) + "\n"


def importPaths(con: sqlite3.Connection, settings: Settings, log: Notify = lambda _: None) -> int:
    """Load every path file that changed since it was last imported."""
    folder = settings.data_dir / "paths"
    if not folder.is_dir():
        return 0
    ids = fields_repo.id_by_path(con)
    done = 0
    for file in sorted(folder.glob("*.md")):
        text = file.read_text(encoding="utf-8")
        meta, parts = parseMd(text)
        field_id = ids.get(meta.get("field", "").lower())
        if field_id is None:
            continue
        info = links_repo.branchInfo(con, field_id)
        md_hash = textHash(text)
        if info and info["md_hash"] == md_hash:
            continue
        edges = []
        for line in parts.get(H_PATH, "").splitlines():
            m = STEM_EDGE.match(line.strip())
            a = books_repo.find_by_stem(con, m[1]) if m else None
            b = books_repo.find_by_stem(con, m[2]) if m else None
            if a and b:
                edges.append((a["id"], b["id"], m[3]))
        with transaction(con):
            links_repo.replaceLinks(con, field_id, dropCycles(edges))
            links_repo.replaceLayout(con, field_id, readSteps(con, parts.get(H_LAYOUT, "")))
            links_repo.markBranch(con, field_id, meta.get("by", "claude"), md_hash)
            links_repo.setBranchColumns(con, field_id, columnsText(parseColumns(meta.get("columns"))))
        done += 1
    if done:
        log(f"Nhập {done} file lộ trình từ data/paths")
    return done


def savePathMd(con: sqlite3.Connection, settings: Settings, field_id: int) -> None:
    """Write a branch's current arrows to its file and mark the branch as edited by hand."""
    stems = {r["id"]: r["stem"] for r in con.execute("SELECT id, stem FROM books")}
    path = fields_repo.paths(con)[field_id]
    edges = [(stems[r["from_id"]], stems[r["to_id"]], r["note"]) for r in links_repo.branchLinks(con, field_id)]
    layout = [(stems[r["book_id"]], r["step"]) for r in links_repo.branchLayout(con, field_id)]
    info = links_repo.branchInfo(con, field_id)
    text = renderPath(path, edges, by="ban", layout=layout, columns=info["columns"] if info else None)
    file = mdFile(settings, path)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")
    links_repo.markBranch(con, field_id, "ban", textHash(text))


# ---------- admin edits ----------

def saveLayout(con: sqlite3.Connection, settings: Settings, field_id: int, book_ids: list[int],
               steps: dict[int, int], columns: dict[str, int] | None = None) -> list[dict]:
    """The admin arranged a branch on the board: order of the books, their column inside each level and,
    when given, how many columns each level lane has."""
    bmap = branchMap(con)
    if any(bmap.get(b) != field_id for b in book_ids):
        raise InvalidInput("Có cuốn không thuộc nhánh này, hãy tải lại trang")
    with transaction(con):
        links_repo.replaceLayout(con, field_id, [(b, steps.get(b, 0)) for b in dict.fromkeys(book_ids)])
        if columns is not None:
            links_repo.setBranchColumns(con, field_id, columnsText(columns))
        savePathMd(con, settings, field_id)
    return [dict(r) | {"field_id": field_id} for r in links_repo.branchLayout(con, field_id)]


def addArrow(con: sqlite3.Connection, settings: Settings, field_id: int, from_id: int, to_id: int,
             note: str | None = None) -> None:
    if from_id == to_id:
        raise InvalidInput("Không nối một cuốn với chính nó")
    bmap = branchMap(con)
    if bmap.get(from_id) != field_id or bmap.get(to_id) != field_id:
        raise InvalidInput("Hai cuốn phải cùng thuộc nhánh này")
    current = [(r["from_id"], r["to_id"], r["note"]) for r in links_repo.branchLinks(con, field_id)]
    if (from_id, to_id) in {(a, b) for a, b, _ in current}:
        raise InvalidInput("Đã có mũi tên này")
    if len(dropCycles(current + [(from_id, to_id, note)])) == len(dropCycles(current)):
        raise InvalidInput(f"Mũi tên này tạo thành vòng lặp, hoặc cuốn đích đã có {MAX_IN} mũi tên vào")
    with transaction(con):
        links_repo.addLink(con, field_id, from_id, to_id, note)
        savePathMd(con, settings, field_id)


def dropArrow(con: sqlite3.Connection, settings: Settings, link_id: int) -> None:
    link = links_repo.getLink(con, link_id)
    if link is None:
        raise NotFound("Không có mũi tên này")
    with transaction(con):
        links_repo.dropLink(con, link_id)
        savePathMd(con, settings, link["field_id"])


def branchList(con: sqlite3.Connection) -> list[dict]:
    """Every branch that holds books, with counts, for the admin page."""
    bmap, names = branchMap(con), fields_repo.paths(con)
    owners = links_repo.allBranches(con)
    levels = {r["id"]: r["level"] for r in con.execute("SELECT id, level FROM books")}
    arrows = defaultdict(int)
    for r in con.execute("SELECT field_id, COUNT(*) n FROM book_links GROUP BY field_id"):
        arrows[r["field_id"]] = r["n"]
    stats: dict[int, dict] = {}
    for book, fid in bmap.items():
        row = stats.setdefault(fid, {"field_id": fid, "path": names[fid], "books": 0, "leveled": 0,
                                     "links": arrows[fid], "by": owners.get(fid)})
        row["books"] += 1
        row["leveled"] += bool(levels.get(book))
    return sorted(stats.values(), key=lambda r: r["path"].lower())


# ---------- calling the model ----------

def pathInput(con: sqlite3.Connection, field_id: int, books: list[sqlite3.Row]) -> str:
    path = fields_repo.paths(con)[field_id]
    lines = [f"Nhánh: {path}", "", "Sách (mã | tên | năm | cấp độ | tóm tắt):"]
    for b in books:
        first = re.split(r"(?<=[.!?])\s", (b["summary"] or "").strip(), maxsplit=1)[0][:220]
        lines.append(f"- B{b['id']} | {b['title']} | {b['year'] or '?'} | {LEVEL_NAMES.get(b['level'], 'chưa rõ')} | {first}")
    return "\n".join(lines)


def candidates(con: sqlite3.Connection, fids: set[int] | None, force: bool) -> list[tuple[int, list]]:
    bmap = branchMap(con)
    owners = links_repo.allBranches(con)
    out = []
    for fid in sorted(set(bmap.values())):
        if fids and fid not in fids:
            continue
        if owners.get(fid) == "ban" and not force:
            continue
        books = [b for b in branchBooks(con, fid, bmap) if b["level"]]
        if len(books) >= 2:
            out.append((fid, books))
    return out


def runPaths(con: sqlite3.Connection, settings: Settings, model: str = "claude", use_api: bool = False,
             fids: set[int] | None = None, force: bool = False, notify: Notify | None = None,
             log_dir: Path | None = None, stop: Callable[[], bool] | None = None) -> dict:
    """Ask the model for the path of every branch that has at least two books with a level.
    `stop()` true (the Stop button): the branch being asked finishes, no new one starts."""
    from utils.config import loadEnv
    from utils.llm import LlmError, QuotaError, makeBackend
    from utils.runlog import DONE, FAIL, STOP, RunLog

    name = "gemini" if use_api else MODEL_NAMES[model]
    env = loadEnv() if use_api else None
    prompt = PROMPT_FILE.read_text(encoding="utf-8")
    todo = candidates(con, fids, force)
    paths = fields_repo.paths(con)
    result = {"done": 0, "failed": [], "stopped": None, "branches": len(todo)}
    say = notify or (lambda _: None)
    with RunLog("path", "Lộ trình học (library)", note=name, log_dir=log_dir) as log:
        for i, (fid, books) in enumerate(todo):
            if stop and stop():
                result["stopped"] = USER_STOP
                log.line(f"Dừng theo yêu cầu: bỏ qua {len(todo) - i} nhánh chưa làm")
                say(f"Dừng theo yêu cầu: bỏ qua {len(todo) - i} nhánh chưa làm")
                break
            label = paths[fid]
            try:
                backend = makeBackend(name, prompt, timeout=600, env=env)
                backend.start()
                text = backend.send(pathInput(con, fid, books))
            except QuotaError as exc:
                result["stopped"] = str(exc)
                log.part(label, STOP, f"hết quota: {exc}")
                say(f"[{label}] dừng: hết quota")
                break
            except LlmError as exc:
                result["failed"].append(label)
                log.part(label, FAIL, f"lỗi: {exc}")
                say(f"[{label}] lỗi: {exc}")
                continue
            edges = parseEdges(text, {b["id"] for b in books})
            stems = {b["id"]: b["stem"] for b in books}
            md = renderPath(label, [(stems[a], stems[b], n) for a, b, n in edges], by="claude", model=name)
            file = mdFile(settings, label)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(md, encoding="utf-8")
            with transaction(con):
                links_repo.replaceLinks(con, fid, edges)
                links_repo.replaceLayout(con, fid, [])            # a new path from the model starts unarranged
                links_repo.setBranchColumns(con, fid, None)
                links_repo.markBranch(con, fid, "claude", textHash(md))
            result["done"] += 1
            log.part(label, DONE, f"{len(edges)} mũi tên, {len(books)} cuốn")
            say(f"[{label}] {len(edges)} mũi tên cho {len(books)} cuốn")
        log.close(75 if result["stopped"] and result["stopped"] != USER_STOP else 0)
    return result
