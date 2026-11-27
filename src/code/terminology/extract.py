"""Bước 1 — trích mục Index của một cuốn sách ra index/<stem>.json (không AI).

Nguồn, theo thứ tự: file dán tay index/<stem>.txt; bookmark "Index" của PDF (đọc dòng kèm toạ độ x) hoặc của EPUB
(đích của các liên kết là các lần xuất hiện). Không có cả hai thì bỏ qua cuốn đó (how = "none"), không lấy mục lục.

Cấp của một dòng theo độ thụt lề so với lề của cột (lề tính riêng cho trang chẵn / lẻ và cột trái / phải):
≤ 3 pt: mục chính; ≤ lề mục con phổ biến + 3: mục con; sâu hơn: dòng nối tiếp (nếu dòng trước chưa có số trang và
dòng sau nông hơn) hoặc mục con cấp 2. Dòng chỉ có số trang nối vào mục trước.
"""
from __future__ import annotations

import bisect
import json
import os
import re
from collections import Counter
from pathlib import Path
from typing import Callable

import pymupdf

from terminology.paths import writeAtomic

pymupdf.TOOLS.mupdf_display_errors(False)

VERSION = 1
REF = r"\d+[a-z]?(?:\s*[-–—]\s*\d+[a-z]?)?"
SEP = r"(?:\s*,\s*|[   ]\s*|\s{2,}|\t)"
REFS = re.compile(rf"^(?P<term>.*?){SEP}(?P<refs>{REF}(?:\s*,\s*{REF})*)\s*\.?$")
NUMS = re.compile(rf"^[\s,]*(?P<refs>{REF}(?:\s*,\s*{REF})*)\s*,?\s*$")
SEE = re.compile(r"[.;,]?\s*\(?\b[Ss]ee(?:\s+also)?\s+(?P<see>[^()]*?)\)?\s*\.?\s*$")
SKIP = re.compile(r"^(?:[A-Z]|symbols|numbers|numerics?|index|index\s*\|\s*\d+|\d+\s*\|\s*index)$", re.I)   # a lone number is a wrapped page ref; page numbers go with the header / footer rule
FIGURE = re.compile(r"^(?P<kind>Figure|Fig\.|Hình)\s+(?P<num>\d+[-.]\d+)\.\s+(?P<cap>.+)$")
SPACES = str.maketrans({"\xa0": " "})
MAX_SPAN = 30


def parseRefs(text: str) -> tuple[str, list[tuple[int, int]], list[str]]:
    """'term, 12-15, 40' -> ('term', [(12, 15), (40, 40)], see)."""
    see: list[str] = []
    m = SEE.search(text)
    if m:
        see = [x.strip(" .") for x in m.group("see").split(";") if x.strip(" .")]
        text = text[: m.start()].strip(" ,.;")
    m = REFS.match(text)
    if not m:
        return text.strip(" ,;:"), [], see
    refs = []
    for part in re.split(r"\s*,\s*", m.group("refs")):
        nums = re.findall(r"\d+", part)
        if not nums:
            continue
        lo = int(nums[0])
        hi = int(nums[-1]) if len(nums) > 1 else lo
        if len(nums) > 1 and hi < lo:                              # 123-5 -> 123-125
            hi = int(nums[0][: len(nums[0]) - len(nums[1])] + nums[1])
        refs.append((lo, max(lo, min(hi, lo + MAX_SPAN))))
    return m.group("term").strip(" ,;:"), refs, see


def joinNumbers(prev: str, text: str) -> str:
    head = prev.rstrip()
    return head + ("" if head.endswith(",") else ",") + " " + text.strip()


def subIndent(rel: list[int]) -> int:
    """The indent of sub-entries: the most common indent in (3, 22] pt; on a tie the smallest."""
    counts = Counter(v for v in rel if 3 < v <= 22)
    if not counts:
        return 10
    top = max(counts.values())
    return min(v for v, n in counts.items() if n == top)


def indexRows(rows: list[tuple]) -> list[dict]:
    """rows = (parity, column, x, text, link_pages | None), already in reading order.
    -> [{name, level, parent, refs, pages, see}]."""
    if not rows:
        return []
    base: dict[tuple, float] = {}
    for par, col, x, *_ in rows:
        base[(par, col)] = min(base.get((par, col), x), x)
    rel = [round(x - base[(par, col)]) for par, col, x, *_ in rows]
    sub = subIndent(rel)
    items: list[dict] = []
    for k, (_par, _col, _x, text, lp) in enumerate(rows):
        r = rel[k]
        nxt = rel[k + 1] if k + 1 < len(rows) else -1
        prev = items[-1] if items else None
        if prev is not None and lp is not None and not text:          # epub: a wrapped line of links
            prev["pages"] += lp
            continue
        if prev is not None and lp is None and NUMS.match(text):      # pdf: a wrapped line of page numbers
            prev["text"] = joinNumbers(prev["text"], text)
            continue
        if r <= 3:
            lvl = 0
        elif r <= sub + 3:
            lvl = 1
        else:
            bare = prev is not None and not REFS.match(prev["text"]) and not prev["pages"] and not SEE.search(prev["text"])
            if bare and nxt < r:
                prev["text"] = prev["text"].rstrip() + " " + text.strip()
                prev["pages"] += lp or []
                continue
            lvl = 2
        items.append({"level": lvl, "text": text.strip(), "pages": list(lp or [])})
    out: list[dict] = []
    stack: list[str | None] = [None, None, None]
    for it in items:
        name, refs, see = parseRefs(it["text"])
        if not name or len(name) > 90:
            continue
        lvl = it["level"]
        parent = stack[lvl - 1] if lvl > 0 else None
        if lvl == 2 and parent is None:
            parent = stack[0]
        stack[lvl] = name
        for deeper in range(lvl + 1, 3):
            stack[deeper] = None
        out.append({"name": name, "level": lvl, "parent": parent, "refs": refs, "pages": it["pages"], "see": see})
    return out


def pageMap(doc: pymupdf.Document) -> Callable[[int], int | None]:
    """Printed page number -> page index: page labels when most pages have a numeric one, else the most common
    offset between the number printed in the header / footer and the page index."""
    labels: dict[int, int] = {}
    for i in range(doc.page_count):
        lab = doc[i].get_label()
        if lab and lab.isdigit():
            labels.setdefault(int(lab), i)
    if len(labels) > doc.page_count * 0.5:
        return labels.get
    offs: Counter = Counter()
    first = doc.page_count // 5
    for i in range(first, min(doc.page_count, first + 60)):
        page = doc[i]
        h = page.rect.height
        for b in page.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                text = "".join(s["text"] for s in ln["spans"]).strip()
                y = ln["bbox"][1]
                m = re.fullmatch(r"(?:\D{0,40}\|\s*)?(\d{1,4})(?:\s*\|\D{0,40})?", text)
                if m and (y < h * 0.09 or y > h * 0.9):
                    offs[i - int(m.group(1))] += 1
    if not offs:
        return lambda n: None
    off = offs.most_common(1)[0][0]
    count = doc.page_count
    return lambda n: n + off if 0 <= n + off < count else None


def chapterOf(toc: list) -> list[tuple[int, str]]:
    """[(first page index, title)]: TOC level 1, or level 2 when level 1 is only a few parts."""
    lv1 = [(p - 1, t.strip()) for lvl, t, p, *_ in toc if lvl == 1 and p > 0]
    lv2 = [(p - 1, t.strip()) for lvl, t, p, *_ in toc if lvl == 2 and p > 0]
    return sorted(lv2 if len(lv1) < 6 and len(lv2) > len(lv1) * 2 else lv1)


def chapterAt(chaps: list[tuple[int, str]], page: int | None) -> str:
    if page is None:
        return ""
    i = bisect.bisect_right([p for p, _ in chaps], page) - 1
    return chaps[i][1] if i >= 0 else ""


def figuresOf(doc: pymupdf.Document) -> list[dict]:
    out, seen = [], set()
    for i in range(doc.page_count):
        for line in doc[i].get_text().splitlines():
            m = FIGURE.match(line.strip())
            if m:
                label = f"{'Figure' if m['kind'] != 'Hình' else 'Hình'} {m['num']}"
                if label not in seen:
                    seen.add(label)
                    out.append({"label": label, "page_pdf": i, "caption": m["cap"].strip()})
    return out


def pageRows(page: pymupdf.Page, epub: bool) -> list[tuple[float, float, str, list[int] | None]]:
    h = page.rect.height
    links = [l for l in page.get_links() if l.get("kind") == pymupdf.LINK_GOTO] if epub else []
    rows = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            text = "".join(s["text"] for s in ln["spans"]).translate(SPACES).strip()
            x0, y0, x1, y1 = ln["bbox"]
            if not text or SKIP.match(text.strip("•· ")):
                continue
            if not epub and (y0 < h * 0.06 or y0 > h * 0.93) and len(text) < 40 and re.search(r"\d|index", text, re.I):
                continue
            pages = None
            if epub:
                mine = sorted((l for l in links if l["from"].y0 < (y0 + y1) / 2 < l["from"].y1), key=lambda l: l["from"].x0)
                pages = [l["page"] for l in mine]
                if mine:
                    cut = mine[0]["from"].x0
                    words = page.get_text("words", clip=pymupdf.Rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1))
                    text = " ".join(w[4] for w in words if w[0] < cut - 1)
                text = text.strip(" ,•·")
            rows.append((x0, y0, text, pages))
    return rows


def docRows(doc: pymupdf.Document, start: int, stop: int, epub: bool) -> list[tuple]:
    out = []
    for i in range(start, stop):
        rows = pageRows(doc[i], epub)
        if not rows:
            continue
        xs = sorted({round(r[0]) for r in rows})
        gaps = [(b - a, b) for a, b in zip(xs, xs[1:])]
        split = max(gaps)[1] if gaps and max(gaps)[0] > doc[i].rect.width * 0.18 else None
        for c in (0, 1):
            col = [r for r in rows if (split is None or round(r[0]) < split) == (c == 0)] if split else (rows if c == 0 else [])
            for x, y, text, lp in sorted(col, key=lambda r: (r[1], r[0])):
                out.append((i % 2, c, x, text, lp))
    return out


def textRows(txt: Path) -> list[tuple]:
    rows = []
    for line in txt.read_text(encoding="utf-8-sig").splitlines():
        if line.strip() and not SKIP.match(line.strip()):
            rows.append((0, 0, (len(line) - len(line.lstrip(" "))) * 4, line.strip(), None))
    return rows


def indexRange(doc: pymupdf.Document) -> tuple[int, int] | None:
    toc = doc.get_toc()
    hits = [n for n, (lvl, t, p, *_) in enumerate(toc) if re.fullmatch(r"\s*index\s*", t, re.I) and p > 0]
    if not hits:
        return None
    n = hits[-1]
    start = toc[n][2] - 1
    level = toc[n][0]
    later = [p - 1 for lvl, _, p, *_ in toc[n + 1:] if lvl <= level and p - 1 > start]   # not its own A, B, C…
    return start, (min(later) if later else doc.page_count)


def readJson(out: Path) -> dict | None:
    try:
        return json.loads(Path(out).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def extractBook(path: Path | None, txt: Path | None, out: Path) -> dict:
    """Trích một cuốn ra `out`. -> {how, entries, added, removed[, skipped]}."""
    prev = readJson(out)
    mtime = os.path.getmtime(path) if path and Path(path).is_file() else None
    has_txt = txt is not None and Path(txt).is_file()
    if (prev and prev.get("version") == VERSION and prev.get("src_mtime") == mtime
            and (not has_txt or os.path.getmtime(txt) <= os.path.getmtime(out))
            and (has_txt or prev.get("how") != "txt")):
        return {"how": prev["how"], "entries": len(prev["entries"]), "added": [], "removed": [], "skipped": True}
    doc = pymupdf.open(path) if mtime is not None else None
    try:
        epub = doc is not None and (Path(path).suffix.lower() == ".epub" or doc.is_reflowable)
        span = indexRange(doc) if doc is not None else None
        if has_txt:
            how, rows = "txt", textRows(Path(txt))
        elif span:
            how, rows = ("epub" if epub else "pdf"), docRows(doc, span[0], span[1], epub)
        else:
            gone = sorted({e["name"] for e in (prev or {}).get("entries", [])})
            if prev is not None:
                Path(out).unlink(missing_ok=True)            # e.g. the pasted .txt was removed: no stale terms
            return {"how": "none", "entries": 0, "added": [], "removed": gone}
        tomap = pageMap(doc) if doc is not None and how != "epub" else (lambda n: None)
        chaps = chapterOf(doc.get_toc()) if doc is not None else []
        entries = []
        for it in indexRows(rows):
            base = {"name": it["name"], "parent": it["parent"], "see": it["see"]}
            if how == "epub":
                spots = [(p, None) for p in sorted(set(it["pages"]))]
            else:
                spots = [(tomap(n), n) for lo, hi in it["refs"] for n in range(lo, hi + 1)]
            for page, label in spots or [(None, None)]:
                entries.append({**base, "page_pdf": page, "page_label": label, "chapter": chapterAt(chaps, page)})
        figures = figuresOf(doc) if doc is not None else []
    finally:
        if doc is not None:
            doc.close()
    old = {e["name"] for e in (prev or {}).get("entries", [])}
    new = {e["name"] for e in entries}
    data = {"version": VERSION, "src_mtime": mtime, "how": how, "entries": entries, "figures": figures}
    writeAtomic(Path(out), json.dumps(data, ensure_ascii=False, indent=1))
    return {"how": how, "entries": len(entries), "added": sorted(new - old), "removed": sorted(old - new)}
