"""Đọc file PPTX cho thẻ Xem: danh sách slide (tiêu đề, lời giảng), template, số slide."""
from pathlib import Path

import pytest
from pptx import Presentation
from pptx.util import Inches

from slide import deck
from utils.config import ConfigError


def makeDeck(path: Path, category: str = "") -> Path:
    prs = Presentation()
    first = prs.slides.add_slide(prs.slide_layouts[0])               # Title Slide
    first.shapes.title.text = "Mở đầu"
    first.notes_slide.notes_text_frame.text = "Lời giảng 1"
    blank = prs.slides.add_slide(prs.slide_layouts[6])               # Blank: không có ô tiêu đề
    blank.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1)).text_frame.text = "  "
    blank.shapes.add_textbox(Inches(1), Inches(2), Inches(4), Inches(1)).text_frame.text = "Chỉ có chữ\ndòng hai"
    if category:
        prs.core_properties.category = category
    prs.save(path)
    return path


def test_slide_list(tmp_path):
    path = makeDeck(tmp_path / "a.pptx")
    assert deck.slideList(path)[0] == {"n": 1, "title": "Mở đầu", "notes": "Lời giảng 1", "page": 1, "hidden": False}


def test_hidden_slides_have_no_pdf_page(tmp_path):
    """PowerPoint leaves hidden slides out of the PDF (checked with the real PowerPoint): the slide after a hidden
    one is one page earlier in the PDF."""
    prs = Presentation()
    for i in range(4):
        prs.slides.add_slide(prs.slide_layouts[5]).shapes.title.text = f"S{i + 1}"
    prs.slides[1]._element.set("show", "0")
    prs.save(tmp_path / "h.pptx")
    got = [(s["n"], s["page"], s["hidden"]) for s in deck.slideList(tmp_path / "h.pptx")]
    assert got == [(1, 1, False), (2, None, True), (3, 2, False), (4, 3, False)]


def test_slide_list_without_title_placeholder(tmp_path):
    path = makeDeck(tmp_path / "a.pptx")
    assert deck.slideList(path)[1] == {"n": 2, "title": "Chỉ có chữ", "notes": "", "page": 2, "hidden": False}
    assert deck.slideCount(path) == 2
    assert deck.templateOf(path) is None


def test_template_tag(tmp_path):
    assert deck.templateOf(makeDeck(tmp_path / "b.pptx", "template:base_red")) == "base_red"
    assert deck.templateOf(makeDeck(tmp_path / "c.pptx", "khác")) is None


def test_broken_file(tmp_path):
    bad = tmp_path / "bad.pptx"
    bad.write_bytes(b"not a zip")
    assert deck.slideCount(bad) == 0 and deck.templateOf(bad) is None
    with pytest.raises(ConfigError, match="bad.pptx"):
        deck.slideList(bad)


def test_notes_page_without_text_box(tmp_path):
    """Notes page whose text box was deleted by hand: no notes, no crash (python-pptx gives None)."""
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "A"
    box = slide.notes_slide.notes_placeholder
    box._element.getparent().remove(box._element)
    path = tmp_path / "n.pptx"
    prs.save(path)
    assert deck.slideList(path) == [{"n": 1, "title": "A", "notes": "", "page": 1, "hidden": False}]
