"""Các việc của trang Translate trên web: tạo cuốn dịch, chia chương, đọc, duyệt, mở file, lệnh cho hàng đợi.

settings chỉ cần 2 thuộc tính: sources_dir (BOOKS/) và translate_dir (data/).
Lỗi do người dùng nhập sai là ConfigError (API trả 422); không có sách / chương / file là Missing (404).
Mọi đường dẫn đều do server tự ghép từ thư mục sách, không bao giờ lấy nguyên từ trình duyệt.
"""

from __future__ import annotations

import re
import shutil
import threading
import unicodedata
from contextlib import contextmanager
from dataclasses import asdict
from functools import lru_cache
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from translate.command import buildCommand
from translate.status import bookFrom, bookSummary, chapterStatus
from translate.workspace import (
    TOML, BookCfg, Chapter, bookFolder, bookIdOf, createBook, folderOf, listBooks, normKey, readBook, writeBook,
    writeOptions,
)
from utils.bookdir import Book, sourcePath
from utils.config import ConfigError, checkName, shortPaths


FORMATS = ("pdf", "epub")
OPTION_KEYS = ("model", "columns", "ocr", "overwrite", "limit", "timeout")     # [options] do form Translate ghi
IMAGE_RE = re.compile(r"^[\w\-]+(\.[\w\-]+)*\.(jpg|jpeg|png|gif)$", re.I)
INDEX_MARK_RE = re.compile(r"idx\\?_[0-9a-f]{8}")           # mã chỉ mục EPUB dính vào chữ: "idx_5f30448eexecute"
READ_VERSION = 3                                              # tăng khi đổi cách chuyển DOCX -> trans/read/ (làm lại hết)
SPLIT_BOLD_RE = re.compile(r"(?<=[\w’'-])\*{4}(?=[\w’'(])")  # chữ đậm bị cắt: "**O****rchestrator**", "**mind****maps**"
DROP_CAP_RE = re.compile(r"\*\*\w")                           # "**O" ngay trước chỗ cắt: chữ cái đầu bị tách riêng


class Missing(ConfigError):
    """Không có cuốn / chương / file được hỏi."""


def openFolder(settings: Any, year: str, title: str) -> tuple[Path, BookCfg, Book]:
    try:
        folder = folderOf(year, title, settings.translate_dir)
    except ConfigError as exc:
        raise Missing(str(exc)) from None
    cfg = readBook(folder)
    return folder, cfg, bookFrom(folder, cfg)


def entryOf(book: Book, cfg: BookCfg, key: str) -> dict[str, Any]:
    entry = next((c for c in chapterStatus(book, cfg) if c["key"] == key), None)
    if entry is None:
        raise Missing(f"Không có chương {key!r}")
    return entry


# ---------- danh sách, tạo, chi tiết ----------

def listForWeb(settings: Any) -> list[dict[str, Any]]:
    out = []
    for folder in listBooks(settings.translate_dir):
        try:
            out.append(bookSummary(folder))
        except ConfigError as exc:                      # book.toml sửa tay bị sai: vẫn hiện để biết mà sửa
            out.append({"year": folder.parent.name, "title": folder.name, "error": str(exc)})
    return out


def listForClass(settings: Any, books: dict[tuple[str, str], frozenset[str]]) -> list[dict[str, Any]]:
    """Danh sách cho tài khoản lớp: chỉ những cuốn được cấp (còn trong data/), đếm chương được cấp và chương đã có
    bản đọc (done/ hay docx/). Không có đường dẫn file hay tuỳ chọn."""
    out = []
    for folder in listBooks(settings.translate_dir):
        keys = books.get(bookIdOf(folder))
        if not keys:
            continue
        try:
            cfg = readBook(folder)
        except ConfigError:
            continue
        rows = [c for c in chapterStatus(bookFrom(folder, cfg), cfg) if c["key"] in keys]
        if not rows:                                    # every granted chapter is gone from book.toml
            continue
        year, title = bookIdOf(folder)
        out.append({"year": year, "title": title, "stem": cfg.stem, "kind": cfg.kind, "chapters": len(rows),
                    "ready": sum(c["steps"]["done"] or c["steps"]["docx"] for c in rows)})
    return out


def detailForClass(settings: Any, year: str, title: str, keys: frozenset[str]) -> dict[str, Any]:
    """Một cuốn cho tài khoản lớp: chỉ các chương được cấp; bản đọc chỉ là done/ hay docx/ (không bao giờ md/ thô)."""
    _, cfg, book = openFolder(settings, year, title)
    chapters = []
    for c in chapterStatus(book, cfg):
        if c["key"] in keys:
            steps = {"done": c["steps"]["done"], "docx": c["steps"]["docx"]}
            reader = "done" if steps["done"] else "docx" if steps["docx"] else None
            chapters.append({"key": c["key"], "title": c["title"], "steps": steps, "reader": reader})
    return {"year": year, "title": title, "stem": cfg.stem, "kind": cfg.kind, "chapters": chapters}


def detail(settings: Any, year: str, title: str) -> dict[str, Any]:
    folder, cfg, book = openFolder(settings, year, title)
    return {"year": year, "title": title, "stem": cfg.stem, "kind": cfg.kind, "source": cfg.source,
            "source_ok": book.src.is_file(), "options": cfg.options, "chapters": chapterStatus(book, cfg)}


@contextmanager
def bookFile(src: Path):
    """Đọc file sách: file hỏng hay có mật khẩu thì báo rõ tên file (422), không để thành lỗi 500."""
    try:
        yield
    except ConfigError:
        raise
    except OSError as exc:                            # locked by another program, disk full, no permission
        raise ConfigError(f"Không đọc/ghi được file cho {src.name}: file đang được mở bởi chương trình khác, không có "
                          f"quyền, hoặc đĩa đầy ({shortPaths(str(exc))})") from exc
    except Exception as exc:
        raise ConfigError(f"Không mở được {src.name}: file hỏng hoặc có mật khẩu ({shortPaths(str(exc))})") from exc


def createFromLibrary(settings: Any, stem: str, fmt: str) -> dict[str, Any]:
    """Tạo cuốn dịch từ file BOOKS/<stem>.<fmt>; đã có thì trả về cuốn đó."""
    checkName(stem, "Tên sách")
    if fmt not in FORMATS:
        raise ConfigError(f"Định dạng phải là pdf hoặc epub: {fmt!r}")
    src = settings.sources_dir / f"{stem}.{fmt}"
    if not src.is_file():
        raise Missing(f"Không có file {src.name} trong thư mục sách")
    folder = bookFolder(stem, settings.translate_dir)
    if not (folder / TOML).is_file():
        with bookFile(src):
            createBook(src, settings.translate_dir)
    return detail(settings, folder.parent.name, folder.name)


# ---------- chia chương ----------

def sourceFile(settings: Any, year: str, title: str) -> Path:
    """File sách gốc (để xem trong vùng chia chương tay)."""
    _, _, book = openFolder(settings, year, title)
    if not book.src.is_file():
        raise Missing(f"Không tìm thấy file sách: {book.src.name}")
    return book.src


def outline(settings: Any, year: str, title: str) -> dict[str, Any]:
    """PDF: số trang. EPUB: danh sách spine (vị trí, tên trong mục lục, số chữ, vài chữ đầu) để tự chia chương."""
    _, cfg, _ = openFolder(settings, year, title)
    src = sourceFile(settings, year, title)
    with bookFile(src):
        return outlineOf(src, cfg.kind)


def outlineOf(src: Path, kind: str) -> dict[str, Any]:
    if kind == "pdf":
        import pymupdf

        with pymupdf.open(src) as doc:
            return {"kind": "pdf", "pages": doc.page_count}
    import zipfile

    from translate.epub.split import readInfo

    info = readInfo(src)
    spine = []
    with zipfile.ZipFile(src) as arc:
        for item in info.spine:
            try:
                raw = arc.read(item.href).decode("utf-8", errors="replace")
            except KeyError:
                raw = ""
            body = re.sub(r"(?is)<(script|style|head)\b.*?</\1\s*>", " ", raw)
            text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()
            spine.append({"index": item.index, "href": item.href, "title": item.toc_title or "",
                          "words": len(text.split()), "snippet": text[:160]})
    return {"kind": "epub", "spine": spine}


def suggestFor(settings: Any, year: str, title: str) -> list[dict[str, Any]]:
    from translate.suggest import suggestChapters

    _, cfg, book = openFolder(settings, year, title)
    if not book.src.is_file():
        raise ConfigError(f"Không tìm thấy file sách: {book.src}")
    with bookFile(book.src):
        return [asdict(ch) for ch in suggestChapters(book.src, cfg.kind)]


def isRange(val: Any) -> bool:
    return (isinstance(val, list) and len(val) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in val)
            and 1 <= val[0] <= val[1])


def parseChapter(raw: dict[str, Any], kind: str) -> Chapter:
    key = normKey(raw.get("key"))
    title = raw.get("title") or ""
    if not isinstance(title, str):
        raise ConfigError(f"Chương {key}: tên phải là chữ")
    pages, spine = raw.get("pages"), raw.get("spine")
    if kind == "pdf":
        if spine is not None:
            raise ConfigError(f"Chương {key}: sách PDF dùng khoảng trang, không dùng spine")
        if pages is not None and not isRange(pages):
            raise ConfigError(f"Chương {key}: khoảng trang phải là [đầu, cuối] với 1 ≤ đầu ≤ cuối")
    else:
        if pages is not None:
            raise ConfigError(f"Chương {key}: sách EPUB dùng spine, không dùng khoảng trang")
        ok = spine is None or isRange(spine) or (isinstance(spine, int) and not isinstance(spine, bool) and spine >= 1)
        if not ok:
            raise ConfigError(f"Chương {key}: spine phải là một số ≥ 1 hoặc [đầu, cuối]")
    return Chapter(key, title, pages, spine)


def saveChapters(settings: Any, year: str, title: str, chapters: list[dict[str, Any]]) -> dict[str, Any]:
    """Lưu bảng chương; warnings = chương đã tách (có file part) mà bị đổi khoảng hay bị bỏ."""
    folder, cfg, book = openFolder(settings, year, title)
    new = [parseChapter(c, cfg.kind) for c in chapters]
    if not new:
        raise ConfigError("Cần ít nhất một chương")
    keys = [c.key for c in new]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise ConfigError(f"Trùng khoá chương: {', '.join(dup)}")
    after = {c.key: (c.pages, c.spine) for c in new}
    warnings = [c.key for c in cfg.chapters
                if book.partPath(c.key).is_file() and after.get(c.key, ("x", "x")) != (c.pages, c.spine)]
    writeBook(folder, BookCfg(cfg.title, cfg.stem, cfg.source, cfg.kind, cfg.options, new))
    return {"detail": detail(settings, year, title), "warnings": warnings}


def rememberOptions(settings: Any, year: str, title: str, model: str, options: dict[str, Any]) -> None:
    """Ghi model + tuỳ chọn của lần chạy gần nhất vào [options] để lần sau điền sẵn.
    Tuỳ chọn của Translate được thay cả bộ (ô để trống thì không còn), tuỳ chọn khác (slide_template, slide_model của
    trang Slide) giữ nguyên."""
    folder, cfg, _ = openFolder(settings, year, title)
    others = {k: v for k, v in cfg.options.items() if k not in OPTION_KEYS}
    merged = {**others, "model": model, **options}
    writeOptions(folder, merged)                        # only [options]: hand comments elsewhere stay


def commandFor(settings: Any, run: dict[str, Any]) -> list[str]:
    try:
        folder = folderOf(str(run.get("year")), str(run.get("title")), settings.translate_dir)
    except ConfigError as exc:
        raise Missing(str(exc)) from None
    return buildCommand(folder, str(run.get("steps") or ""), list(run.get("keys") or []),
                        str(run.get("model") or ""), dict(run.get("options") or {}))


# ---------- đọc ----------

def readerSource(book: Book, key: str) -> tuple[str | None, Path | None]:
    for name, path in (("done", book.donePath(key)), ("docx", book.docxPath(key)), ("md", book.tranPath(key))):
        if path.is_file():
            return name, path
    return None, None


def outsideCode(text: str, fix: Any) -> str:
    """Áp fix(str) -> str cho phần chữ, bỏ qua khối code ``` / ~~~ và code nội dòng `...` (code mẫu giữ nguyên)."""
    out, prose, fence = [], [], None

    def flush() -> None:
        if prose:
            parts = re.split(r"(`[^`\n]*`)", "\n".join(prose))
            out.append("".join(p if k % 2 else fix(p) for k, p in enumerate(parts)))
            prose.clear()

    for line in text.split("\n"):
        mark = re.match(r"\s*(`{3,}|~{3,})", line)
        if fence is None and mark:
            flush()
            fence = mark.group(1)[0]
            out.append(line)
        elif fence is not None:
            out.append(line)
            if mark and mark.group(1)[0] == fence:
                fence = None
        else:
            prose.append(line)
    flush()
    return "\n".join(out)


def cleanMarks(text: str) -> str:
    """Bản dịch cho thẻ Đọc: chỉ bỏ mã chỉ mục EPUB mà LLM chép sang (chữ đậm bị Word tách run thì giữ nguyên)."""
    return outsideCode(text, lambda s: INDEX_MARK_RE.sub("", s))


def cleanText(text: str) -> str:
    """Bản Anh (text/<key>.txt) cho thẻ Đọc: bỏ rác do tách EPUB (mã chỉ mục, chữ đậm bị cắt), trừ trong code.
    Chỉ làm sạch bản trả về, không sửa file."""
    def join(m: re.Match) -> str:
        s, i, j = m.string, m.start(), m.end()
        glued = DROP_CAP_RE.fullmatch(s, max(0, i - 3), i) or s[i - 1] in "’'-" or s[j] in "’'"
        return "" if glued else " "               # còn lại: chỗ cắt vốn là dấu cách ("**Planner****and**")

    return outsideCode(text, lambda s: SPLIT_BOLD_RE.sub(join, INDEX_MARK_RE.sub("", s)))


def signature(name: str, path: Path) -> str:
    st = path.stat()
    return f"v{READ_VERSION}:{name}:{st.st_mtime_ns}:{st.st_size}"


_READ_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()


def readLock(out: Path) -> threading.Lock:
    """One lock per reading copy trans/read/<key>.md: a whole class opening a chapter whose DOCX just changed must not
    convert it 40 times at once (on Windows a replace fails while another request reads the file)."""
    with _LOCKS_GUARD:
        return _READ_LOCKS.setdefault(str(out).casefold(), threading.Lock())


def readChapter(settings: Any, year: str, title: str, key: str, raw: bool = True) -> dict[str, Any]:
    """Bản đọc theo thứ tự done/ -> docx/ -> bản thô md/ (bản thô chỉ khi raw: admin). DOCX được chuyển sang
    trans/read/<key>.md kèm mọi hình, tạo lại khi DOCX nguồn đổi (ghi dấu nguồn trong trans/read/<key>.src)."""
    from slide.docx2md import mdPart

    _, cfg, book = openFolder(settings, year, title)
    entry = entryOf(book, cfg, key)
    source, path = readerSource(book, key)
    if not raw and source in (None, "md"):
        raise Missing("Chương này chưa có bản để đọc")
    md = None
    if source == "md":
        md = path.read_text(encoding="utf-8")
    elif source:
        out, mark = book.readPath(key), book.readPath(key).with_suffix(".src")
        sig = signature(source, path)
        with readLock(out):                                 # check, convert, mark and read as one step
            if not out.is_file() or not mark.is_file() or mark.read_text(encoding="utf-8") != sig:
                try:
                    mdPart(path, out, key.lstrip("_"), allImages=True)
                except Exception as exc:   # DOCX hỏng / lạ: báo rõ thay vì lỗi 500
                    raise ConfigError(f"Không chuyển được DOCX {path.name} sang bản đọc: {shortPaths(str(exc))}") from exc
                mark.write_text(sig, encoding="utf-8")
            md = out.read_text(encoding="utf-8")
    text = book.textPath(key)
    original = cleanText(text.read_text(encoding="utf-8")) if text.is_file() else None
    if original is not None and cfg.kind == "pdf":      # plain text: headings come from the PDF's bookmarks
        original = markHeadings(original, chapterMarks(book, entry.get("pages")))
    return {"key": key, "title": entry["title"], "md": cleanMarks(md) if md is not None else None, "source": source,
            "original": original}


# ---------- Song ngữ, sách PDF: tiêu đề cho bản tiếng Anh ----------
# Bước 2 của sách PDF chỉ trích chữ trơn (không có tiêu đề), nên chế độ Song ngữ không có mốc để ghép từng phần với
# bản Việt. Mục lục (bookmark) của file PDF thường có đủ các mục nhỏ kèm số trang: các mục nằm trong số trang của
# chương được đánh dấu thành tiêu đề ở bản trả về cho thẻ Đọc (không sửa file text).

CHAPTER_RE = re.compile(r"^(chapter|appendix|part)\s+[\w.]+[.:]?\s*", re.I)


@lru_cache(maxsize=16)
def bookmarks(src: str, stamp: float) -> tuple[tuple[int, str, int], ...]:
    """Mục lục của file PDF: ((cấp, tên, trang), ...); file hỏng hay không mở được thì rỗng. stamp: giờ sửa file."""
    import pymupdf

    try:
        with pymupdf.open(src) as doc:
            return tuple((row[0], row[1], row[2]) for row in doc.get_toc())
    except Exception:
        return ()


def chapterMarks(book: Book, pages: Any) -> list[tuple[int, str]]:
    """Các mục của mục lục PDF nằm trong số trang của chương: [(cấp, tên)] theo thứ tự."""
    if not isinstance(pages, list) or len(pages) != 2:
        return []
    try:
        stamp = book.src.stat().st_mtime
    except OSError:                                     # source file moved or deleted: no headings
        return []
    first, last = pages
    return [(lvl, title.strip()) for lvl, title, page in bookmarks(str(book.src), stamp)
            if first <= page <= last and title.strip()]


def normHead(text: str) -> str:
    """So khớp tiêu đề: bỏ dấu, hoa thường, dấu câu; bỏ gạch nối mềm ở cuối dòng."""
    flat = unicodedata.normalize("NFKD", text).casefold().replace("\u2010", "").replace("\u00ad", "")
    return " ".join(re.sub(r"[^0-9a-z]+", " ", flat).split())


def markHeadings(text: str, marks: list[tuple[int, str]]) -> str:
    """Bản Anh của sách PDF (chữ trơn): dòng bắt đầu bằng # là chú thích code, không phải tiêu đề, nên giữ là chữ
    (\\#); mỗi mục của mục lục được tìm theo thứ tự trong chương (một dòng, hay vài dòng liền nhau khi tên chương bị
    ngắt) và thay bằng tiêu đề Markdown, cấp theo mục lục. Mục không tìm thấy thì bỏ qua."""
    lines: list[str | None] = [re.sub(r"^(\s*)#", r"\1\\#", line) for line in text.split("\n")]
    if not marks:
        return "\n".join(lines)
    top = min(lvl for lvl, _ in marks)
    rows = [i for i, line in enumerate(lines) if line.strip()]
    normed = [normHead(lines[i]) for i in rows]
    cursor = 0
    for lvl, title in marks:
        want = {normHead(title), normHead(CHAPTER_RE.sub("", title))} - {""}
        if not want:
            continue
        longest = max(len(w) for w in want)
        hit = None
        for start in range(cursor, len(rows)):
            joined = ""
            for more in range(5):                       # a title may run over a few lines
                if start + more >= len(rows):
                    break
                joined = f"{joined} {normed[start + more]}".strip()
                if joined in want:
                    hit = (start, more)
                    break
                if len(joined) > longest:
                    break
            if hit:
                break
        if hit is None:
            continue
        start, more = hit
        lines[rows[start]] = f"\n{'#' * min(6, lvl - top + 1)} {title}\n"
        for k in range(1, more + 1):
            lines[rows[start + k]] = None
        cursor = start + more + 1
    return "\n".join(line for line in lines if line is not None)


def imagePath(settings: Any, year: str, title: str, name: str) -> Path:
    _, _, book = openFolder(settings, year, title)
    if not IMAGE_RE.match(name or ""):
        raise Missing(f"Tên ảnh không hợp lệ: {name!r}")
    path = book.read_dir / "img" / name
    if not path.is_file():
        raise Missing(f"Không có ảnh {name}")
    return path


# ---------- duyệt, mở file ----------

def review(settings: Any, year: str, title: str, key: str) -> dict[str, Any]:
    """Đã duyệt: chép docx/ -> done/ CHỈ KHI done/ chưa có file (không bao giờ ghi đè bản đã sửa tay)."""
    _, cfg, book = openFolder(settings, year, title)
    entryOf(book, cfg, key)
    done, docx = book.donePath(key), book.docxPath(key)
    if not done.is_file():
        if not docx.is_file():
            raise ConfigError(f"Chương {key} chưa có DOCX để duyệt")
        done.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(docx, done)
    return entryOf(book, cfg, key)


def unreview(settings: Any, year: str, title: str, key: str) -> dict[str, Any]:
    """Bỏ duyệt: chuyển file trong done/ vào _old/done/ (thêm dấu thời gian), không xoá."""
    folder, cfg, book = openFolder(settings, year, title)
    entryOf(book, cfg, key)
    done = book.donePath(key)
    if not done.is_file():
        raise ConfigError(f"Chương {key} chưa được duyệt")
    dest = folder / "_old" / "done" / f"{done.stem}.{datetime.now():%Y%m%d-%H%M%S}.docx"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(done), dest)
    return entryOf(book, cfg, key)


def openPath(settings: Any, year: str, title: str, what: str, key: str | None,
             opener: Callable[[Path], None]) -> Path:
    """Mở DOCX (bản done/ nếu có, không thì docx/) hoặc thư mục sách bằng app mặc định của máy chạy thư viện."""
    folder, cfg, book = openFolder(settings, year, title)
    if what == "folder":
        path = folder
    elif what == "docx":
        entryOf(book, cfg, key or "")
        path = next((p for p in (book.donePath(key), book.docxPath(key)) if p.is_file()), None)
        if path is None:
            raise Missing(f"Chương {key} chưa có DOCX")
    else:
        raise ConfigError(f"Không mở được {what!r}")
    opener(path)
    return path

