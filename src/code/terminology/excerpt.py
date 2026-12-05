"""Đoạn trích tiếng Anh ở trang sách có nhắc một thuật ngữ (đầu vào của bước 4, thiết kế 18 § Pipeline): câu chứa
thuật ngữ ± 1 câu, tối đa 3 cuốn, mỗi đoạn ≤ 400 ký tự, tổng ≤ 8.000 ký tự. Chỉ đọc file sách."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pymupdf

SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
BREAK = re.compile("(\\w)[-" + chr(0x2010) + chr(0xAD) + "]\\s*\\n\\s*(\\w)")      # "cen‐\ntralized": ASCII, Unicode or soft hyphen


def flat(text: str) -> str:
    """Chữ của một trang PDF thành một dòng: nối từ bị ngắt bằng gạch nối cuối dòng, gộp khoảng trắng."""
    text = BREAK.sub(r"\1\2", text)
    return re.sub(r"\s+", " ", text).strip()


def singular(phrase: str) -> str:
    """The last word in the singular: "policies" → "policy", "names" → "name" (good enough to search running text)."""
    head, _, last = phrase.rpartition(" ")
    if re.search(r"[^aeiou]ies$", last):
        last = last[:-3] + "y"
    elif re.search(r"[^s]s$", last):
        last = last[:-1]
    return f"{head} {last}".strip()


def nameVariants(name: str) -> list[str]:
    """Ways an Index entry may be written in the text: as is, without "(…)", in the singular, the acronym inside the
    brackets, "X, Y" turned to "Y X" and "X", and each side of "a/b". In that order, without repeats."""
    out = [name]
    m = re.match(r"^(.*?)\s*\((.*?)\)\s*$", name)
    base = m.group(1) if m else name
    if m:
        out += [base, singular(base)]
        inner = m.group(2).strip()
        if re.fullmatch(r"[A-Za-z0-9-]{2,10}", inner):
            out += [inner, singular(inner) if inner.endswith("s") else inner]
    else:
        out.append(singular(base))
    if "," in base:
        head, tail = [x.strip() for x in base.split(",", 1)]
        out += [f"{tail} {head}", head]
    if "/" in base:
        left, right = base.split("/", 1)
        out += [left.strip(), right.strip()]
    return [v for v in dict.fromkeys(x for x in out if len(x) >= 2)]


def sentenceAround(text: str, name: str, limit: int = 400) -> str:
    """Câu đầu tiên chứa `name` (không phân biệt hoa thường) cùng câu trước và sau, cắt còn `limit` ký tự."""
    sents = SENT.split(flat(text))
    want = re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)", re.I)      # whole words: "ML" is not in "HTML"
    for i, s in enumerate(sents):
        if want.search(s):
            out = " ".join(sents[max(0, i - 1): i + 2])
            if len(out) <= limit:
                return out
            at = want.search(out).start()
            start = max(0, min(at - limit // 3, len(out) - limit))
            return out[start: start + limit].strip()
    return ""


STOP = {"the", "and", "for", "with", "from", "into", "that", "this", "of", "in", "on", "to", "by", "as", "at", "an", "a"}


def looseSentence(text: str, name: str, limit: int = 400) -> str:
    """When the book words a term differently ("live feed of activity" for "activity feed", "terminating" for
    "termination"): the first sentence holding every main word of the name by its first 5 letters, ± 1 sentence."""
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower().split("(")[0]) if len(w) >= 3 and w not in STOP]
    if not words:
        return ""
    stems = [re.compile(r"(?<!\w)" + re.escape(w[:5]), re.I) for w in words]
    sents = SENT.split(flat(text))
    for i, sent in enumerate(sents):
        if all(st.search(sent) for st in stems):
            out = " ".join(sents[max(0, i - 1): i + 2])
            return out if len(out) <= limit else sent[:limit].strip()
    return ""


def pageText(path: Path, index: int) -> str:
    with pymupdf.open(path) as doc:
        return doc[index].get_text() if 0 <= index < doc.page_count else ""


def byPreference(rows: list, prefer: list[str]) -> list:
    """Mentions of the preferred books first (in the order given), then the others; each by book and page."""
    rank = {s: i for i, s in enumerate(prefer)}
    return sorted(rows, key=lambda r: (rank.get(r["book"], len(rank)), r["book"], r["pdf"]))


def excerptsFor(con: sqlite3.Connection, key: str, names: list[str], books: dict[str, dict],
                max_books: int = 3, per: int = 400, total: int = 8000, prefer: list[str] | None = None) -> list[dict]:
    """books: {stem: {title, path}}; prefer: books whose excerpt comes first. → [{stem, title, chapter, page, text}]."""
    rows = byPreference(con.execute("SELECT book, chapter, page, pdf FROM mentions WHERE key = ? AND source = 'index' "
                                    "AND pdf IS NOT NULL", (key,)).fetchall(), prefer or [])
    out, used, size = [], set(), 0
    for r in rows:
        info = books.get(r["book"]) or {}
        if r["book"] in used or len(used) >= max_books or not info.get("path"):
            continue
        try:
            text = pageText(Path(info["path"]), r["pdf"])
        except Exception:                               # an unreadable file never stops the step
            continue
        hit = next((s for s in (sentenceAround(text, n, per) for n in names) if s), "") or looseSentence(text, names[0], per)
        if not hit or size + len(hit) > total:
            continue
        used.add(r["book"])
        size += len(hit)
        out.append({"stem": r["book"], "title": info.get("title") or r["book"], "chapter": r["chapter"], "page": r["page"], "text": hit})
    return out
