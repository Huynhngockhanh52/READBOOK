"""Các việc của trang Slide trên web: trạng thái chương, danh sách slide, file tải về, lệnh cho hàng đợi."""
import os
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from slide import service
from tests.slide.test_deck import makeDeck
from translate.service import Missing
from translate.workspace import BookCfg, Chapter, readBook, writeBook
from utils.config import ConfigError, getRoot


@pytest.fixture
def settings(tmp_path):
    return SimpleNamespace(translate_dir=tmp_path / "data")


def makeBook(settings, options=None) -> Path:
    """2024/X: chương 01 đã duyệt, có PPTX (base_red, 2 slide) và PDF; chương 02 chưa có gì."""
    folder = settings.translate_dir / "2024" / "X"
    writeBook(folder, BookCfg("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf",
                              {"model": "claude", "columns": 2} if options is None else options,
                              [Chapter("01", "Chapter 1: Start", pages=[1, 2]), Chapter("02", "Two", pages=[3, 4])]))
    done = folder / "trans" / "done" / "X_01.docx"
    done.parent.mkdir(parents=True)
    done.write_bytes(b"docx")
    pptx = folder / "slide" / "pptx" / "X_01.pptx"
    pptx.parent.mkdir(parents=True)
    makeDeck(pptx, "template:base_red")
    os.utime(pptx, (time.time() - 100, time.time() - 100))
    pdf = folder / "slide" / "pdf" / "X_01.pdf"
    pdf.parent.mkdir(parents=True)
    pdf.write_bytes(b"%PDF")
    return folder


def test_detail_rows(settings):
    folder = makeBook(settings)
    d = service.detail(settings, "2024", "X")
    assert (d["template"], d["model"]) == ("base_red", "claude")
    assert {"base_red", "base_blue"} <= set(d["templates"])
    one, two = d["chapters"]
    assert one["steps"] == {"done": True, "md": False, "sum": False, "section": False, "pptx": True, "pdf": True}
    assert (one["pdf_stale"], one["template"], one["slides"], one["title"]) == (False, "base_red", 2, "Chapter 1: Start")
    assert isinstance(one["updated"], float)
    assert not any(two["steps"].values()) and (two["slides"], two["template"], two["updated"]) == (None, None, None)
    os.utime(folder / "slide" / "pptx" / "X_01.pptx", None)          # PPTX dựng lại sau PDF
    os.utime(folder / "slide" / "pdf" / "X_01.pdf", (time.time() - 50, time.time() - 50))
    assert service.detail(settings, "2024", "X")["chapters"][0]["pdf_stale"] is True


def test_template_choice_remembered_or_default(settings):
    makeBook(settings, {"slide_template": "base_blue", "slide_model": "gemini"})
    d = service.detail(settings, "2024", "X")
    assert (d["template"], d["model"]) == ("base_blue", "gemini")
    writeBook(settings.translate_dir / "2024" / "X",
              BookCfg("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf", {"slide_template": "da_xoa"}, [Chapter("01")]))
    d = service.detail(settings, "2024", "X")
    assert (d["template"], d["model"]) == ("base_red", "codex")


def test_list_counts(settings):
    makeBook(settings)
    [b] = service.listForWeb(settings)
    assert (b["year"], b["title"], b["chapters"]) == ("2024", "X", 2)
    assert b["counts"] == {"done": 1, "md": 0, "sum": 0, "section": 0, "pptx": 1, "pdf": 1}


def test_slides_and_files(settings):
    folder = makeBook(settings)
    s = service.slides(settings, "2024", "X", "01")
    assert (s["key"], s["title"], s["template"], s["count"]) == ("01", "Chapter 1: Start", "base_red", 2)
    assert s["slides"][0] == {"n": 1, "title": "Mở đầu", "notes": "Lời giảng 1", "page": 1, "hidden": False}
    assert service.pdfFile(settings, "2024", "X", "01") == folder / "slide" / "pdf" / "X_01.pdf"
    assert service.pptxFile(settings, "2024", "X", "01") == folder / "slide" / "pptx" / "X_01.pptx"


def test_missing_files(settings):
    makeBook(settings)
    for call in (service.slides, service.pdfFile, service.pptxFile):
        with pytest.raises(Missing):
            call(settings, "2024", "X", "02")
        with pytest.raises(Missing):
            call(settings, "2024", "X", "99")
    with pytest.raises(Missing):
        service.detail(settings, "2024", "Nope")


def test_open_path(settings):
    folder = makeBook(settings)
    opened = []
    assert service.openPath(settings, "2024", "X", "folder", None, opened.append) == folder / "slide"
    assert service.openPath(settings, "2024", "X", "pptx", "01", opened.append) == folder / "slide" / "pptx" / "X_01.pptx"
    with pytest.raises(Missing):
        service.openPath(settings, "2024", "X", "section", "01", opened.append)      # chưa có nội dung slide
    with pytest.raises(ConfigError):
        service.openPath(settings, "2024", "X", "book.toml", None, opened.append)
    assert opened == [folder / "slide", folder / "slide" / "pptx" / "X_01.pptx"]


def test_build_command(settings):
    folder = makeBook(settings)
    cmd = service.buildCommand(folder, "53", ["02"], "claude", {"template": "base_blue", "overwrite": True, "timeout": 60},
                               python="py")
    assert cmd == ["py", str(getRoot() / "src" / "code" / "slide" / "pipeline.py"), "-i", str(folder), "-s", "35",
                   "-m", "claude", "-p", "02", "-t", "base_blue", "--overwrite", "--timeout", "60"]
    assert service.buildCommand(folder, "5", [], "codex", {"overwrite": False}, python="py")[-4:] == ["-s", "5", "-m", "codex"]
    for steps, keys, model, opts in (("6", [], "codex", {}), ("", [], "codex", {}), ("1", [], "gpt", {}),
                                     ("1", ["99"], "codex", {}), ("1", [], "codex", {"rm": True}),
                                     ("1", [], "codex", {"template": "nope"}), ("1", [], "codex", {"limit": 0}),
                                     ("1", [], "codex", {"overwrite": 1})):
        with pytest.raises(ConfigError):
            service.buildCommand(folder, steps, keys, model, opts)


def test_command_for_and_pid_file(settings):
    folder = makeBook(settings)
    run = {"kind": "slide", "year": "2024", "title": "X", "steps": "45", "keys": ["01"], "model": "codex", "options": {}}
    assert service.commandFor(settings, run)[-4:] == ["-m", "codex", "-p", "01"]
    assert service.pidFile(settings, run) == folder / "slide" / "pdf" / ".powerpoint.pid"
    with pytest.raises(Missing):
        service.commandFor(settings, {**run, "title": "Nope"})


def test_remember_options_merge(settings):
    folder = makeBook(settings)
    service.rememberOptions(settings, "2024", "X", "gemini", "base_blue")
    assert readBook(folder).options == {"model": "claude", "columns": 2, "slide_model": "gemini",
                                        "slide_template": "base_blue"}
    service.rememberOptions(settings, "2024", "X", "codex", None)
    assert readBook(folder).options["slide_template"] == "base_blue"


def test_rows_tell_which_docx_slides_start_from(settings):
    """Slide làm từ bản đã duyệt (done/); chưa duyệt thì từ docx/; không có cả hai thì chưa làm được."""
    folder = makeBook(settings)
    rows = {r["key"]: r for r in service.detail(settings, "2024", "X")["chapters"]}
    assert (rows["01"]["source"], rows["02"]["source"]) == ("done", None)
    unapproved = folder / "trans" / "docx" / "X_02.docx"
    unapproved.parent.mkdir(parents=True)
    unapproved.write_bytes(b"docx")
    rows = {r["key"]: r for r in service.detail(settings, "2024", "X")["chapters"]}
    assert (rows["01"]["source"], rows["02"]["source"]) == ("done", "docx")
    assert rows["02"]["steps"]["done"] is False                         # cột Duyệt vẫn là "chưa duyệt"
