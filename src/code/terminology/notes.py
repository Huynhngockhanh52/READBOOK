"""Sổ tay của một cuốn (notes/<stem>.md): đọc, điền key, thêm / sửa / đổi tên / xoá một mục — thuần, không đụng đĩa.

Định dạng (thiết kế 18):
    ---
    book_id: <stem>
    ---
    ## Ch.3 · Tên chương
    ### <name>
    - key: <10 hex>        (app điền; xoá giá trị khi đổi tên để app tạo lại)
    - page: <trang in>
    - category: <nhóm>
    - status: NON | CHUA | HIEU   (trống = NON; không phân biệt hoa thường)
    - definition: <dòng đầu>
      <các dòng tiếp, thụt lề ≥ 2 dấu cách>

Mọi chỗ sửa chỉ đụng đúng các dòng của mục đó: BOM, kiểu xuống dòng (CRLF / LF) và mọi chữ khác giữ nguyên.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from terminology.keys import normKey, termKey

FIELDS = ("key", "page", "category", "status", "definition")
STATUSES = ("NON", "CHUA", "HIEU")
FIELD_RE = re.compile(r"^\s*-\s*(key|page|category|status|definition)\s*:(.*)$", re.I)


@dataclass
class Entry:
    name: str
    key: str
    page: int | None
    category: str
    status: str
    definition: str
    chapter: str


@dataclass
class Notebook:
    book_id: str
    chapters: list[str]
    entries: list[Entry]
    dups: list[str] = field(default_factory=list)


@dataclass
class Block:
    name: str
    chapter: str
    start: int                                  # the "### " line
    end: int                                    # first line after the block
    fields: dict[str, list[int]]                # field -> [its line, continuation lines…]


def eolOf(line: str) -> str:
    return "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""


def bodyOf(line: str) -> str:
    return line.rstrip("\r\n")


def newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def normStatus(value: str) -> str:
    v = value.strip().upper()
    return v if v in STATUSES else "NON"


def isChapter(line: str) -> bool:
    return bodyOf(line).lstrip("﻿").startswith("## ")


def isEntry(line: str) -> bool:
    return bodyOf(line).lstrip("﻿").startswith("### ")


def frontEnd(lines: list[str]) -> int:
    """Index of the first line after the front matter (0 when there is none)."""
    if lines and bodyOf(lines[0]).lstrip("﻿").strip() == "---":
        for i in range(1, len(lines)):
            if bodyOf(lines[i]).strip() == "---":
                return i + 1
    return 0


def blocksOf(lines: list[str]) -> list[Block]:
    out: list[Block] = []
    chap = ""
    cur: Block | None = None
    last = None                                  # field whose continuation lines may follow
    for i in range(frontEnd(lines), len(lines)):
        body = bodyOf(lines[i]).lstrip("﻿")
        if body.startswith("## ") or body.startswith("### "):
            if cur:
                cur.end = i
                out.append(cur)
                cur = None
            if body.startswith("### "):
                cur = Block(body[4:].strip(), chap, i, len(lines), {})
            else:
                chap = body[3:].strip()
            last = None
            continue
        if cur is None:
            continue
        m = FIELD_RE.match(body)
        if m:
            name = m.group(1).lower()
            if name not in cur.fields:
                cur.fields[name] = [i]
                last = name
            else:
                last = None
        elif last == "definition" and body.startswith("  ") and body.strip():
            cur.fields["definition"].append(i)
        else:
            last = None
    if cur:
        out.append(cur)
    return out


def fieldValue(lines: list[str], idx: list[int]) -> str:
    first = FIELD_RE.match(bodyOf(lines[idx[0]]).lstrip("﻿")).group(2).strip()
    rest = [bodyOf(lines[j]).strip() for j in idx[1:]]
    return "\n".join([first, *rest]).strip()


def parseNotes(text: str) -> Notebook:
    lines = text.splitlines(keepends=True)
    book = ""
    for line in lines[:frontEnd(lines)]:
        m = re.match(r"^\s*book_id\s*:(.*)$", bodyOf(line).lstrip("﻿"))
        if m:
            book = m.group(1).strip()
    chapters = [bodyOf(x).lstrip("﻿")[3:].strip() for x in lines[frontEnd(lines):]
                if isChapter(x) and not isEntry(x)]
    entries: list[Entry] = []
    seen: set[str] = set()
    dups: list[str] = []
    for b in blocksOf(lines):
        val = {k: fieldValue(lines, idx) for k, idx in b.fields.items()}
        key = val.get("key") or termKey(b.name)
        if key in seen:
            dups.append(key)
            continue
        seen.add(key)
        page = re.search(r"\d+", val.get("page", ""))
        entries.append(Entry(b.name, key, int(page.group()) if page else None, val.get("category", ""),
                             normStatus(val.get("status", "")), val.get("definition", ""), b.chapter))
    return Notebook(book, chapters, entries, dups)


def fillKeys(text: str) -> tuple[str, list[str]]:
    """Điền `- key:` cho mục có key trống hoặc thiếu dòng key; không đổi gì khác. Trả (text mới, tên đã điền)."""
    lines = text.splitlines(keepends=True)
    nl = newline(text)
    added: list[str] = []
    for b in reversed(blocksOf(lines)):
        key = termKey(b.name)
        if "key" in b.fields:
            i = b.fields["key"][0]
            if fieldValue(lines, [i]):
                continue
            body = bodyOf(lines[i])
            lines[i] = body[: body.index(":") + 1] + " " + key + eolOf(lines[i])
        else:
            if not eolOf(lines[b.start]):
                lines[b.start] += nl
            lines.insert(b.start + 1, f"- key: {key}{nl}")
        added.insert(0, b.name)
    return "".join(lines), added


def fieldLines(name: str, value: str, nl: str) -> list[str]:
    parts = str(value).split("\n") if value else [""]
    first = f"- {name}:" + (f" {parts[0].strip()}" if parts[0].strip() else "")
    return [first + nl] + [f"  {p.strip()}{nl}" for p in parts[1:] if p.strip()]


def editBlock(lines: list[str], b: Block, name: str, fields: dict[str, str], nl: str) -> list[str]:
    """Các dòng mới của mục b: đổi tên (key để trống) và sửa / thêm các trường trong `fields`."""
    blk = lines[b.start:b.end]
    rel = {k: [j - b.start for j in idx] for k, idx in b.fields.items()}
    want = dict(fields)
    if name != b.name:
        blk[0] = f"### {name}" + (eolOf(blk[0]) or nl)
        want["key"] = ""
    for k in sorted(want, key=lambda f: -rel[f][0] if f in rel else 0):     # bottom-up: indices stay valid
        if k not in rel:
            continue
        idx = rel[k]
        blk[idx[0]:idx[-1] + 1] = fieldLines(k, want[k], eolOf(blk[idx[0]]) or nl)
    missing = [k for k in FIELDS if k in want and k not in rel]
    if missing:
        at = 1
        known = blocksOf(blk)[0].fields if blocksOf(blk) else {}
        if known:
            at = max(j for idx in known.values() for j in idx) + 1
        if not eolOf(blk[at - 1]):
            blk[at - 1] += nl
        new = [x for k in missing for x in fieldLines(k, want[k], nl)]
        blk[at:at] = new
    return blk


def newBlock(name: str, fields: dict[str, str], nl: str) -> list[str]:
    out = [f"### {name}{nl}"]
    for k in FIELDS:
        out += fieldLines(k, fields.get(k, ""), nl)
    return out


def insertIntoChapter(lines: list[str], chapter: str, block: list[str], nl: str) -> list[str]:
    start = frontEnd(lines)
    heads = [i for i in range(start, len(lines)) if isChapter(lines[i]) and not isEntry(lines[i])]
    pos = None
    for n, i in enumerate(heads):
        if bodyOf(lines[i]).lstrip("﻿")[3:].strip() == chapter:
            pos = heads[n + 1] if n + 1 < len(heads) else len(lines)
            break
    if pos is None:
        if lines and not eolOf(lines[-1]):
            lines[-1] += nl
        lines += [nl, f"## {chapter}{nl}"]
        pos = len(lines)
    if pos > 0 and not eolOf(lines[pos - 1]):
        lines[pos - 1] += nl
    add = ([nl] if pos > 0 and bodyOf(lines[pos - 1]).strip() else []) + block
    if pos < len(lines):
        add.append(nl)
    lines[pos:pos] = add
    return lines


def findBlock(lines: list[str], name: str) -> Block | None:
    want = normKey(name)
    return next((b for b in blocksOf(lines) if normKey(b.name) == want), None)


def setEntry(text: str, chapter: str, name: str, fields: dict[str, str], old: str | None = None) -> str:
    """Thêm mục `name` vào cuối `chapter` (tạo chương nếu thiếu), hoặc sửa mục `old` (đổi tên, sửa trường, chuyển
    chương). Đổi tên làm trống key để fillKeys tạo lại."""
    lines = text.splitlines(keepends=True)
    nl = newline(text)
    b = findBlock(lines, old) if old is not None else None
    if b is None:
        return "".join(insertIntoChapter(lines, chapter, newBlock(name, fields, nl), nl))
    blk = editBlock(lines, b, name, fields, nl)
    if chapter and chapter != b.chapter:
        del lines[b.start:b.end]
        while blk and not bodyOf(blk[-1]).strip():
            blk.pop()
        return "".join(insertIntoChapter(lines, chapter, blk, nl))
    lines[b.start:b.end] = blk
    return "".join(lines)


def dropEntry(text: str, name: str) -> str:
    lines = text.splitlines(keepends=True)
    b = findBlock(lines, name)
    if b is None:
        return text
    del lines[b.start:b.end]
    return "".join(lines)


def makeSkeleton(stem: str, chapters: list[str]) -> str:
    return f"---\nbook_id: {stem}\n---\n" + "".join(f"\n## {c}\n" for c in chapters)
