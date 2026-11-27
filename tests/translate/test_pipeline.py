"""translate/pipeline.py với thư mục data/<năm>/<tên>/ và book.toml."""
from pathlib import Path

from translate import pipeline
from translate.workspace import BookCfg, Chapter, writeBook
from utils import config


def makeBook(tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.setattr(config, "ROOT_DIR", tmp_path)
    folder = tmp_path / "data" / "2024" / "X"
    writeBook(folder, BookCfg("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf", {}, [Chapter("01", pages=[1, 1])]))
    return folder


def test_step1_without_source_file(tmp_path, monkeypatch, capsys):
    folder = makeBook(tmp_path, monkeypatch)          # BOOKS/X (2024).pdf không tồn tại
    assert pipeline.main(["-i", str(folder), "--step", "1"]) == 1
    assert "Không tìm thấy file sách" in capsys.readouterr().err
