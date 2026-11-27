"""--init: gợi ý khóa chương và khoảng trang từ bookmark PDF."""

import unittest

import tests  # noqa: F401
from translate.suggest import makeKey, pdfItems


class SuggestTest(unittest.TestCase):
    def testKeys(self):
        used: set[str] = set()
        got = [makeKey(t, used) for t in
               ("Chapter 3. Foo", "Appendix B", "Preface", "Preface", "Odd Title Here")]
        self.assertEqual(got, ["03", "appendix_b", "preface", "preface_2", "odd_title"])

    def testItems(self):
        toc = [
            [1, "Preface", 5],
            [1, "Chapter 1. Intro", 9],
            [1, "Part I. Recon", 20],
            [2, "Chapter 7. Weak Points in \nApplication", 22],  # bookmark có xuống dòng
            [3, "Section", 23],
            [1, "Index", 40],
        ]
        self.assertEqual(pdfItems(toc), [
            ("Preface", 5), ("Chapter 1. Intro", 9),
            ("Chapter 7. Weak Points in Application", 22), ("Index", 40),
        ])


if __name__ == "__main__":
    unittest.main()


# ---------- suggestChapters / createBook / --init (cấu trúc data/<năm>/<tên>/) ----------
import zipfile  # noqa: E402
from pathlib import Path  # noqa: E402

import pymupdf  # noqa: E402
import pytest  # noqa: E402

from translate import pipeline  # noqa: E402
from translate.suggest import suggestChapters  # noqa: E402
from translate.workspace import createBook, readBook  # noqa: E402
from utils import config  # noqa: E402
from utils.config import ConfigError  # noqa: E402


def makePdf(path: Path) -> Path:
    doc = pymupdf.open()
    for i in range(6):
        doc.new_page().insert_text((72, 72), f"page {i + 1}")
    doc.set_toc([[1, "Preface", 1], [1, "Chapter 1. Intro", 3], [1, "Chapter 2. More", 5]])
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    return path


def makeEpub(path: Path) -> Path:
    page = '<html xmlns="http://www.w3.org/1999/xhtml"><body><p>{}</p></body></html>'
    nav = ('<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body>'
           '<nav epub:type="toc"><ol><li><a href="c1.xhtml">Chapter 1. Intro</a></li>'
           '<li><a href="c3.xhtml">Chapter 2. More</a></li></ol></nav></body></html>')
    opf = ('<package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata/><manifest>'
           '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
           + "".join(f'<item id="c{i}" href="c{i}.xhtml" media-type="application/xhtml+xml"/>' for i in (1, 2, 3))
           + '</manifest><spine>' + "".join(f'<itemref idref="c{i}"/>' for i in (1, 2, 3)) + '</spine></package>')
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml",
                   '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>'
                   '</rootfiles></container>')
        z.writestr("OEBPS/content.opf", opf)
        z.writestr("OEBPS/nav.xhtml", nav)
        for i in (1, 2, 3):
            z.writestr(f"OEBPS/c{i}.xhtml", page.format(i))
    return path


def test_suggest_chapters_pdf(tmp_path):
    chapters = suggestChapters(makePdf(tmp_path / "b.pdf"), "pdf")
    assert [(c.key, c.title, c.pages) for c in chapters] == [
        ("preface", "Preface", [1, 2]), ("01", "Chapter 1. Intro", [3, 4]), ("02", "Chapter 2. More", [5, 6])]


def test_suggest_chapters_epub(tmp_path):
    chapters = suggestChapters(makeEpub(tmp_path / "b.epub"), "epub")
    assert [(c.key, c.spine) for c in chapters] == [("01", [1, 2]), ("02", 3)]


def test_suggest_chapters_pdf_without_bookmarks(tmp_path):
    doc = pymupdf.open()
    doc.new_page()
    doc.save(tmp_path / "plain.pdf")
    assert suggestChapters(tmp_path / "plain.pdf", "pdf") == []


def test_create_book(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT_DIR", tmp_path)
    src = makePdf(tmp_path / "BOOKS" / "X (2024).pdf")
    folder = createBook(src)
    assert folder == tmp_path / "data" / "2024" / "X"
    cfg = readBook(folder)
    assert (cfg.title, cfg.stem, cfg.source, cfg.kind) == ("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf")
    assert [c.key for c in cfg.chapters] == ["preface", "01", "02"]
    with pytest.raises(ConfigError, match="đã có"):
        createBook(src)


def test_create_book_outside_root_keeps_absolute_source(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT_DIR", tmp_path / "rb")
    src = makePdf(tmp_path / "elsewhere" / "Y (2023).pdf")
    assert readBook(createBook(src)).source == str(src)


def test_init_command(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "ROOT_DIR", tmp_path)
    src = makePdf(tmp_path / "BOOKS" / "X (2024).pdf")
    assert pipeline.main(["-i", str(src), "--init"]) == 0
    assert "Đã tạo" in capsys.readouterr().out
    assert len(readBook(tmp_path / "data" / "2024" / "X").chapters) == 3
    assert pipeline.main(["-i", str(src), "--init"]) == 0              # lần 2: chỉ in gợi ý, không ghi
    assert "Đã tạo" not in capsys.readouterr().out
