"""Bước 2 (EPUB): chuyển XHTML từng chương thành text có cấu trúc Markdown.

part/Sách_01.xhtml -> text/Sách_01_text.txt (khối ngăn bởi '==========').
Heading, danh sách, bảng, code, trích dẫn được giữ ở dạng Markdown để bước 3
dịch giữ nguyên cấu trúc. Thống kê ghi vào manifest.json (mục "text").
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lxml import etree

from translate.epub.common import EPUB_NS, EpubError, localName, nodeText, parseXml
from utils.bookdir import Book
from utils.chunk import SEP, makeText, packBlocks
from utils.fileio import fileHash, readJson, relName, textHash, writeAtomic, writeJson
from utils.runlog import RunLog, eachPart


HEAD_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
BLOCK_TAGS = HEAD_TAGS | {
    "address", "article", "aside", "blockquote", "dd", "div", "dl", "dt",
    "figcaption", "figure", "footer", "form", "header", "hr", "li", "main",
    "nav", "ol", "p", "pre", "section", "table", "ul",
}
SKIP_TAGS = {"head", "script", "style", "noscript", "template"}
NOTE_CLASSES = {
    "admonition", "caution", "important", "note", "sidebar", "tip", "warning",
}
DOC_CLASSES = {
    "appendix", "bibliography", "chapter", "colophon", "dedication",
    "glossary", "index", "part", "preface", "prologue",
}


@dataclass(frozen=True)
class Ctx:
    """Dùng để chuẩn hóa cấp heading theo heading đầu tiên của chương."""

    first: Any | None
    base: int


def tagOf(node: Any) -> str:
    """Tên thẻ viết thường, bỏ namespace."""
    return localName(node.tag).lower()


def classNames(node: Any) -> set[str]:
    # Comment/processing instruction có thể trả None.
    raw = node.get("class") or ""
    return {s.casefold() for s in re.split(r"\s+", raw.strip()) if s}


def normInline(text: str) -> str:
    text = text.replace(" ", " ")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return text.strip()


def fence(text: str, least: int) -> str:
    runs = [len(m.group(0)) for m in re.finditer(r"`+", text)]
    return "`" * max(least, (max(runs) + 1) if runs else least)


def codeSpan(text: str) -> str:
    val = text.strip()
    tick = fence(val, 1)
    pad = " " if val.startswith("`") or val.endswith("`") else ""
    return f"{tick}{pad}{val}{pad}{tick}"


def imageText(node: Any) -> str:
    alt = node.get("alt", "").strip() or node.get("title", "").strip() or "image"
    src = node.get("src", "").strip()
    return f"![{alt}]({src})" if src else f"[Hình: {alt}]"


def inlineText(node: Any) -> str:
    parts: list[str] = []
    if node.text:
        parts.append(node.text)
    for child in node:
        tag = tagOf(child)
        if tag in SKIP_TAGS:
            val = ""
        elif tag == "br":
            val = "  \n"
        elif tag in {"strong", "b"}:
            inner = inlineText(child)
            val = f"**{inner}**" if inner else ""
        elif tag in {"em", "i"}:
            inner = inlineText(child)
            val = f"*{inner}*" if inner else ""
        elif tag == "code":
            val = codeSpan("".join(child.itertext()))
        elif tag == "a":
            inner = inlineText(child) or child.get("title", "").strip()
            href = child.get("href", "").strip()
            val = f"[{inner}]({href})" if inner and href else inner
        elif tag == "img":
            val = imageText(child)
        elif tag in BLOCK_TAGS:
            val = nodeText(child)
        else:
            val = inlineText(child)
            raw = "".join(child.itertext())
            if val and raw:
                if raw[0].isspace():
                    val = f" {val}"
                if raw[-1].isspace():
                    val = f"{val} "
        if val:
            parts.append(val)
        if child.tail:
            parts.append(child.tail)
    return normInline("".join(parts))


def epubType(node: Any) -> set[str]:
    raw = node.get(f"{{{EPUB_NS}}}type", "") or ""
    return {s.casefold() for s in raw.split() if s}


def structLevel(node: Any) -> int | None:
    """Cấp heading suy ra từ class sect1/section2... hoặc chapter/preface..."""
    cur = node
    while cur is not None and tagOf(cur) != "body":
        names = classNames(cur)
        for n in names:
            m = re.fullmatch(r"sect(?:ion)?[-_ ]?(\d+)", n)
            if m:
                return min(6, int(m.group(1)) + 1)
        if names & DOC_CLASSES or epubType(cur) & DOC_CLASSES:
            return 1
        cur = cur.getparent()
    return None


def headLevel(node: Any, ctx: Ctx) -> int:
    level = structLevel(node)
    if level is not None:
        return level
    level = max(1, min(6, int(tagOf(node)[1]) - ctx.base + 1))
    if node is not ctx.first and level == 1:
        level = 2
    return level


def codeLang(node: Any) -> str:
    for cur in (node, *node):
        for n in classNames(cur):
            m = re.match(r"(?:language|lang)-([A-Za-z0-9_+.-]+)$", n)
            if m:
                return m.group(1)
    return ""


def renderPre(node: Any) -> str:
    code = "".join(node.itertext()).replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    tick = fence(code, 3)
    return f"{tick}{codeLang(node)}\n{code}\n{tick}"


def quoteBlocks(blocks: list[str]) -> str:
    lines: list[str] = []
    for i, b in enumerate(blocks):
        if i:
            lines.append(">")
        for s in b.splitlines() or [""]:
            lines.append(f"> {s}" if s else ">")
    return "\n".join(lines)


def listItem(node: Any, ctx: Ctx) -> tuple[list[str], list[Any]]:
    blocks: list[str] = []
    nested: list[Any] = []
    if node.text and node.text.strip():
        blocks.append(normInline(node.text))
    for child in node:
        tag = tagOf(child)
        if tag in {"ul", "ol"}:
            nested.append(child)
        elif tag in {"p", "div", "section"}:
            val = inlineText(child)
            if val:
                blocks.append(val)
        else:
            blocks.extend(renderNode(child, ctx))
        if child.tail and child.tail.strip():
            blocks.append(normInline(child.tail))
    return [b for b in blocks if b], nested


def renderList(node: Any, ctx: Ctx, depth: int = 0) -> str:
    ordered = tagOf(node) == "ol"
    try:
        start = int(node.get("start", "1"))
    except ValueError:
        start = 1
    lines: list[str] = []
    items = [c for c in node if tagOf(c) == "li"]
    for i, item in enumerate(items):
        prefix = f"{start + i}. " if ordered else "- "
        indent = "  " * depth
        pad = " " * len(prefix)
        blocks, nested = listItem(item, ctx)
        first = (blocks[0] if blocks else "").splitlines() or [""]
        lines.append(f"{indent}{prefix}{first[0]}")
        lines.extend(f"{indent}{pad}{s}" for s in first[1:])
        for b in blocks[1:]:
            lines.extend(f"{indent}{pad}{s}" for s in b.splitlines())
        for sub in nested:
            text = renderList(sub, ctx, depth + 1)
            if text:
                lines.extend(text.splitlines())
    return "\n".join(lines)


def tableCell(node: Any) -> str:
    return inlineText(node).replace("|", r"\|").replace("\n", "<br>")


def renderTable(node: Any) -> str:
    rows: list[list[str]] = []
    heads: list[bool] = []
    for row in node.iter():
        if tagOf(row) != "tr":
            continue
        cells = [c for c in row if tagOf(c) in {"th", "td"}]
        if cells:
            rows.append([tableCell(c) for c in cells])
            heads.append(any(tagOf(c) == "th" for c in cells))
    if not rows:
        return nodeText(node)
    cols = max(len(r) for r in rows)
    fixed = [r + [""] * (cols - len(r)) for r in rows]
    if not heads[0]:
        fixed.insert(0, [f"Column {i}" for i in range(1, cols + 1)])
    lines = ["| " + " | ".join(fixed[0]) + " |"]
    lines.append("| " + " | ".join("---" for _ in range(cols)) + " |")
    lines.extend("| " + " | ".join(r) + " |" for r in fixed[1:])
    return "\n".join(lines)


def isPageBreak(node: Any) -> bool:
    role = (node.get("role", "") or "").casefold()
    return "pagebreak" in epubType(node) or role == "doc-pagebreak"


def renderKids(node: Any, ctx: Ctx) -> list[str]:
    blocks: list[str] = []
    if node.text and node.text.strip():
        blocks.append(normInline(node.text))
    for child in node:
        blocks.extend(renderNode(child, ctx))
        if child.tail and child.tail.strip():
            blocks.append(normInline(child.tail))
    return [b for b in blocks if b.strip()]


def one(val: str) -> list[str]:
    return [val] if val else []


def renderNode(node: Any, ctx: Ctx) -> list[str]:
    tag = tagOf(node)
    if not tag or tag in SKIP_TAGS or tag == "nav" or isPageBreak(node):
        return []
    if tag in HEAD_TAGS:
        if node is ctx.first:
            return []
        val = inlineText(node)
        return [f"{'#' * headLevel(node, ctx)} {val}"] if val else []
    if tag == "p":
        return one(inlineText(node))
    if tag == "pre":
        return [renderPre(node)]
    if tag in {"ul", "ol"}:
        return one(renderList(node, ctx))
    if tag == "blockquote":
        return one(quoteBlocks(renderKids(node, ctx)))
    if tag == "table":
        return one(renderTable(node))
    if tag == "hr":
        return ["---"]
    if tag == "img":
        return one(imageText(node))
    if tag in {"figure", "dl"}:
        return renderKids(node, ctx)
    if tag == "figcaption":
        val = inlineText(node)
        return [f"*{val}*"] if val else []
    if tag == "dt":
        val = inlineText(node)
        return [f"**{val}**"] if val else []
    if tag == "dd":
        blocks = renderKids(node, ctx)
        return [quoteBlocks(blocks)] if blocks else []
    if tag in {"math", "svg"}:
        return one(etree.tostring(node, encoding="unicode", with_tail=False).strip())
    blocks = renderKids(node, ctx)
    if classNames(node) & NOTE_CLASSES and blocks:
        return [quoteBlocks(blocks)]
    return blocks


def findBody(root: Any, path: Path) -> Any:
    for n in root.iter():
        if tagOf(n) == "body":
            return n
    raise EpubError(f"XHTML không có body: {path.name}")


def getTitle(root: Any, first: Any | None, path: Path) -> str:
    if first is not None:
        title = inlineText(first)
        if title:
            return title
    for n in root.iter():
        if tagOf(n) == "title" and nodeText(n):
            return nodeText(n)
    return re.sub(r"[_-]+", " ", path.stem).strip() or path.stem


def toBlocks(path: Path) -> tuple[str, list[str]]:
    """XHTML -> (tiêu đề chương, các khối Markdown)."""
    root = parseXml(path.read_bytes(), path.name)
    body = findBody(root, path)
    first = next(
        (n for n in body.iter() if tagOf(n) in HEAD_TAGS and nodeText(n)), None
    )
    title = getTitle(root, first, path)
    base = int(tagOf(first)[1]) if first is not None else 1
    blocks = [f"# {title}", *renderKids(body, Ctx(first, base))]
    clean: list[str] = []
    for b in blocks:
        val = b.strip()
        if val and (not clean or val != clean[-1]):
            clean.append(val)
    if clean == [f"# {title}"]:
        raise EpubError(f"XHTML không có nội dung chữ: {path.name}")
    return title, clean


def saveText(book: Book, stats: dict[str, dict[str, Any]], limit: int) -> None:
    """Ghi thống kê bước 2 vào manifest.json (nếu có)."""
    mani = readJson(book.mani_path)
    if not isinstance(mani, dict) or not isinstance(mani.get("parts"), list):
        return
    for part in mani["parts"]:
        if isinstance(part, dict) and part.get("key") in stats:
            part["text"] = stats[part["key"]]
    mani["text_conversion"] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "limit": limit,
        "separator": SEP,
        "updated_parts": len(stats),
    }
    writeJson(book.mani_path, mani)


def extractEpub(
    book: Book, keys: list[str], overwrite: bool, log: RunLog, limit: int
) -> list[str]:
    """Trả về danh sách chương bị lỗi."""
    stats: dict[str, dict[str, Any]] = {}

    def work(key: str, src: Path, out: Path) -> str:
        title, blocks = toBlocks(src)
        chunks, over = packBlocks(blocks, limit, carry=True)
        text = makeText(chunks)
        writeAtomic(out, text)
        stats[key] = {
            "output": relName(out, book.work),
            "format": "markdown_in_txt",
            "title": title,
            "source_blocks": len(blocks),
            "translation_chunks": len(chunks),
            "oversized_blocks": over,
            "characters": len(text),
            "source_sha256": fileHash(src),
            "output_sha256": textHash(text),
        }
        note = f" | {over} khối dài hơn {limit:,} ký tự" if over else ""
        return f"xong | {len(blocks)} khối → {len(chunks)} phần{note}"

    fails = eachPart(
        log, keys, lambda k: (book.partPath(k), book.textPath(k)), work,
        overwrite, "chưa có file part (bước 1)",
    )
    if stats:
        saveText(book, stats, limit)
    return fails
