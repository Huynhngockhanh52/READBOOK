"""Hình trong sách (terminology/figures.py): ứng viên cho một thuật ngữ (cùng trang ± 1 với lần xuất hiện), cắt hình
ở trang PDF (ảnh lớn nhất phía trên chú thích; không có ảnh thì vùng phía trên chú thích), lưu PNG một lần."""
import json

import pymupdf

from terminology.figures import candidates, cropFigure, figurePng
from terminology.paths import TermPaths


def makePdf(path):
    doc = pymupdf.open()
    for i in range(3):
        page = doc.new_page(width=600, height=800)
        page.insert_text((60, 60), f"Body text of page {i + 1}.")
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 120), False)
    pix.set_rect(pix.irect, (40, 120, 200))
    doc[1].insert_text((60, 100), "As Figure 1-1 shows, agents differ.")      # the text names the figure before it
    doc[1].insert_image(pymupdf.Rect(100, 150, 500, 390), pixmap=pix)
    doc[1].insert_text((100, 420), "Figure 1-1. A blue picture of agents")
    doc[2].draw_rect(pymupdf.Rect(120, 200, 480, 400), color=(0.8, 0.2, 0.2), width=3)
    doc[2].insert_text((100, 440), "Figure 1-2. A drawn box")
    doc.save(path)


def test_crop_picks_the_image_above_the_caption_and_a_drawing_too(tmp_path):
    pdf = tmp_path / "Book (2026).pdf"
    makePdf(pdf)
    out = tmp_path / "f1.png"
    assert cropFigure(pdf, 1, "Figure 1-1", out)
    img = pymupdf.Pixmap(str(out))
    assert 380 * 1.5 <= img.width <= 410 * 2.2 and 230 * 1.5 <= img.height <= 250 * 2.2   # the 400×240 image, at ~2×
    out2 = tmp_path / "f2.png"
    assert cropFigure(pdf, 2, "Figure 1-2", out2) and pymupdf.Pixmap(str(out2)).height > 100
    assert not cropFigure(pdf, 0, "Figure 9-9", tmp_path / "none.png")


def test_candidates_and_cache(tmp_path):
    p = TermPaths(tmp_path / "t").make()
    figs = [{"label": "Figure 1-1", "page_pdf": 1, "caption": "A blue picture of agents"},
            {"label": "Figure 7-1", "page_pdf": 90, "caption": "Far away"}]
    (p.index / "Book (2026).json").write_text(json.dumps({"version": 1, "entries": [], "figures": figs}), encoding="utf-8")
    got = candidates(p, [{"book": "Book (2026)", "pdf": 2}], "agents")
    assert [f["label"] for f in got] == ["Figure 1-1"]
    pdf = tmp_path / "Book (2026).pdf"
    makePdf(pdf)
    png = figurePng(p, "Book (2026)", "Figure 1-1", pdf)
    assert png and png.is_file() and png.parent.name == "Book (2026)"
    mtime = png.stat().st_mtime
    assert figurePng(p, "Book (2026)", "Figure 1-1", pdf).stat().st_mtime == mtime     # cut once
    assert figurePng(p, "Book (2026)", "Figure 9-9", pdf) is None


def test_two_figures_on_a_page_each_get_the_image_right_above_its_caption(tmp_path):
    doc = pymupdf.open()
    page = doc.new_page(width=600, height=800)
    big = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 80, 30), False)
    big.set_rect(big.irect, (200, 40, 40))
    small = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 30), False)
    small.set_rect(small.irect, (40, 160, 40))
    page.insert_image(pymupdf.Rect(80, 60, 520, 260), pixmap=big)        # Figure 2-1: the bigger one, on top
    page.insert_text((80, 280), "Figure 2-1. The big one")
    page.insert_image(pymupdf.Rect(200, 320, 400, 470), pixmap=small)     # Figure 2-2: smaller, right above its caption
    page.insert_text((80, 490), "Figure 2-2. The small one")
    pdf = tmp_path / "Two (2026).pdf"
    doc.save(pdf)
    out = tmp_path / "f22.png"
    assert cropFigure(pdf, 0, "Figure 2-2", out)
    img = pymupdf.Pixmap(str(out))
    assert img.width < 260 * 2.2 and img.height < 170 * 2.2               # the small image, not the big one


def test_a_sentence_naming_the_figure_is_not_its_caption_and_the_next_page_is_searched(tmp_path):
    from terminology.figures import figurePng
    doc = pymupdf.open()
    p1 = doc.new_page(width=600, height=800)
    old = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 60, 30), False)
    old.set_rect(old.irect, (200, 40, 40))
    p1.insert_image(pymupdf.Rect(80, 60, 520, 260), pixmap=old)          # the figure before (with its own caption)
    p1.insert_text((80, 280), "Figure 3-1. The one before")
    p1.insert_text((80, 330), "Figure 3-2 shows the federation fleet on the next page.")
    p1.insert_text((80, 430), "Figure 3-2. In this model agents treat each other as peers.")   # a sentence that looks like a caption
    p2 = doc.new_page(width=600, height=800)
    new = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 30, 30), False)
    new.set_rect(new.irect, (40, 160, 40))
    p2.insert_image(pymupdf.Rect(220, 60, 380, 220), pixmap=new)
    p2.insert_text((80, 240), "Figure 3-2. The federation fleet")
    pdf = tmp_path / "Fleet (2026).pdf"
    doc.save(pdf)
    p = TermPaths(tmp_path / "t").make()
    (p.index / "Fleet (2026).json").write_text(json.dumps({"version": 1, "entries": [],
        "figures": [{"label": "Figure 3-2", "page_pdf": 0, "caption": "shows the federation fleet"}]}), encoding="utf-8")
    png = figurePng(p, "Fleet (2026)", "Figure 3-2", pdf)
    img = pymupdf.Pixmap(str(png))
    assert img.width < 200 * 2.2                                          # the green 160-wide image of page 2
