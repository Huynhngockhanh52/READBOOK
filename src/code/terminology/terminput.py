"""What the model reads for one term (Terminology step 4): names, parents, the notebook definition, excerpts from the
book pages, candidate figures (with ids F1, F2…) and related terms; and the "Đọc trong sách" list the app writes."""
from __future__ import annotations

import sqlite3

from terminology.excerpt import excerptsFor, nameVariants
from terminology.figures import candidates
from terminology.notes import parseNotes
from terminology.paths import TermPaths, readText

MAX_RELATED = 12


def noteDefinition(paths: TermPaths, key: str) -> str:
    for f in sorted(paths.notes.glob("*.md")):
        for e in parseNotes(readText(f)).entries:
            if e.key == key and e.definition.strip():
                return e.definition.strip()
    return ""


def related(con: sqlite3.Connection, key: str) -> list[str]:
    rows = con.execute("SELECT t.name FROM links l JOIN terms t ON t.key = CASE WHEN l.a = ? THEN l.b ELSE l.a END "
                       "WHERE (l.a = ? OR l.b = ?) ORDER BY l.weight DESC, t.name LIMIT ?", (key, key, key, MAX_RELATED))
    return [r["name"] for r in rows]


def termInput(con: sqlite3.Connection, paths: TermPaths, key: str, books: dict[str, dict], definition: str,
              prefer: list[str] | None = None) -> tuple[dict, list[str], dict[str, dict]]:
    """(the JSON the model reads for one term, the related names it may choose, {F1: figure…} it may pick)."""
    t = con.execute("SELECT name FROM terms WHERE key = ?", (key,)).fetchone()
    names = [t["name"]] + [r["name"] for r in con.execute("SELECT name FROM aliases WHERE key = ? AND name IS NOT NULL", (key,)) if r["name"]]
    parents = [r["parent"] for r in con.execute("SELECT DISTINCT parent FROM mentions WHERE key = ? AND parent IS NOT NULL", (key,))]
    cands = related(con, key)
    rank = {s: i for i, s in enumerate(prefer or [])}
    rows = sorted(con.execute("SELECT book, pdf FROM mentions WHERE key = ? AND pdf IS NOT NULL", (key,)).fetchall(),
                  key=lambda r: (rank.get(r["book"], len(rank)), r["book"], r["pdf"]))
    figs = {f"F{i}": f for i, f in enumerate(candidates(paths, rows, t["name"]), start=1)}
    data = {"name": t["name"], "other_names": names[1:], "parent_terms": parents[:5], "note_definition": definition,
            "excerpts": [{"book": x["title"], "chapter": x["chapter"], "page": x["page"], "text": x["text"]}
                         for x in excerptsFor(con, key, list(dict.fromkeys(v for n in names for v in nameVariants(n))), books, prefer=prefer)],
            "figures": [{"id": i, "label": f["label"], "book": (books.get(f["book"]) or {}).get("title") or f["book"], "caption": f.get("caption", "")}
                        for i, f in figs.items()],
            "related_candidates": cands}
    return data, cands, figs


def pageRanges(pages: list[int]) -> str:
    """[27, 28, 29, 132] → "27–29, 132"."""
    out: list[str] = []
    nums = sorted(set(pages))
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else f"{nums[i]}–{nums[j]}")
        i = j + 1
    return ", ".join(out)


def readList(con: sqlite3.Connection, key: str, books: dict[str, dict], limit: int = 6, prefer: list[str] | None = None) -> str:
    """Mục "Đọc trong sách": mỗi cuốn một dòng, chương và trang in; cuốn ưu tiên (prefer) đứng đầu."""
    by_book: dict[str, list] = {}
    rank = {s: i for i, s in enumerate(prefer or [])}
    rows = con.execute("SELECT book, chapter, page FROM mentions WHERE key = ? ORDER BY book, page", (key,)).fetchall()
    for r in sorted(rows, key=lambda r: (rank.get(r["book"], len(rank)), r["book"])):
        by_book.setdefault(r["book"], []).append(r)
    lines = []
    for stem, rows in list(by_book.items())[:limit]:
        pages = pageRanges([r["page"] for r in rows if r["page"] is not None])
        chap = next((r["chapter"] for r in rows if r["chapter"]), "")
        title = (books.get(stem) or {}).get("title") or stem
        lines.append(f"- **{title}**" + (f" · {chap}" if chap else "") + (f" · tr. {pages}" if pages else ""))
    return "\n".join(lines)
