"""Reading the page a model wrote for one term (prompt src/instructions/term_page.md, design 18c § 2): front matter
(vi, category, minutes), then exactly the 8 sections in order. parsePage() checks it and returns the parts, or raises
ValueError saying what is wrong (the writer asks the model once more with that reason).
"""
from __future__ import annotations

import json
import re

from terminology.diagram import checkDiagram

HEADS = {"Định nghĩa": "definition", "Sơ đồ": "diagram", "Giải thích": "explain", "Ví dụ minh hoạ": "example",
         "Hình trong sách": "figures", "Lưu ý": "notes", "Tự kiểm tra": "quiz", "Liên quan": "related"}
REQUIRED = ("definition", "diagram", "explain", "example", "quiz")
BLOCK = re.compile(r"```diagram\s*\n(.*?)\n```", re.S)
MIN_QUIZ = 3


def _strip(text: str) -> str:
    """Without a ``` fence the model may wrap the whole page in."""
    t = text.strip()
    m = re.match(r"^```[a-z]*\s*\n(.*)\n```$", t, re.S)
    return m.group(1).strip() if m and not t.startswith("```diagram") else t


def _diagrams(text: str, where: str) -> list[dict]:
    out = []
    for raw in BLOCK.findall(text):
        try:
            data = json.loads(raw)
        except ValueError as exc:
            raise ValueError(f"mục {where}: khối diagram không phải JSON hợp lệ ({exc})") from None
        try:
            out.append(checkDiagram(data))
        except ValueError as exc:
            raise ValueError(f"mục {where}: {exc}") from None
    return out


def parsePage(text: str, figure_ids: set[str], related: list[str]) -> dict:
    t = _strip(text)
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", t, re.S)
    if not m:
        raise ValueError("thiếu front matter (--- vi / category / minutes ---) ở đầu trang")
    meta: dict = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        if k.strip() in ("vi", "category", "minutes"):
            meta[k.strip()] = v.strip()
    for k in ("vi", "category"):
        if not meta.get(k):
            raise ValueError(f"front matter thiếu '{k}'")
    try:
        meta["minutes"] = max(1, min(30, int(re.sub(r"\D", "", str(meta.get("minutes", ""))) or 5)))
    except ValueError:
        meta["minutes"] = 5
    sections: dict[str, str] = {}
    cur = None
    for line in m.group(2).splitlines():
        h = re.match(r"^##\s+(.+?)\s*$", line)
        if h:
            if h.group(1) not in HEADS:
                raise ValueError(f"mục '{h.group(1)}' không có trong cấu trúc (chỉ: {', '.join(HEADS)})")
            cur = HEADS[h.group(1)]
            sections[cur] = ""
        elif cur:
            sections[cur] += line + "\n"
    sections = {k: v.strip() for k, v in sections.items()}
    head_of = {v: k for k, v in HEADS.items()}
    for k in REQUIRED:
        if not sections.get(k):
            raise ValueError(f"thiếu mục '{head_of[k]}'")
    main = _diagrams(sections["diagram"], "Sơ đồ")
    if len(main) != 1:
        raise ValueError("mục Sơ đồ phải có đúng một khối ```diagram")
    if len(_diagrams(sections["example"], "Ví dụ minh hoạ")) > 1:
        raise ValueError("mục Ví dụ minh hoạ chỉ được thêm một khối diagram")
    quiz = re.findall(r"(?m)^\s*\d+[.)]\s+(.+?)\s*\n\s*>\s*(.+?)\s*$", sections["quiz"])
    if len(quiz) < MIN_QUIZ:
        raise ValueError(f"mục Tự kiểm tra cần ít nhất {MIN_QUIZ} câu, mỗi câu một dòng '> đáp án'")
    figures = []
    for line in sections.get("figures", "").splitlines():
        f = re.match(r"^\s*[-*]\s*(F\d+)\s*\|\s*(.+?)\s*$", line)
        if f and f.group(1) in figure_ids:
            figures.append({"id": f.group(1), "caption": f.group(2)})
    allowed = {c.lower(): c for c in related}
    rel = [allowed[x.lower()] for x in re.findall(r"(?m)^\s*[-*]\s*(.+?)\s*$", sections.get("related", "")) if x.lower() in allowed]
    return {"meta": meta, "sections": sections, "diagram": main[0], "figures": figures, "quiz": quiz, "related": list(dict.fromkeys(rel))}
