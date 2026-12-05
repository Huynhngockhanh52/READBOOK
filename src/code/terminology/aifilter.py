"""Terminology bước f — AI lọc thuật ngữ của một cuốn. Toàn bộ mục Index của cuốn (index/<stem>.json, trích tự động
nên có lỗi) gom theo tên rồi gửi cho model với prompt src/instructions/term_filter.md; model trả danh sách thuật ngữ
đáng học (tên đã sửa, trang, nhóm, lý do). Kết quả chỉ là một đề xuất filter/<stem>.json để người duyệt trong trang
Sổ tay: không ghi gì vào sổ tay. Câu trả lời sai cấu trúc thì hỏi lại một lần, trong cùng hội thoại, kèm lý do."""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from typing import Callable, Protocol

from terminology.keys import normKey
from terminology.paths import TermPaths, writeAtomic

PROMPT = Path(__file__).resolve().parents[2] / "instructions" / "term_filter.md"
MAX_TERMS = 60                                         # most terms proposed for one book
MAX_LINES = 3000                                       # Index lines sent (the biggest books have ~2500 names)


class Session(Protocol):                               # utils.llm.Backend, or a fake in the tests
    def start(self) -> None: ...
    def send(self, content: str) -> str: ...


def _page(e: dict):
    if e.get("page_label") not in (None, ""):
        return e["page_label"]
    return e["page_pdf"] + 1 if isinstance(e.get("page_pdf"), int) else None


def entryLines(entries: list[dict]) -> list[str]:
    """One line per name: `name | tr. 12, 74 | ⊂ parent` (pages sorted, first 8)."""
    by: dict[str, dict] = {}
    for e in entries:
        name = str(e.get("name") or "").strip()
        if not name:
            continue
        it = by.setdefault(name, {"pages": [], "parent": e.get("parent") or ""})
        page = _page(e)
        if page is not None and page not in it["pages"]:
            it["pages"].append(page)
    out = []
    for name, it in by.items():
        pages = sorted(it["pages"], key=lambda x: (0, x, "") if isinstance(x, int) else (1, 0, str(x)))[:8]
        out.append(name + (f" | tr. {', '.join(map(str, pages))}" if pages else "") + (f" | ⊂ {it['parent']}" if it["parent"] else ""))
    return out[:MAX_LINES]


def filterInput(paths: TermPaths, stem: str, title: str, limit: int = MAX_TERMS) -> tuple[str, int]:
    try:
        entries = json.loads((paths.index / f"{stem}.json").read_text(encoding="utf-8")).get("entries") or []
    except (OSError, ValueError):
        entries = []
    lines = entryLines(entries)
    if not lines:
        raise ValueError(f"{stem}: chưa có mục Index (chạy bước 1 trích Index trước)")
    return json.dumps({"book": title, "max": limit, "entries": lines}, ensure_ascii=False, indent=0), len(lines)


def parseProposal(text: str, limit: int = MAX_TERMS) -> list[dict]:
    """The JSON array of the answer (fences and words around it allowed), checked; same name twice → once."""
    m = re.search(r"\[.*\]", text, re.S)
    if not m:
        raise ValueError("không thấy mảng JSON trong câu trả lời")
    try:
        items = json.loads(m.group(0))
    except ValueError as exc:
        raise ValueError(f"JSON sai: {exc}") from None
    if not isinstance(items, list) or not items:
        raise ValueError("mảng thuật ngữ rỗng")
    out, seen = [], set()
    for it in items:
        if not isinstance(it, dict):
            raise ValueError("mỗi phần tử phải là object {name, page, category, why}")
        name = str(it.get("name") or "").strip()
        if not name or len(name) > 120 or "\n" in name:
            raise ValueError(f"tên thuật ngữ không hợp lệ: {name!r}")
        if normKey(name) in seen:
            continue
        seen.add(normKey(name))
        page = it.get("page")
        out.append({"name": name, "page": page if isinstance(page, int) and not isinstance(page, bool) and page > 0 else None,
                    "category": str(it.get("category") or "").strip()[:60], "why": str(it.get("why") or "").strip()[:200]})
    return out[:limit]


def runFilter(paths: TermPaths, stem: str, title: str, session: Session, model: str,
              say: Callable[[str], None] = print, limit: int = MAX_TERMS) -> dict:
    content, n = filterInput(paths, stem, title, limit)
    session.start()
    try:
        terms = parseProposal(session.send(content), limit)
    except ValueError as exc:
        terms = parseProposal(session.send(f"Câu trả lời vừa rồi sai: {exc}. Trả lại đúng một mảng JSON như phần TRẢ VỀ, không chữ nào khác."), limit)
    out = {"book": stem, "title": title, "model": model, "at": time.strftime("%Y-%m-%d %H:%M"), "entries": n, "terms": terms}
    writeAtomic(paths.filters / f"{stem}.json", json.dumps(out, ensure_ascii=False, indent=1))
    say(f"[LỌC] {stem}: {n} mục Index → {len(terms)} thuật ngữ đề xuất")
    return out


def readProposal(paths: TermPaths, stem: str) -> dict | None:
    try:
        return json.loads((paths.filters / f"{stem}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def runFilters(paths: TermPaths, books: list[dict], args: argparse.Namespace, say: Callable[[str], None]) -> int:
    """`run.py -s f --books …`: one fresh conversation per book; a book that fails never stops the others."""
    from utils.llm import QuotaError, makeBackend
    from utils.steps import EXIT_ERR, EXIT_OK, EXIT_QUOTA

    prompt, bad = PROMPT.read_text(encoding="utf-8"), 0
    say(f"[LỌC] {len(books)} cuốn · model {args.model}")
    for b in books:
        try:
            runFilter(paths, b["stem"], b.get("title") or b["stem"], makeBackend(args.model, prompt, timeout=900),
                      args.model.replace("non-", ""), say)
        except QuotaError as exc:
            say(f"[DỪNG] hết quota: {exc}. Chạy lại khi quota hồi.")
            return EXIT_QUOTA
        except ValueError as exc:
            bad += 1
            say(f"[LỖI] {exc}")
    return EXIT_ERR if bad else EXIT_OK
