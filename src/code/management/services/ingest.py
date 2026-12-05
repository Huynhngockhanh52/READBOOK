"""New books: files dropped in BOOKS/adds get a clean name "Title (Year).ext", duplicates are set aside in
BOOKS/adds/_trung, the rest move into BOOKS; then the library is synced, the new books are summarized
(fields, tags, level) and the learning paths of their branches are rebuilt."""
from __future__ import annotations

import re
import shutil
import sqlite3
import xml.etree.ElementTree as ET
import zipfile
from datetime import date
from pathlib import Path
from typing import Callable

import pymupdf as fitz  # PyMuPDF

from app.config import FORMATS, Settings
from management.repositories import books as books_repo
from management.services import paths, summary
from management.services.startup import prepare

fitz.TOOLS.mupdf_display_errors(False)
ADDS, DUPS = "adds", "_trung"
NOISE = re.compile(r"\((?:z-?lib(?:rary)?(?:\.\w+)?|libgen[^)]*|oreilly|o'reilly|packt|manning|no starch|ebook|pdf|epub|retail)\)"
                   r"|\b(?:z-?library|libgen(?:\.\w+)?|ebook|retail|compressed|compress)\b|www\.\S+"
                   r"|\b97[89][\d-]{10,14}\b|\b\d{10}\b|\[[^\]]*\]", re.I)
COPYRIGHT = re.compile(r"(?:©|copyright|\(c\))[^\n]{0,60}?((?:19|20)\d{2})", re.I)
FILE_YEAR = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")
BAD = re.compile(r'[<>:"/\\|?*]')
JUNK_TITLES = re.compile(r"^(untitled|microsoft word|document|title|unknown|cover|\d+)$", re.I)
Notify = Callable[[str], None]


def cleanTitle(text: str) -> str:
    text = NOISE.sub(" ", text.replace("_", " "))
    text = re.sub(r"(?<=\w)\.(?=\w)|\(\s*\)|\[\s*\]", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" -_.,")
    if len(text) > 60:                                    # short names: drop the subtitle
        text = re.split(r"\s*[:–—]\s*|\s+-\s+", text, maxsplit=1)[0]
    return BAD.sub("", text)[:90].strip(" .")


def epubMeta(path: Path) -> tuple[str | None, int | None]:
    with zipfile.ZipFile(path) as z:
        container = ET.fromstring(z.read("META-INF/container.xml"))
        opf_path = next(e.get("full-path") for e in container.iter() if e.tag.endswith("rootfile"))
        opf = ET.fromstring(z.read(opf_path))
    title = next((e.text for e in opf.iter() if e.tag.endswith("}title") and e.text), None)
    when = next((e.text for e in opf.iter() if e.tag.endswith("}date") and e.text), "")
    year = FILE_YEAR.search(when or "")
    return title, int(year[1]) if year else None


def pdfMeta(path: Path) -> tuple[str | None, int | None]:
    with fitz.open(path) as doc:                      # closed at once: Windows locks an open file
        title = (doc.metadata or {}).get("title") or None
        years = []
        for i in range(min(10, doc.page_count)):
            years += [int(y) for y in COPYRIGHT.findall(doc[i].get_text())]
    good = [y for y in years if y <= date.today().year + 1]
    return title, max(good) if good else None


def guessName(path: Path) -> tuple[str, int | None]:
    """(clean title, year) from the book's own metadata, falling back to its file name."""
    title, year = None, None
    try:
        title, year = epubMeta(path) if path.suffix.lower() == ".epub" else pdfMeta(path)
    except Exception:
        pass
    if not title or JUNK_TITLES.match(title.strip()) or len(title.strip()) < 4:
        title = FILE_YEAR.sub(" ", path.stem)
    if year is None:
        m = FILE_YEAR.search(path.stem)
        year = int(m[1]) if m else None
    return cleanTitle(title) or cleanTitle(path.stem) or path.stem, year


def targetName(title: str, year: int | None, ext: str) -> str:
    return f"{title} ({year}){ext.lower()}" if year else f"{title}{ext.lower()}"


def freeName(folder: Path, name: str) -> Path:
    dest, n = folder / name, 2
    while dest.exists():
        dest = folder / f"{Path(name).stem} ({n}){Path(name).suffix}"
        n += 1
    return dest


def moveAdds(settings: Settings, say: Notify) -> dict:
    """Rename and move every PDF/EPUB in BOOKS/adds. Never deletes: duplicates go to BOOKS/adds/_trung."""
    inbox = settings.sources_dir / ADDS
    rep = {"added": [], "dups": [], "pairs": []}
    if not inbox.is_dir():
        return rep
    present = {p.name.lower(): p for p in settings.sources_dir.iterdir() if p.is_file()}
    stems = {p.stem.lower() for p in present.values()}
    for src in sorted(p for p in inbox.iterdir() if p.is_file() and p.suffix.lower().lstrip(".") in FORMATS):
        title, year = guessName(src)
        name = targetName(title, year, src.suffix)
        if name.lower() in present:                       # same book, same format: keep the one we have
            dup = freeName(inbox / DUPS, src.name)
            dup.parent.mkdir(exist_ok=True)
            shutil.move(str(src), str(dup))
            rep["dups"].append(src.name)
            say(f"Trùng: {src.name} → đã có '{name}', để riêng ở adds/{DUPS}")
            continue
        if Path(name).stem.lower() in stems:
            rep["pairs"].append(name)                     # the other format of a book we have: kept together
        dest = settings.sources_dir / name
        shutil.move(str(src), str(dest))
        present[name.lower()] = dest
        stems.add(Path(name).stem.lower())
        rep["added"].append(name)
        say(f"Thêm: {src.name} → {name}")
    return rep


def runIngest(con: sqlite3.Connection, settings: Settings, model: str = "claude", use_api: bool = False,
              jobs: int = 1, use_llm: bool = True, notify: Notify | None = None,
              stop: Callable[[], bool] | None = None) -> dict:
    say = notify or print
    rep = moveAdds(settings, say)
    if not rep["added"]:
        say("Không có sách mới trong BOOKS/adds.")
        return rep
    prepare(con, settings, say)
    new_stems = sorted({Path(n).stem for n in rep["added"]})
    if use_llm:
        rep["summary"] = summary.runSummary(con, settings, model=model, use_api=use_api, limit=0,
                                            stems=new_stems, jobs=jobs, notify=say, stop=stop)
        if stop and stop():
            say("Dừng theo yêu cầu: chưa nối sách mới vào lộ trình (chạy lại Tạo lộ trình học sau).")
            return rep
        bmap = paths.branchMap(con)
        fids = {bmap[b["id"]] for s in new_stems if (b := books_repo.find_by_stem(con, s)) and b["id"] in bmap}
        if fids:
            rep["paths"] = paths.runPaths(con, settings, model=model, use_api=use_api, fids=fids, notify=say, stop=stop)
    return rep
