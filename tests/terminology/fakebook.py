"""Fake books for the Index extractor: PDFs whose last pages are an Index laid out at given x positions."""
from __future__ import annotations

from pathlib import Path

import pymupdf

W, H = 504, 661


def makeBook(path: Path, index_pages: list[list[tuple[float, float, str]]] | None = None, body: int = 30,
             labels: int | None = None, footer: int | None = None, chapters: int = 3,
             extra: dict[int, list[tuple[float, float, str]]] | None = None, index_kids: bool = False) -> Path:
    """body pages, then index pages (rows = (x, y, text)). labels=k: printed page 1 starts at page index k.
    footer=k: instead of labels, print the number (i - k) in the footer of every body page i >= k."""
    doc = pymupdf.open()
    for i in range(body):
        page = doc.new_page(width=W, height=H)
        page.insert_text((60, 100), f"Body text of page {i}.", fontsize=10)
        if footer is not None and i >= footer:
            page.insert_text((W / 2, H - 20), str(i - footer), fontsize=9)
        for x, y, text in (extra or {}).get(i, []):
            page.insert_text((x, y), text, fontsize=9)
    start = doc.page_count
    for rows in index_pages or []:
        page = doc.new_page(width=W, height=H)
        page.insert_text((W - 120, 30), f"Index | {start}", fontsize=8)
        for x, y, text in rows:
            page.insert_text((x, y), text, fontsize=9)
    toc = [[1, f"Chapter {c + 1}", 1 + c * (body // chapters)] for c in range(chapters)]
    if index_pages:
        toc.append([1, "Index", start + 1])
        if index_kids:                                    # letter groups A, B, C… as children of the Index bookmark
            toc += [[2, chr(65 + n), start + 1 + n] for n in range(len(index_pages))]
    doc.set_toc(toc)
    if labels is not None:
        rules = [{"startpage": 0, "prefix": "", "style": "r", "firstpagenum": 1}] if labels > 0 else []
        doc.set_page_labels(rules + [{"startpage": labels, "prefix": "", "style": "D", "firstpagenum": 1}])
    doc.save(path)
    return path


def column(x: float, entries: list[tuple[int, str]], top: float = 70, step: float = 13) -> list[tuple[float, float, str]]:
    """entries = (indent, text) placed down one column starting at x."""
    return [(x + ind, top + n * step, text) for n, (ind, text) in enumerate(entries)]
