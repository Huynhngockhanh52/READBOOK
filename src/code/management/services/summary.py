"""Book summaries written by an LLM, one Markdown file per book in data/summaries/<stem>.md.

The Markdown files are the source of truth for the summary, fields, level and tags of a book:
- `runSummary` asks the model (READBOOK's src/code/utils/llm.py) and writes the file;
- `importAll` reads every changed file into the database (runs at each start / rescan);
- `saveMd` writes the file back when the admin edits a book in the web app.
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Callable

import pymupdf as fitz  # PyMuPDF

from app.config import LEVELS, MAX_FIELDS_PER_BOOK, PROMPT_DIR, Settings
from app.db import transaction
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo


fitz.TOOLS.mupdf_display_errors(False)
PROMPT_FILE = PROMPT_DIR / "book_summary.md"
LEVEL_NAMES = {"co_ban": "Cơ bản", "trung_cap": "Trung cấp", "nang_cao": "Chuyên sâu"}
LEVEL_KEYS = {"cơ bản": "co_ban", "nhập môn": "co_ban", "sơ cấp": "co_ban", "trung cấp": "trung_cap",
              "chuyên sâu": "nang_cao", "nâng cao": "nang_cao"}            # old names still read
H_FIELDS, H_LEVEL, H_TAGS = "Lĩnh vực", "Cấp độ", "Tag"
H_ABOUT, H_LEARN = "Sách nói về", "Đọc xong, bạn sẽ học được"
MODEL_NAMES = {"claude": "non-claude", "codex": "non-codex"}   # stateless: one fresh call per book
USER_STOP = "dừng theo yêu cầu"           # result["stopped"] when the admin pressed Stop


class Stopped(Exception):
    """The admin pressed Stop before this book started."""
INTRO_KEYS = re.compile(r"(who (this|the) book is for|who should read|about this book|what this book covers|"
                        r"preface|introduction|what you will learn|lời nói đầu|giới thiệu)", re.I)


# ---------- Markdown <-> data ----------

def parseMd(text: str) -> tuple[dict, dict]:
    """(front matter, sections) of a summary file; sections are keyed by their '## ' heading."""
    meta, body = {}, text.strip()
    if body.startswith("---"):
        head, _, body = body[3:].partition("\n---")
        for line in head.strip().splitlines():
            key, _, val = line.partition(":")
            if key.strip():
                meta[key.strip()] = val.strip()
    parts: dict[str, list[str]] = {}
    current = None
    for line in body.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            parts[current] = []
        elif current is not None:
            parts[current].append(line)
    return meta, {k: "\n".join(v).strip() for k, v in parts.items()}


def bullets(text: str) -> list[str]:
    return [ln.strip()[2:].strip() for ln in text.splitlines() if ln.strip().startswith(("- ", "* "))]


def readData(parts: dict) -> dict:
    """Book data out of the parsed sections (missing parts come back empty)."""
    level = LEVEL_KEYS.get(parts.get(H_LEVEL, "").strip().strip(".").lower())
    tags = [t.strip() for t in re.split(r"[,\n]", parts.get(H_TAGS, "")) if t.strip()]
    learn = bullets(parts.get(H_LEARN, ""))
    return {
        "fields": bullets(parts.get(H_FIELDS, "")),
        "level": level,
        "tags": tags[:12],
        "summary": parts.get(H_ABOUT, "").strip(),
        "learn": "\n".join(f"- {b}" for b in learn),
    }


def checkData(data: dict, valid: set[str]) -> None:
    if not data["summary"]:
        raise ValueError("thiếu phần 'Sách nói về'")
    if data["learn"].count("\n- ") < 1:
        raise ValueError("'Đọc xong, bạn sẽ học được' cần ít nhất 2 gạch đầu dòng")
    if not any(f.lower() in valid for f in data["fields"]):
        raise ValueError("không có lĩnh vực nào khớp danh sách hợp lệ")


def keepEdits(con: sqlite3.Connection, book_id: int, data: dict) -> dict:
    """The model's answer for a hand-edited book: what the admin already set wins, the model only fills gaps."""
    cur = books_repo.get_for_api(con, book_id)
    names = fields_repo.paths(con)
    return {**data,
            "fields": [names[f] for f in cur["field_ids"]] or data["fields"],
            "level": cur["level"] or data["level"],
            "tags": cur["tags"] or data["tags"],
            "summary": cur["summary"] or data["summary"],
            "learn": cur["learn"] or data["learn"]}


def renderMd(stem: str, data: dict, by: str, model: str = "", reviewed: bool = False) -> str:
    lines = ["---", f"stem: {stem}", f"by: {by}"] + (["reviewed: yes"] if reviewed else [])
    if model:
        lines.append(f"model: {model}")
    lines += [f"date: {datetime.now():%Y-%m-%d %H:%M}", "---", "", f"# {stem}", "",
              f"## {H_FIELDS}", *[f"- {f}" for f in data["fields"]], "",
              f"## {H_LEVEL}", LEVEL_NAMES.get(data.get("level") or "", ""), "",
              f"## {H_TAGS}", ", ".join(data["tags"]), "",
              f"## {H_ABOUT}", data["summary"], "",
              f"## {H_LEARN}", data["learn"], ""]
    return "\n".join(lines)


def textHash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def mdPath(settings: Settings, stem: str) -> Path:
    return settings.summary_dir / f"{stem}.md"


# ---------- Markdown -> database ----------

def applyData(con: sqlite3.Connection, book_id: int, data: dict, by: str, md_hash: str,
              reviewed: bool | None = None) -> list[str]:
    """Store one book's data; returns field paths that are not in the tree (ignored)."""
    ids = fields_repo.id_by_path(con)
    good = [ids[f.lower()] for f in data["fields"] if f.lower() in ids][:MAX_FIELDS_PER_BOOK]
    if good:
        books_repo.set_fields(con, book_id, good, auto=False)
    books_repo.set_tags(con, book_id, data["tags"])
    books_repo.update(con, book_id, summary=data["summary"] or None, learn=data["learn"] or None,
                      level=data["level"], meta_by=by if by in ("claude", "ban") else "claude", meta_hash=md_hash,
                      **({} if reviewed is None else {"reviewed": int(reviewed)}))
    return [f for f in data["fields"] if f.lower() not in ids]


def importAll(con: sqlite3.Connection, settings: Settings, log: Callable[[str], None] = lambda _: None) -> dict:
    """Load every summary file that changed since it was last imported."""
    report = {"imported": 0, "unknown_books": [], "unknown_fields": []}
    if not settings.summary_dir.is_dir():
        return report
    for path in sorted(settings.summary_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        meta, parts = parseMd(text)
        stem = meta.get("stem") or path.stem
        book = books_repo.find_by_stem(con, stem)
        if book is None:
            report["unknown_books"].append(stem)
            continue
        md_hash = textHash(text)
        if book["meta_hash"] == md_hash:
            continue
        with transaction(con):
            bad = applyData(con, book["id"], readData(parts), meta.get("by", "claude"), md_hash,
                            reviewed=meta.get("reviewed", "").lower() in ("yes", "true", "1"))
        report["unknown_fields"] += [f"{stem}: {f}" for f in bad]
        report["imported"] += 1
    if report["imported"]:
        log(f"Nhập {report['imported']} file tóm tắt từ data/summaries")
    return report


def setFrontMatter(text: str, by: str, reviewed: bool) -> str:
    """The summary file with new `by:` / `reviewed:` lines; the rest of the file is kept as it was."""
    if not text.startswith("---"):
        return text
    head, sep, rest = text[3:].partition("\n---")
    lines = [l for l in head.strip("\n").split("\n") if not l.startswith(("by:", "reviewed:"))]
    at = next((i + 1 for i, l in enumerate(lines) if l.startswith("stem:")), 0)
    lines[at:at] = [f"by: {by}"] + (["reviewed: yes"] if reviewed else [])
    return "---\n" + "\n".join(lines) + sep + rest


def saveMd(con: sqlite3.Connection, settings: Settings, book_id: int) -> None:
    """Write a book's current data back to its summary file (after the admin edits it in the app)."""
    book = books_repo.get_for_api(con, book_id)
    paths = fields_repo.paths(con)
    data = {"fields": [paths[f] for f in book["field_ids"]], "level": book["level"], "tags": book["tags"],
            "summary": book["summary"] or "", "learn": book["learn"] or ""}
    text = renderMd(book["stem"], data, by="ban")
    settings.summary_dir.mkdir(parents=True, exist_ok=True)
    mdPath(settings, book["stem"]).write_text(text, encoding="utf-8")
    books_repo.update(con, book_id, meta_hash=textHash(text))


# ---------- what the model is told about a book ----------

def introText(path: Path, limit: int = 2600) -> str:
    """Preface / introduction excerpt; first readable pages when there is no such heading."""
    try:
        doc = fitz.open(path)
    except Exception:
        return ""
    with doc:                                         # closed at once: Windows locks an open file
        first = ""
        for i in range(min(40, doc.page_count)):
            text = doc[i].get_text()
            if len(first) < limit and i > 0:
                first += " " + text
            hit = INTRO_KEYS.search(text)
            if hit and i > 2 and len(text) > 800:
                return re.sub(r"\s+", " ", text[hit.start():])[:limit]
    return re.sub(r"\s+", " ", first).strip()[:limit]


def bookInput(con: sqlite3.Connection, settings: Settings, book_id: int, valid: list[str]) -> str:
    book = books_repo.get_for_api(con, book_id)
    files = book["files"]
    fmt = ", ".join(f"{f['format'].upper()}" + (f" ({f['pages']} trang)" if f["pages"] else "") for f in files)
    scanned = any(f["has_text"] == 0 for f in files)
    toc = [f"{'  ' * (lvl - 1)}- {title}" for lvl, title, _ in book["toc"] if lvl <= 2][:90]
    pdf = next((f for f in files if f["format"] == "pdf"), files[0])
    intro = "" if scanned else introText(settings.sources_dir / pdf["filename"])
    return "\n".join([
        f"- Tên sách: {book['title']}",
        f"- Năm xuất bản: {book['year'] or 'không rõ'}",
        f"- Ghi chú trong tên file: {book['marker'] or 'không có'}",
        f"- Định dạng: {fmt}",
        f"- Bản scan không có chữ: {'có' if scanned else 'không'}",
        f"- Thư mục chủ đề cũ (chỉ để tham khảo): {book['origin'] or 'không rõ'}",
        "", "### Mục lục", *(toc or ["(không có mục lục điện tử)"]),
        "", "### Trích lời nói đầu / giới thiệu", intro or "(không đọc được chữ)",
        "", "### Danh sách lĩnh vực hợp lệ (chép nguyên văn)", *valid,
    ])


def pickBooks(con: sqlite3.Connection, settings: Settings, limit: int, force: bool,
              stems: list[str] | None) -> list[sqlite3.Row]:
    """Books to summarize. A book the admin edited by hand (meta_by = 'ban') is only picked while its summary is
    empty, and then only the empty parts are filled (keepEdits): its fields, level and tags stay as the admin set them."""
    rows = con.execute("SELECT id, stem, meta_by, reviewed, summary FROM books WHERE missing = 0 ORDER BY title").fetchall()
    kept = lambda r: r["meta_by"] == "ban" or r["reviewed"]          # edited by hand or checked by the admin
    if stems:
        wanted = {s.lower() for s in stems}
        return [r for r in rows if r["stem"].lower() in wanted and (not kept(r) or not r["summary"])]
    todo = [r for r in rows
            if (kept(r) and not r["summary"])
            or (not kept(r) and (force or (not r["summary"] and not mdPath(settings, r["stem"]).exists())))]
    # interleave the top-level fields so a small test run covers the whole library
    paths = fields_repo.paths(con)
    groups: dict[str, list] = {}
    for r in todo:
        first = con.execute("SELECT field_id FROM book_fields WHERE book_id = ? LIMIT 1", (r["id"],)).fetchone()
        top = paths[first["field_id"]].split("/")[0] if first else ""
        groups.setdefault(top, []).append(r)
    mixed = []
    while any(groups.values()):
        for top in list(groups):
            if groups[top]:
                mixed.append(groups[top].pop(0))
    return mixed[:limit] if limit else mixed


# ---------- calling the model ----------

def runSummary(con: sqlite3.Connection, settings: Settings, model: str = "claude", use_api: bool = False,
               limit: int = 30, force: bool = False, stems: list[str] | None = None, jobs: int = 1,
               log_dir: Path | None = None, notify: Callable[[str], None] | None = None,
               stop: Callable[[], bool] | None = None) -> dict:
    """Ask the model for every picked book, write data/summaries/<stem>.md, import it.
    `stop()` true (the Stop button): no new book starts; the books already asked finish and are saved.
    Default: Claude CLI non-interactive (`claude -p`); model='codex' uses `codex exec`; use_api uses Gemini."""
    from utils.config import loadEnv
    from utils.llm import LlmError, QuotaError, makeBackend
    from utils.runlog import DONE, FAIL, STOP, RunLog

    name = "gemini" if use_api else MODEL_NAMES[model]
    env = loadEnv() if use_api else None
    prompt = PROMPT_FILE.read_text(encoding="utf-8")
    valid = sorted(fields_repo.paths(con).values())
    valid_set = {v.lower() for v in valid}
    books = pickBooks(con, settings, limit, force, stems)
    inputs = {b["id"]: bookInput(con, settings, b["id"], valid) for b in books}
    settings.summary_dir.mkdir(parents=True, exist_ok=True)
    result = {"done": 0, "failed": [], "stopped": None, "books": len(books)}
    say = notify or (lambda _: None)
    say(f"Tóm tắt {len(books)} cuốn bằng {name}…")

    def ask(book_id: int) -> str:
        if stop and stop():
            raise Stopped()
        backend = makeBackend(name, prompt, timeout=600, env=env)
        backend.start()
        text = backend.send(inputs[book_id])
        try:
            checkData(readData(parseMd(text)[1]), valid_set)
        except ValueError as exc:      # one retry, telling the model what was wrong
            backend.start()
            text = backend.send(f"{inputs[book_id]}\n\nLần trước trả lời sai định dạng ({exc}). Làm lại đúng OUTPUT FORMAT.")
        return text

    with RunLog("lib", "Tóm tắt sách (library)", note=name, log_dir=log_dir) as log:   # logs/slib.log
        pool = ThreadPoolExecutor(max_workers=max(1, jobs))
        futures = {pool.submit(ask, b["id"]): b for b in books}
        stopping = False
        for fut in as_completed(futures):
            if fut.cancelled():
                continue
            book = futures[fut]
            if not stopping and stop and stop():
                stopping = True
                skipped = sum(1 for f in futures if f.cancel())
                result["stopped"] = USER_STOP
                log.line(f"Dừng theo yêu cầu: bỏ qua {skipped} cuốn chưa bắt đầu")
                say(f"Dừng theo yêu cầu: không bắt đầu {skipped} cuốn còn lại, chờ các cuốn đang gọi LLM xong…")
            try:
                text = fut.result()
                data = readData(parseMd(text)[1])
                checkData(data, valid_set)
            except Stopped:
                continue
            except QuotaError as exc:
                result["stopped"] = str(exc)
                log.part(book["stem"], STOP, f"hết quota: {exc}")
                say(f"[{book['stem']}] dừng: hết quota")
                for other in futures:
                    other.cancel()
                break
            except (LlmError, ValueError) as exc:
                result["failed"].append(book["stem"])
                log.part(book["stem"], FAIL, f"lỗi: {exc}")
                say(f"[{book['stem']}] lỗi: {exc}")
                continue
            by = "claude"
            if book["meta_by"] == "ban":              # edited by hand: keep the admin's choices, fill the rest
                data, by = keepEdits(con, book["id"], data), "ban"
            md = renderMd(book["stem"], data, by=by, model=name)
            mdPath(settings, book["stem"]).write_text(md, encoding="utf-8")
            with transaction(con):
                bad = applyData(con, book["id"], data, by, textHash(md))
            result["done"] += 1
            note = f" (bỏ lĩnh vực lạ: {', '.join(bad)})" if bad else ""
            log.part(book["stem"], DONE, f"{LEVEL_NAMES.get(data['level'] or '', '?')}, {len(data['fields'])} lĩnh vực{note}")
            say(f"[{book['stem']}] xong: {LEVEL_NAMES.get(data['level'] or '', '?')}, {len(data['fields'])} lĩnh vực ({result['done']}/{len(books)})")
        pool.shutdown(wait=False, cancel_futures=True)
        log.close(75 if result["stopped"] and result["stopped"] != USER_STOP else 0)
    return result
