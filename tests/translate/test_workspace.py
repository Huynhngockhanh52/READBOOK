"""Thư mục sách dịch data/<năm>/<tên>/ và file book.toml."""
from pathlib import Path

import pytest

from translate.workspace import (
    UNKNOWN, BookCfg, Chapter, bookFolder, bookIdOf, folderOf, listBooks, normKey, readBook, splitStem,
    writeBook,
)
from utils.config import ConfigError


def makeBook(folder: Path, kind: str = "pdf") -> BookCfg:
    cfg = BookCfg(title=folder.name, stem=f"{folder.name} ({folder.parent.name})", source="BOOKS/x.pdf", kind=kind,
                  options={}, chapters=[Chapter("01", "One", pages=[1, 2])])
    writeBook(folder, cfg)
    return cfg


def test_split_stem():
    assert splitStem("Prompt Engineering for LLMs (2025)") == ("Prompt Engineering for LLMs", "2025")
    assert splitStem("Context Engineering (2026) MEAP") == ("Context Engineering MEAP", "2026")
    assert splitStem("No Year Book") == ("No Year Book", UNKNOWN)


def test_book_folder(tmp_path):
    assert bookFolder("Prompt Engineering for LLMs (2025)", tmp_path) == tmp_path / "2025" / "Prompt Engineering for LLMs"
    assert bookFolder("No Year Book", tmp_path) == tmp_path / "unknown" / "No Year Book"


def test_toml_round_trip(tmp_path):
    cfg = BookCfg(title='C# & "Tips" \\ x', stem="C# & Tips (2024)", source="BOOKS/C# & Tips (2024).pdf", kind="pdf",
                  options={"model": "codex", "columns": 1, "ocr": False},
                  chapters=[Chapter("preface", "Preface", pages=[11, 14]), Chapter("01", "Intro", pages=[19, 31])])
    writeBook(tmp_path, cfg)
    assert readBook(tmp_path) == cfg
    assert (tmp_path / "book.toml").read_text(encoding="utf-8").startswith("# Do app ghi")


def test_epub_spine(tmp_path):
    cfg = BookCfg(title="E", stem="E (2026)", source="BOOKS/E (2026).epub", kind="epub", options={},
                  chapters=[Chapter("01", "A", spine=6), Chapter("02", "B", spine=[7, 8]), Chapter("03")])
    writeBook(tmp_path, cfg)
    back = readBook(tmp_path)
    assert back == cfg
    assert back.chapters[0].spine == 6 and back.chapters[1].spine == [7, 8] and back.chapters[2].spine is None


def test_folder_of(tmp_path):
    makeBook(tmp_path / "2025" / "Good Book")
    assert folderOf("2025", "Good Book", tmp_path) == tmp_path / "2025" / "Good Book"
    assert bookIdOf(tmp_path / "2025" / "Good Book") == ("2025", "Good Book")


@pytest.mark.parametrize("year,title", [("..", "x"), ("2025", "../x"), ("2025", "a/b"), ("2025", "a\\b"),
                                        ("abcd", "x"), ("2025", ".."), ("2025", ""), ("2025", "Missing")])
def test_folder_of_rejects(tmp_path, year, title):
    makeBook(tmp_path / "2025" / "Good Book")
    (tmp_path / "2025" / "Missing").mkdir()            # a folder without book.toml is not a book
    with pytest.raises(ConfigError):
        folderOf(year, title, tmp_path)


def test_norm_key():
    assert normKey("_part1") == "part1"
    assert normKey("01") == "01"
    with pytest.raises(ConfigError):
        normKey("a/b")


def test_list_books_order(tmp_path):
    for rel in ("2025/C", "unknown/Z", "2026/B", "2025/A"):
        makeBook(tmp_path / rel)
    (tmp_path / "2025" / "NoToml").mkdir()
    (tmp_path / "management").mkdir()
    assert [p.relative_to(tmp_path).as_posix() for p in listBooks(tmp_path)] == ["2026/B", "2025/A", "2025/C", "unknown/Z"]
