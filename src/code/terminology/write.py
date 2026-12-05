"""Terminology step 4: the model writes the study page terms/<key>.md of each term (design 18c § 2), the way
translation works: one conversation per batch — the first message is the prompt (src/instructions/term_page.md) with
the first term, the next terms go with the short follow-up template (term_page_next.md) — and a new conversation every
SESSION_TERMS terms. Each page is checked (termpage.parsePage); a wrong one is asked again once with the reason.
The app adds "Đọc trong sách"; sections marked `ban` (the person's own, e.g. "Ghi chú của tôi") are never replaced.
"""
from __future__ import annotations

import json
from typing import Callable, Protocol

from terminology.changelog import logChange
from terminology.db import openDb
from terminology.paths import TermPaths, readText, writeAtomic
from terminology.termfile import mergeTerm
from terminology.terminput import noteDefinition, readList, termInput
from terminology.termpage import parsePage

SESSION_TERMS = 6


class Session(Protocol):                               # utils.llm.Backend (or a fake in the tests)
    def start(self) -> None: ...
    def send(self, content: str) -> str: ...


def sectionsOf(page: dict, figs: dict[str, dict], note_def: str, read: str) -> dict[str, str]:
    """The sections stored in the file, from a checked page."""
    s = page["sections"]
    figures = "\n".join(f"- {figs[f['id']]['book']} | {figs[f['id']]['label']} | {f['caption']}" for f in page["figures"])
    return {
        "definition": f"{s['definition']} ({'AI chỉnh câu' if note_def else 'AI viết'})",
        "diagram": s["diagram"], "explain": s["explain"], "example": s["example"], "figures": figures,
        "notes": s.get("notes", ""),
        "quiz": "\n".join(f"{i}. {q}\n   > {a}" for i, (q, a) in enumerate(page["quiz"], start=1)),
        "related": "\n".join(f"- {r}" for r in page["related"]),
        "read": read,
    }


def writeTerms(paths: TermPaths, keys: list[str], session: Session, books: dict[str, dict], who: str = "claude",
               scope: str = "", say: Callable[[str], None] = lambda _: None, stop: Callable[[], bool] | None = None,
               prefer: list[str] | None = None, redo: bool = False) -> dict:
    """Write the pages of `keys` through one model session (QuotaError and other model errors propagate)."""
    rep = {"written": 0, "skipped": 0, "failed": []}
    con = openDb(paths.db_file)
    asked = 0
    try:
        for key in keys:
            if stop and stop():
                break
            file = paths.terms / f"{key}.md"
            if file.exists() and not redo:
                rep["skipped"] += 1
                continue
            note_def = noteDefinition(paths, key)
            data, cands, figs = termInput(con, paths, key, books, note_def, prefer)
            text = json.dumps(data, ensure_ascii=False, indent=1)
            if asked % SESSION_TERMS == 0:
                session.start()                         # a fresh conversation: the prompt goes again
            asked += 1
            try:
                page = parsePage(session.send(text), set(figs), cands)
            except ValueError as exc:                    # once more, in the same conversation, with the reason
                try:
                    page = parsePage(session.send(f"{text}\n\nTrang vừa rồi sai cấu trúc: {exc}. Viết lại đúng CẤU TRÚC TRẢ VỀ."), set(figs), cands)
                except ValueError as exc2:
                    rep["failed"].append(data["name"])
                    say(f"[LỖI] {data['name']}: {exc2}")
                    session.start()
                    asked = 0
                    continue
            meta = {"key": key, "name": data["name"], **page["meta"], **({"scope": scope} if scope else {}),   # no scope: keep the old one
                    "sources": len(data["excerpts"]), "model": who}
            old = readText(file) if file.exists() else None
            writeAtomic(file, mergeTerm(old, meta, sectionsOf(page, figs, note_def, readList(con, key, books, prefer=prefer)), who))
            logChange(paths, "ai", f"terms/{key}.md", f"{'VIẾT LẠI' if old else 'VIẾT'} ({who})",
                      f"{data['name']} · sơ đồ {page['diagram']['kind']} · {len(page['figures'])} hình")
            rep["written"] += 1
            say(f"[VIẾT] {data['name']} ({len(data['excerpts'])} đoạn trích, sơ đồ {page['diagram']['kind']}, {len(page['figures'])} hình)")
    finally:
        con.close()
    return rep
