"""Book: đường dẫn từng chương theo cấu trúc data/<năm>/<tên>/trans|slide, mở sách theo 3 cách."""
from pathlib import Path

import pytest

from translate.workspace import BookCfg, Chapter, writeBook
from utils import config
from utils.bookdir import Book, openBook
from utils.config import ConfigError


def setup(tmp_path: Path, monkeypatch, chapters=None, kind="pdf") -> Path:
    """READBOOK giả ở tmp_path: BOOKS/X (2024).pdf và data/2024/X/book.toml."""
    monkeypatch.setattr(config, "ROOT_DIR", tmp_path)
    src = tmp_path / "BOOKS" / f"X (2024).{kind}"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"%PDF")
    folder = tmp_path / "data" / "2024" / "X"
    writeBook(folder, BookCfg("X", "X (2024)", f"BOOKS/X (2024).{kind}", kind, {},
                              chapters if chapters is not None
                              else [Chapter("01", "One", pages=[1, 2]), Chapter("_02", "Two", pages=[3, 4])]))
    return folder


def test_paths_new_layout(tmp_path):
    w = tmp_path / "W"
    book = Book("T", "pdf", tmp_path / "T.pdf", w, {"01": [1, 2]})
    assert book.partPath("01") == w / "trans" / "part" / "01.pdf"
    assert book.textPath("01") == w / "trans" / "text" / "01.txt"
    assert book.tranPath("01") == w / "trans" / "md" / "01.md"
    assert book.docxPath("01") == w / "trans" / "docx" / "T_01.docx"
    assert book.donePath("01") == w / "trans" / "done" / "T_01.docx"
    assert book.readPath("01") == w / "trans" / "read" / "01.md"
    assert book.mani_path == w / "trans" / "manifest.json"
    assert book.mdPath("01") == w / "slide" / "md" / "01.md"
    assert book.sumPath("01") == w / "slide" / "sum" / "01.md"
    assert book.slidePath("01") == w / "slide" / "section" / "01.md"
    assert book.pptxPath("01") == w / "slide" / "pptx" / "T_01.pptx"
    assert book.pdfPath("_part1") == w / "slide" / "pdf" / "T_part1.pdf"
    assert (book.docx_dir, book.done_dir, book.slide_dir) == (w / "trans" / "docx", w / "trans" / "done", w / "slide")
    epub = Book("T", "epub", tmp_path / "T.epub", w, {"01": 5})
    assert epub.partPath("01") == w / "trans" / "part" / "01.xhtml"


def test_open_three_ways(tmp_path, monkeypatch):
    folder = setup(tmp_path, monkeypatch)
    for arg in (folder, folder / "book.toml", tmp_path / "BOOKS" / "X (2024).pdf"):
        book = openBook(arg)
        assert book.work == folder
        assert book.name == "X" and book.kind == "pdf"
        assert book.src == tmp_path / "BOOKS" / "X (2024).pdf"
        assert book.keys == ["01", "02"] and book.plan["02"] == [3, 4]


def test_open_without_toml(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT_DIR", tmp_path)
    src = tmp_path / "BOOKS" / "Y (2023).pdf"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"%PDF")
    with pytest.raises(ConfigError, match="--init"):
        openBook(src)


def test_open_missing_source(tmp_path, monkeypatch):
    folder = setup(tmp_path, monkeypatch)
    (tmp_path / "BOOKS" / "X (2024).pdf").unlink()
    book = openBook(folder)
    assert book.src.name == "X (2024).pdf" and not book.src.exists()


def test_dup_keys(tmp_path, monkeypatch):
    folder = setup(tmp_path, monkeypatch, chapters=[Chapter("01", pages=[1, 2]), Chapter("_01", pages=[3, 4])])
    with pytest.raises(ConfigError, match="trùng"):
        openBook(folder)


def test_epub_plan_uses_spine(tmp_path, monkeypatch):
    folder = setup(tmp_path, monkeypatch, kind="epub", chapters=[Chapter("01", spine=5), Chapter("02", spine=[6, 7])])
    assert openBook(folder).plan == {"01": 5, "02": [6, 7]}


def test_empty_plan_rejected(tmp_path, monkeypatch):
    folder = setup(tmp_path, monkeypatch, chapters=[])
    with pytest.raises(ConfigError, match="chương"):
        openBook(folder)
