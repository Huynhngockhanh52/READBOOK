"""Hình trong sách (design 18c § 4): the figures step 1 listed (index/<stem>.json "figures": label, PDF page, caption)
offered to the model for a term, and cut out of the PDF page as PNG on first use
(data/terminology/figures/<stem>/<label>.png). No AI here; only reads the book file.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf

from terminology.paths import TermPaths

ZOOM = 2.0
MAX_CANDIDATES = 6


def figuresOf(p: TermPaths, stem: str) -> list[dict]:
    f = p.index / f"{stem}.json"
    if not f.is_file():
        return []
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("figures") or []
    except ValueError:
        return []


def candidates(p: TermPaths, mentions: list, name: str) -> list[dict]:
    """Figures on the page of a mention (± 1) or whose caption names the term: [{book, label, page_pdf, caption}]."""
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower().split("(")[0]) if len(w) >= 4]
    out, seen = [], set()
    for m in mentions:
        if m["pdf"] is None:
            continue
        for f in figuresOf(p, m["book"]):
            near = abs((f.get("page_pdf") or -9) - m["pdf"]) <= 1
            named = words and all(w[:5] in (f.get("caption") or "").lower() for w in words)
            key = (m["book"], f.get("label"))
            if (near or named) and key not in seen:
                seen.add(key)
                out.append({"book": m["book"], **f})
    return out[:MAX_CANDIDATES]


CAPTION_TAIL = re.compile(r"^(\s*[.:]|\s+[A-ZÀ-Ỹ]|\s*$)")        # "Figure 3-2. The…", "Figure 3.2 The…" — not "Figure 3-2 shows…"
LOOK = (0, 1, 2, -1)                                              # pages to try around the one step 1 noted
GAP = 36                                                          # a caption sits at most this far under its picture (pt)


def _caption(page: pymupdf.Page, label: str) -> pymupdf.Rect | None:
    """The caption line: a line that starts with the label followed by "." / ":" / a capital, not a sentence naming it."""
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(s["text"] for s in line["spans"]).strip()
            if text.startswith(label) and CAPTION_TAIL.match(text[len(label):]):
                return pymupdf.Rect(line["bbox"])
    return None


def _picture(page: pymupdf.Page, cap: pymupdf.Rect) -> pymupdf.Rect | None:
    """The image (or the drawing) that ends right above the caption; None when nothing does (then it is not a caption)."""
    imgs = [r for r in (pymupdf.Rect(i["bbox"]) for i in page.get_image_info()) if r.width > 40 and r.height > 30 and r.y1 <= cap.y0 + 4]
    if imgs:
        best = max(imgs, key=lambda r: r.y1)
        return best if cap.y0 - best.y1 <= GAP else None
    drawn = [pymupdf.Rect(d["rect"]) for d in page.get_drawings() if pymupdf.Rect(d["rect"]).y1 <= cap.y0 + 4]
    near = [r for r in drawn if cap.y0 - r.y1 <= GAP * 6]
    if not near or cap.y0 - max(r.y1 for r in near) > GAP:
        return None
    clip = pymupdf.Rect(near[0])
    for r in near[1:]:
        clip |= r
    return clip


def cropFigure(pdf: Path, index: int, label: str, out: Path) -> bool:
    """Cut the figure `label` into `out` (PNG), looking at page `index` and the pages around it for a caption line with
    a picture right above it. False when there is none."""
    with pymupdf.open(pdf) as doc:
        hit = None
        for i in (index + d for d in LOOK):
            if not 0 <= i < doc.page_count:
                continue
            cap = _caption(doc[i], label)
            pic = _picture(doc[i], cap) if cap else None
            if pic is not None:
                hit = (doc[i], pic)
                break
        if hit is None:
            return False
        page, clip = hit
        clip = (clip + (-6, -6, 6, 6)) & page.rect
        if clip.is_empty or clip.height < 20:
            return False
        out.parent.mkdir(parents=True, exist_ok=True)
        page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), clip=clip, alpha=False).save(str(out))
    return True


def figurePng(p: TermPaths, stem: str, label: str, pdf: Path | None) -> Path | None:
    """The PNG of a figure, cut the first time it is asked for; None when it cannot be found."""
    if not re.fullmatch(r"[A-Za-z]+\s?[\w.-]{1,12}", label or ""):
        return None
    out = p.figures / stem / f"{label}.png"
    if out.is_file():
        return out
    fig = next((f for f in figuresOf(p, stem) if f.get("label") == label), None)
    if fig is None or pdf is None or not pdf.is_file():
        return None
    return out if cropFigure(pdf, fig["page_pdf"], label, out) else None
