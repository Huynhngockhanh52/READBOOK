"""Shared fixtures: a throw-away library with a few generated books."""
from __future__ import annotations

import zipfile
from pathlib import Path

import pymupdf as fitz
import pytest

from app.config import PKG_DIR, Settings
from app.db import connect

TAXONOMY = """\
[Cybersecurity]
Offensive Security
  Penetration Testing
    Methodology & Kali Linux
    Offensive Scripting
  Web Application Security
Malware & Reverse Engineering
  Malware Analysis

[Artificial Intelligence]
AI Security
  AI for Cybersecurity
    Defensive AI
AI Agents
  Agent Foundations
  Agent Platforms & Infrastructure
    Agent Memory & Skills
Large Language Models

[Other]
Uncategorized
"""


def make_pdf(path: Path, text: str = "Hello book", pages: int = 2) -> None:
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page()
        page.draw_rect(fitz.Rect(40, 40, 300, 200), color=(0.1, 0.4, 0.3), fill=(0.1, 0.4, 0.3))
        page.insert_text((50, 260), f"{text} page {i + 1} " * 20)
    doc.save(path)


def make_epub(path: Path) -> None:
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 60, 90), False)
    pix.set_rect(pix.irect, (200, 60, 30))
    pix.set_rect(fitz.IRect(10, 10, 50, 40), (20, 20, 120))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml",
                   '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles>'
                   '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("OEBPS/content.opf",
                   '<package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata/><manifest>'
                   '<item id="c" href="images/cover.png" media-type="image/png" properties="cover-image"/>'
                   '<item id="t" href="text.xhtml" media-type="application/xhtml+xml"/></manifest>'
                   '<spine><itemref idref="t"/></spine></package>')
        z.writestr("OEBPS/images/cover.png", pix.tobytes("png"))
        z.writestr("OEBPS/text.xhtml", "<html xmlns='http://www.w3.org/1999/xhtml'><body><p>Hi</p></body></html>")


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    sources, data = tmp_path / "sources", tmp_path / "data"
    sources.mkdir()
    data.mkdir()
    (data / "taxonomy.txt").write_text(TAXONOMY, encoding="utf-8")
    make_pdf(sources / "Black Hat Bash (2024).pdf")
    make_epub(sources / "Black Hat Bash (2024).epub")
    make_pdf(sources / "Malware Data Science (2018).pdf")
    make_pdf(sources / "Agent Memory (2026)_non.pdf")
    return Settings(sources_dir=sources, logs_dir=tmp_path / "logs", data_dir=data, web_dir=PKG_DIR / "web",
                    translate_dir=tmp_path / "translate")


@pytest.fixture
def con(settings: Settings):
    c = connect(settings.db_path)
    yield c
    c.close()
