"""File thuật ngữ `terms/<key>.md` (thiết kế 18 § File thuật ngữ): front matter (key, name, category, scope, by) rồi các
mục theo thứ tự cố định. `by` nói ai viết từng mục; mục `ban` (anh/chị đã sửa) không bao giờ bị AI ghi đè."""
from __future__ import annotations

import re

SECTIONS = [("definition", "Định nghĩa"), ("diagram", "Sơ đồ"), ("explain", "Giải thích"), ("example", "Ví dụ minh hoạ"),
            ("figures", "Hình trong sách"), ("notes", "Lưu ý"), ("quiz", "Tự kiểm tra"), ("related", "Liên quan"),
            ("read", "Đọc trong sách"), ("mine", "Ghi chú của tôi")]
META = ("key", "name", "vi", "category", "scope", "minutes", "sources", "model", "learn")   # front matter, in this order
MINE = "mine"                                 # the person's own note: always theirs ("ban")
BY_HEAD = {h: k for k, h in SECTIONS}
APP = "app"                                   # sections the app writes itself (Đọc trong sách)


def renderBy(by: dict[str, str]) -> str:
    return "{" + ", ".join(f"{k}: {v}" for k, v in by.items()) + "}"


def renderTerm(meta: dict, sections: dict[str, str]) -> str:
    head = ["---"] + [f"{k}: {meta[k]}" for k in META if meta.get(k) not in (None, "")] + [f"by: {renderBy(meta.get('by', {}))}", "---"]
    body = []
    for key, title in SECTIONS:
        text = (sections.get(key) or "").strip()
        if text:
            body += ["", f"## {title}", "", text]
    return "\n".join(head + body) + "\n"


def parseTerm(text: str) -> tuple[dict, dict[str, str]]:
    meta: dict = {"by": {}}
    rest = text
    if text.startswith("---"):
        head, _, rest = text[3:].partition("\n---")
        for line in head.strip().splitlines():
            k, _, v = line.partition(":")
            k, v = k.strip(), v.strip()
            if k == "by":
                meta["by"] = {a.strip(): b.strip() for a, _, b in (p.partition(":") for p in v.strip("{} ").split(",")) if a.strip()}
            elif k:
                meta[k] = v
    sections, cur = {}, None
    for line in rest.splitlines():
        m = re.match(r"^## (.+?)\s*$", line)
        if m and m.group(1) in BY_HEAD:
            cur = BY_HEAD[m.group(1)]
            sections[cur] = []
        elif cur:
            sections[cur].append(line)
    return meta, {k: "\n".join(v).strip() for k, v in sections.items()}


def mergeTerm(old_text: str | None, meta: dict, new: dict[str, str], who: str) -> str:
    """The file with the new sections, keeping every section the old file marks `ban`; `by` follows who wrote each."""
    old_meta, old = parseTerm(old_text) if old_text else ({"by": {}}, {})
    by, out = {}, {}
    for key, _ in SECTIONS:
        if (old_meta["by"].get(key) == "ban" or key == MINE) and old.get(key):
            out[key], by[key] = old[key], "ban"
        elif new.get(key):
            out[key], by[key] = new[key], (APP if key == "read" else who)
    merged = {**{k: v for k, v in old_meta.items() if k != "by"}, **{k: v for k, v in meta.items() if k != "by"}}
    if old_meta["by"].get("category") == "ban":           # a category the admin set stays
        merged["category"], by["category"] = old_meta.get("category", ""), "ban"
    return renderTerm({**merged, "by": {k: v for k, v in by.items() if v != APP}}, out)
