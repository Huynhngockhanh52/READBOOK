"""Trạng thái từng chương đọc từ file trên đĩa."""
from pathlib import Path

from translate.status import STEPS, bookSummary, chapterStatus
from translate.workspace import BookCfg, Chapter, writeBook
from utils import config
from utils.bookdir import openBook


def makeBook(tmp_path: Path, monkeypatch, with_source=True):
    monkeypatch.setattr(config, "ROOT_DIR", tmp_path)
    if with_source:
        (tmp_path / "BOOKS").mkdir()
        (tmp_path / "BOOKS" / "X (2024).pdf").write_bytes(b"%PDF")
    folder = tmp_path / "data" / "2024" / "X"
    writeBook(folder, BookCfg("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf", {},
                              [Chapter("01", "One", pages=[1, 2]), Chapter("02", "Two", pages=[3, 4])]))
    return openBook(folder)


def touch(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")


def test_chapter_status(tmp_path, monkeypatch):
    book = makeBook(tmp_path, monkeypatch)
    for p in (book.partPath("01"), book.textPath("01"), book.tranPath("01"),
              book.partPath("02"), book.textPath("02"), book.tranPath("02"), book.docxPath("02")):
        touch(p)
    st = {c["key"]: c for c in chapterStatus(book)}
    assert STEPS == ("part", "text", "md", "docx", "done")
    assert st["01"]["steps"] == {"part": True, "text": True, "md": True, "docx": False, "done": False}
    assert st["01"]["reader"] == "md" and st["01"]["title"] == "One" and st["01"]["pages"] == [1, 2]
    assert st["02"]["reader"] == "docx"
    touch(book.donePath("02"))
    assert {c["key"]: c for c in chapterStatus(book)}["02"]["reader"] == "done"


def test_no_reader_before_translation(tmp_path, monkeypatch):
    book = makeBook(tmp_path, monkeypatch)
    assert chapterStatus(book)[0]["reader"] is None


def test_summary(tmp_path, monkeypatch):
    book = makeBook(tmp_path, monkeypatch)
    touch(book.partPath("01"))
    touch(book.partPath("02"))
    touch(book.tranPath("01"))
    s = bookSummary(book.work)
    assert (s["year"], s["title"], s["stem"], s["kind"], s["source_ok"], s["chapters"]) == ("2024", "X", "X (2024)", "pdf", True, 2)
    assert s["counts"] == {"part": 2, "text": 0, "md": 1, "docx": 0, "done": 0}
    assert isinstance(s["updated"], float)


def test_summary_source_missing(tmp_path, monkeypatch):
    book = makeBook(tmp_path, monkeypatch, with_source=False)
    touch(book.tranPath("02"))
    s = bookSummary(book.work)
    assert s["source_ok"] is False and s["counts"]["md"] == 1


def test_summary_without_files(tmp_path, monkeypatch):
    book = makeBook(tmp_path, monkeypatch)
    assert bookSummary(book.work)["updated"] is None
