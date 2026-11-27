"""slide/pipeline.py: 5 bước (5 = PDF), giữ bản cũ khi làm lại."""
import re
from pathlib import Path

from slide import pdf, pipeline
from translate.workspace import BookCfg, Chapter, writeBook
from utils import config


def makeBook(tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.setattr(config, "ROOT_DIR", tmp_path)          # logs/ vào thư mục tạm
    folder = tmp_path / "data" / "2024" / "X"
    writeBook(folder, BookCfg("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf", {}, [Chapter("01", pages=[1, 1])]))
    return folder


def test_step5_through_main(tmp_path, monkeypatch):
    folder = makeBook(tmp_path, monkeypatch)
    pptx = folder / "slide" / "pptx" / "X_01.pptx"
    pptx.parent.mkdir(parents=True)
    pptx.write_bytes(b"pptx")
    monkeypatch.setattr(pdf, "findPowerPoint", lambda: Path("POWERPNT.EXE"))

    def convert(src, out):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"%PDF")
        return "xong"
    monkeypatch.setattr(pdf, "convert", convert)
    assert pipeline.main(["-i", str(folder), "-s", "5"]) == 0
    assert (folder / "slide" / "pdf" / "X_01.pdf").is_file()
    assert pipeline.main(["-i", str(folder), "-s", "6"]) == 1


def test_default_steps_are_one_to_five():
    assert pipeline.parseArgs(["-i", "x"]).step == "12345"


def test_keep_old_copies_before_overwrite(tmp_path, monkeypatch):
    folder = makeBook(tmp_path, monkeypatch)
    book = pipeline.openBook(folder)
    sec = book.slidePath("01")
    sec.parent.mkdir(parents=True)
    sec.write_text("bản sửa tay", encoding="utf-8")
    first = pipeline.keepOld(book, [sec, book.sumPath("01")])          # sum/01.md không có: bỏ qua
    second = pipeline.keepOld(book, [sec])                              # cùng giây: không ghi đè bản trước
    assert len(first) == 1 and len(second) == 1 and first[0] != second[0]
    for copy in first + second:
        assert copy.parent == folder / "slide" / "_old" / "section"
        assert re.fullmatch(r"01\.\d{8}-\d{6}(-\d+)?\.md", copy.name)
        assert copy.read_text(encoding="utf-8") == "bản sửa tay"
    assert sec.read_text(encoding="utf-8") == "bản sửa tay"


def test_overwrite_keeps_old_pptx(tmp_path, monkeypatch):
    from tests.slide.test_md2pptx import SECTION

    folder = makeBook(tmp_path, monkeypatch)
    sec = folder / "slide" / "section" / "01.md"
    sec.parent.mkdir(parents=True)
    sec.write_text(SECTION, encoding="utf-8")
    old = folder / "slide" / "pptx" / "X_01.pptx"
    old.parent.mkdir(parents=True)
    old.write_bytes(b"pptx sua tay")
    assert pipeline.main(["-i", str(folder), "-s", "4", "--overwrite"]) == 0
    kept = list((folder / "slide" / "_old" / "pptx").glob("X_01.*.pptx"))
    assert len(kept) == 1 and kept[0].read_bytes() == b"pptx sua tay"
    assert old.read_bytes() != b"pptx sua tay"


def simpleDocx(path: Path, text: str) -> None:
    from docx import Document
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    doc.add_paragraph(text)
    doc.save(str(path))


def test_step1_uses_unapproved_docx(tmp_path, monkeypatch):
    """Chương chưa duyệt: bước 1 lấy bản trong trans/docx/ (như thẻ Đọc), log ghi rõ là bản chưa duyệt."""
    folder = makeBook(tmp_path, monkeypatch)
    simpleDocx(folder / "trans" / "docx" / "X_01.docx", "Bản chưa duyệt")
    assert pipeline.main(["-i", str(folder), "-s", "1", "-p", "01"]) == 0
    assert "Bản chưa duyệt" in (folder / "slide" / "md" / "01.md").read_text(encoding="utf-8")
    log = (tmp_path / "logs" / "slide1.log").read_text(encoding="utf-8")
    assert "chưa duyệt" in log and "docx/" in log


def test_step1_prefers_approved_docx(tmp_path, monkeypatch):
    folder = makeBook(tmp_path, monkeypatch)
    simpleDocx(folder / "trans" / "docx" / "X_01.docx", "Bản chưa duyệt")
    simpleDocx(folder / "trans" / "done" / "X_01.docx", "Bản đã duyệt")
    assert pipeline.main(["-i", str(folder), "-s", "1", "-p", "01"]) == 0
    md = (folder / "slide" / "md" / "01.md").read_text(encoding="utf-8")
    assert "Bản đã duyệt" in md and "Bản chưa duyệt" not in md


def test_step1_without_any_docx_names_both_folders(tmp_path, monkeypatch, capsys):
    folder = makeBook(tmp_path, monkeypatch)
    assert pipeline.main(["-i", str(folder), "-s", "1", "-p", "01"]) == 1
    err = capsys.readouterr().err
    assert "trans/done/" in err and "trans/docx/" in err
