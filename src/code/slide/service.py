"""Các việc của trang Slide trên web: trạng thái từng chương, danh sách slide, file để xem / tải, mở file,
lệnh chạy slide/pipeline.py cho hàng đợi, nhớ template và model của mỗi cuốn.

Sách là các cuốn dịch trong data/<năm>/<Tên sách>/ (cùng Translate); đầu vào của slide là bản đã duyệt trans/done/,
chưa duyệt thì bản trong trans/docx/ (row["source"]).
settings chỉ cần translate_dir. Lỗi nhập sai là ConfigError (422); không có sách / chương / file là Missing (404).
Mọi đường dẫn do server tự ghép từ thư mục sách.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable

from slide import deck
from slide.pdf import PID_NAME
from translate.service import Missing, openFolder
from translate.status import bookFrom
from translate.workspace import BookCfg, bookIdOf, folderOf, listBooks, readBook, writeOptions
from utils.bookdir import Book
from utils.config import TPL_DIR, ConfigError, getRoot
from utils.llm import MODELS


STEPS = ("done", "md", "sum", "section", "pptx", "pdf")
DEFAULT_TEMPLATE = "base_red"
OPTIONS = ("template", "overwrite", "limit", "timeout")


def isInt(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def listTemplates() -> list[str]:
    """Các template dùng được: có đủ <tên>.pptx và <tên>.yaml trong src/assets/templates/."""
    return sorted(p.stem for p in TPL_DIR.glob("*.yaml") if p.with_suffix(".pptx").is_file())


def stepFiles(book: Book, key: str) -> dict[str, Path]:
    return {"done": book.donePath(key), "md": book.mdPath(key), "sum": book.sumPath(key),
            "section": book.slidePath(key), "pptx": book.pptxPath(key), "pdf": book.pdfPath(key)}


def mtime(path: Path) -> float | None:
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def chapterRows(book: Book, cfg: BookCfg) -> list[dict[str, Any]]:
    titles = {ch.key: ch.title for ch in cfg.chapters}
    out = []
    for key in book.keys:
        files = stepFiles(book, key)
        steps = {s: p.is_file() for s, p in files.items()}
        pptx_t, pdf_t = mtime(files["pptx"]), mtime(files["pdf"])
        source = "done" if steps["done"] else "docx" if book.docxPath(key).is_file() else None   # bản slide lấy (bước 1)
        out.append({
            "key": key, "title": titles.get(key, ""), "steps": steps, "source": source,
            "pdf_stale": bool(pptx_t and pdf_t and pptx_t > pdf_t),
            "template": deck.templateOf(files["pptx"]) if steps["pptx"] else None,
            "slides": deck.slideCount(files["pptx"]) if steps["pptx"] else None,
            "updated": pdf_t,
        })
    return out


def lastChange(folder: Path) -> float | None:
    times = [p.stat().st_mtime for sub in ("trans/done", "slide") for p in (folder / sub).rglob("*") if p.is_file()]
    return max(times) if times else None


def listForWeb(settings: Any) -> list[dict[str, Any]]:
    out = []
    for folder in listBooks(settings.translate_dir):
        year, title = bookIdOf(folder)
        try:
            cfg = readBook(folder)
            rows = chapterRows(bookFrom(folder, cfg), cfg)
        except ConfigError as exc:                      # book.toml sửa tay bị sai: vẫn hiện để biết mà sửa
            out.append({"year": year, "title": title, "error": str(exc)})
            continue
        out.append({"year": year, "title": title, "stem": cfg.stem, "chapters": len(rows),
                    "counts": {s: sum(r["steps"][s] for r in rows) for s in STEPS}, "updated": lastChange(folder)})
    return out


def listForClass(settings: Any, books: dict[tuple[str, str], frozenset[str]]) -> list[dict[str, Any]]:
    """Danh sách cho tài khoản lớp: những cuốn được cấp còn trong data/, số chương được cấp và số chương đã có PDF."""
    out = []
    for folder in listBooks(settings.translate_dir):
        year, title = bookIdOf(folder)
        keys = books.get((year, title))
        if not keys:
            continue
        try:
            cfg = readBook(folder)
        except ConfigError:
            continue
        book = bookFrom(folder, cfg)
        mine = [k for k in book.keys if k in keys]
        if not mine:                                    # every granted chapter is gone from book.toml
            continue
        out.append({"year": year, "title": title, "stem": cfg.stem, "chapters": len(mine),
                    "ready": sum(book.pdfPath(k).is_file() for k in mine)})
    return out


def detailForClass(settings: Any, year: str, title: str, keys: frozenset[str]) -> dict[str, Any]:
    """Một cuốn cho tài khoản lớp: chỉ các chương được cấp, chỉ những gì thẻ Xem cần (không template, model)."""
    _, cfg, book = openFolder(settings, year, title)
    rows = [{"key": r["key"], "title": r["title"], "steps": {"pptx": r["steps"]["pptx"], "pdf": r["steps"]["pdf"]},
             "slides": r["slides"], "updated": r["updated"]} for r in chapterRows(book, cfg) if r["key"] in keys]
    return {"year": year, "title": title, "stem": cfg.stem, "chapters": rows}


def detail(settings: Any, year: str, title: str) -> dict[str, Any]:
    folder, cfg, book = openFolder(settings, year, title)
    templates = listTemplates()
    chosen = cfg.options.get("slide_template")
    return {"year": year, "title": title, "stem": cfg.stem,
            "template": chosen if chosen in templates else DEFAULT_TEMPLATE, "templates": templates,
            "model": cfg.options.get("slide_model") or cfg.options.get("model") or "codex",
            "chapters": chapterRows(book, cfg)}


def chapterOf(settings: Any, year: str, title: str, key: str) -> tuple[Path, BookCfg, Book]:
    folder, cfg, book = openFolder(settings, year, title)
    if key not in book.plan:
        raise Missing(f"Không có chương {key!r}")
    return folder, cfg, book


def pptxFile(settings: Any, year: str, title: str, key: str) -> Path:
    _, _, book = chapterOf(settings, year, title, key)
    path = book.pptxPath(key)
    if not path.is_file():
        raise Missing(f"Chương {key} chưa có slide PowerPoint (bước 4)")
    return path


def pdfFile(settings: Any, year: str, title: str, key: str) -> Path:
    _, _, book = chapterOf(settings, year, title, key)
    path = book.pdfPath(key)
    if not path.is_file():
        raise Missing(f"Chương {key} chưa có PDF (bước 5)")
    return path


def slides(settings: Any, year: str, title: str, key: str) -> dict[str, Any]:
    """Danh sách slide của một chương, đọc từ chính file PPTX (khớp với PDF)."""
    _, cfg, book = chapterOf(settings, year, title, key)
    pptx = pptxFile(settings, year, title, key)
    items = deck.slideList(pptx)
    name = next((ch.title for ch in cfg.chapters if ch.key == key), "")
    return {"key": key, "title": name, "template": deck.templateOf(pptx), "count": len(items),
            "updated": mtime(book.pdfPath(key)), "slides": items}


def openPath(settings: Any, year: str, title: str, what: str, key: str | None,
             opener: Callable[[Path], None]) -> Path:
    """Mở thư mục slide/, file nội dung slide (section/<k>.md) hoặc PPTX bằng app mặc định của máy chạy thư viện."""
    folder, _, book = openFolder(settings, year, title)
    if what == "folder":
        path = book.slide_dir
        path.mkdir(parents=True, exist_ok=True)
    elif what in ("section", "pptx"):
        _, _, book = chapterOf(settings, year, title, key or "")
        path = book.slidePath(key) if what == "section" else book.pptxPath(key)
        if not path.is_file():
            raise Missing(f"Chương {key} chưa có {'nội dung slide (bước 3)' if what == 'section' else 'file PPTX (bước 4)'}")
    else:
        raise ConfigError(f"Không mở được {what!r}")
    opener(path)
    return path


# ---------- hàng đợi ----------

def buildCommand(folder: Path, steps: str, keys: list[str], model: str, options: dict[str, Any],
                 python: str = sys.executable) -> list[str]:
    """Lệnh chạy slide/pipeline.py cho một lượt; tham số sai thì ConfigError (kiểm tra trước khi xếp hàng)."""
    if not steps or any(c not in "12345" for c in steps):
        raise ConfigError(f"Bước chỉ gồm các số 1-5, ví dụ 12345 hoặc 45: {steps!r}")
    if model not in MODELS:
        raise ConfigError(f"Model không hợp lệ: {model!r} (chọn một trong {', '.join(MODELS)})")
    known = [ch.key for ch in readBook(folder).chapters]
    bad = [k for k in keys if k not in known]
    if bad:
        raise ConfigError(f"Không có chương {', '.join(bad)} trong book.toml")
    unknown = set(options) - set(OPTIONS)
    if unknown:
        raise ConfigError(f"Tuỳ chọn không hợp lệ: {', '.join(sorted(unknown))}")
    cmd = [python, str(getRoot() / "src" / "code" / "slide" / "pipeline.py"),
           "-i", str(folder), "-s", "".join(sorted(set(steps))), "-m", model]
    if keys:
        cmd += ["-p", ",".join(keys)]
    if "template" in options:
        if options["template"] not in listTemplates():
            raise ConfigError(f"Không có template {options['template']!r} (có: {', '.join(listTemplates())})")
        cmd += ["-t", options["template"]]
    if "overwrite" in options:
        if not isinstance(options["overwrite"], bool):
            raise ConfigError("overwrite phải là true/false")
        if options["overwrite"]:
            cmd.append("--overwrite")
    for name in ("limit", "timeout"):
        if name in options:
            if not isInt(options[name]) or options[name] < 1:
                raise ConfigError(f"{name} phải là số nguyên > 0")
            cmd += [f"--{name}", str(options[name])]
    return cmd


def runFolder(settings: Any, run: dict[str, Any]) -> Path:
    try:
        return folderOf(str(run.get("year")), str(run.get("title")), settings.translate_dir)
    except ConfigError as exc:
        raise Missing(str(exc)) from None


def commandFor(settings: Any, run: dict[str, Any]) -> list[str]:
    return buildCommand(runFolder(settings, run), str(run.get("steps") or ""), list(run.get("keys") or []),
                        str(run.get("model") or ""), dict(run.get("options") or {}))


def pidFile(settings: Any, run: dict[str, Any]) -> Path:
    """File PID của PowerPoint mà bước 5 của lượt này mở (để nút Dừng tắt đúng bản đó)."""
    return runFolder(settings, run) / "slide" / "pdf" / PID_NAME


def rememberOptions(settings: Any, year: str, title: str, model: str, template: str | None) -> None:
    """Ghi model + template của lần chạy slide gần nhất vào [options] (gộp, không xoá tuỳ chọn của Translate)."""
    folder, cfg, _ = openFolder(settings, year, title)
    options = {**cfg.options, "slide_model": model}
    if template:
        options["slide_template"] = template
    writeOptions(folder, options)                       # only [options]: hand comments elsewhere stay
