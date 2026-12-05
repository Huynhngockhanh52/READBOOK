"""Cover thumbnails: the EPUB's own cover image when there is one, otherwise page 1 of the book."""
from __future__ import annotations

import posixpath
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pymupdf as fitz  # PyMuPDF

fitz.TOOLS.mupdf_display_errors(False)

COVER_WIDTH = 360
JPEG_QUALITY = 82


def make_cover(files: list[tuple[str, Path]], dest: Path) -> bool:
    """files: [(format, path)]. Writes a JPEG to dest; False if no usable cover was found."""
    ordered = sorted(files, key=lambda f: f[0] != "epub")
    for fmt, path in ordered:
        if fmt == "epub":
            image = _try(lambda: _epub_cover_image(path))
            if image and _try(lambda: _renderFile(fitz.open(stream=image), dest)):
                return True
    for _, path in ordered:
        if _try(lambda: _renderFile(fitz.open(path), dest)):
            return True
    return False


def _renderFile(doc: fitz.Document, dest: Path) -> bool:
    with doc:                                         # closed at once: Windows locks an open file
        return _render_first_page(doc, dest)


def _try(fn):
    try:
        return fn()
    except Exception:
        return None


def _render_first_page(doc: fitz.Document, dest: Path) -> bool:
    page = doc[0]
    zoom = COVER_WIDTH / max(page.rect.width, 1)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    if _is_blank(pix):
        return False
    if pix.colorspace and pix.colorspace.n != 3:
        pix = fitz.Pixmap(fitz.csRGB, pix)
    dest.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(dest), output="jpeg", jpg_quality=JPEG_QUALITY)
    return True


def _is_blank(pix: fitz.Pixmap) -> bool:
    """True for an almost uniform page (white title pages, empty first pages)."""
    samples = pix.samples
    step = max(1, len(samples) // 4000)
    values = samples[::step]
    mean = sum(values) / len(values)
    return sum(abs(v - mean) for v in values) / len(values) < 6


def _epub_cover_image(path: Path) -> bytes | None:
    """The cover image declared in the EPUB package (EPUB 3 'cover-image', EPUB 2 <meta name="cover">)."""
    with zipfile.ZipFile(path) as z:
        container = ET.fromstring(z.read("META-INF/container.xml"))
        opf_path = next(e.get("full-path") for e in container.iter() if e.tag.endswith("rootfile"))
        opf = ET.fromstring(z.read(opf_path))
        items = {e.get("id"): e for e in opf.iter() if e.tag.endswith("}item") or e.tag == "item"}
        cover = next((e for e in items.values() if "cover-image" in (e.get("properties") or "")), None)
        if cover is None:
            meta = next((e for e in opf.iter() if e.tag.endswith("meta") and e.get("name") == "cover"), None)
            cover = items.get(meta.get("content")) if meta is not None else None
        if cover is None:
            cover = next((e for e in items.values()
                          if (e.get("media-type") or "").startswith("image/")
                          and "cover" in (e.get("href") or "").lower()), None)
        if cover is None:
            return None
        href = posixpath.normpath(posixpath.join(posixpath.dirname(opf_path), cover.get("href")))
        return z.read(href)
