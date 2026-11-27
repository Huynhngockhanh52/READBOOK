"""Bước 4: chuyển Markdown tiếng Việt sang DOCX theo template Word.

tran/Sách_01_vi.md -> docx/Sách_01.docx

Template (mặc định src/assets/templates/sample.docx) phải có các style:
Heading 1, KC H2, KC H3, KC H4, KC NORMAL, KC DEF và Command.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import mistune
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.shared import Inches

from utils.bookdir import Book
from utils.config import TPL_DIR
from utils.fileio import fileHash, readJson, relName, writeAtomic, writeJson
from utils.runlog import RunLog, eachPart


TEMPLATE = TPL_DIR / "sample.docx"
HEAD_STYLES = {1: "Heading 1", 2: "KC H2", 3: "KC H3", 4: "KC H4"}
NORM_STYLE = "KC NORMAL"
CODE_STYLE = "Command"
DEF_STYLE = "KC DEF"
PARA_STYLES = tuple(HEAD_STYLES.values()) + (NORM_STYLE, DEF_STYLE)


class DocxError(RuntimeError):
    """Không tạo được DOCX."""


def checkTpl(tpl: Path) -> None:
    """Template phải tồn tại và có đủ style bắt buộc."""
    if not tpl.is_file():
        raise DocxError(f"Không tìm thấy template: {tpl}")
    try:
        doc = Document(tpl)
    except Exception as exc:
        raise DocxError(f"Không mở được template {tpl}: {exc}") from exc
    missing: list[str] = []
    for name in PARA_STYLES + (CODE_STYLE,):
        try:
            style = doc.styles[name]
        except KeyError:
            missing.append(name)
            continue
        ok = {WD_STYLE_TYPE.PARAGRAPH}
        if name == CODE_STYLE:
            ok.add(WD_STYLE_TYPE.CHARACTER)
        if style.type not in ok:
            missing.append(f"{name} (sai loại style)")
    if missing:
        raise DocxError(f"Template thiếu style: {', '.join(missing)}")


class DocWriter:
    """Duyệt cây AST của mistune và thêm đoạn vào document."""

    def __init__(self, doc: Any) -> None:
        self.doc = doc
        self.code_para = doc.styles[CODE_STYLE].type == WD_STYLE_TYPE.PARAGRAPH

    def addRun(self, para: Any, text: str, bold: bool = False,
               italic: bool = False, code: bool = False) -> None:
        run = para.add_run(text)
        if bold:
            run.bold = True
        if italic:
            run.italic = True
        if code:
            try:
                run.style = CODE_STYLE
            except ValueError:
                run.font.name = "Consolas"

    def addInline(self, para: Any, nodes: list[dict], bold: bool = False,
                  italic: bool = False) -> None:
        for node in nodes:
            kind = str(node.get("type", ""))
            kids = node.get("children") or []
            raw = node.get("raw")
            if kind == "text":
                self.addRun(para, str(raw or ""), bold, italic)
            elif kind == "strong":
                self.addInline(para, kids, True, italic)
            elif kind == "emphasis":
                self.addInline(para, kids, bold, True)
            elif kind == "codespan":
                self.addRun(para, str(raw or ""), bold, italic, True)
            elif kind in {"linebreak", "softbreak"}:
                self.addRun(para, "\n", bold, italic)
            elif kind == "link":
                self.addInline(para, kids, bold, italic)
                url = str((node.get("attrs") or {}).get("url", ""))
                if url and url not in nodeText(node):
                    self.addRun(para, f" ({url})", bold, italic)
            elif kind == "image":
                url = str((node.get("attrs") or {}).get("url", ""))
                val = f"[{nodeText(node) or 'image'}]"
                self.addRun(para, f"{val} ({url})" if url else val, bold, italic)
            elif isinstance(raw, str):
                self.addRun(para, raw, bold, italic)
            elif kids:
                self.addInline(para, kids, bold, italic)

    def indent(self, para: Any, depth: int, hanging: bool = False) -> None:
        fmt = para.paragraph_format
        fmt.left_indent = Inches(0.25 * (depth + 1))
        if hanging:
            fmt.first_line_indent = Inches(-0.18)

    def addPara(self, nodes: list[dict], style: str = NORM_STYLE, prefix: str = "",
                depth: int = -1, quote: bool = False) -> None:
        para = self.doc.add_paragraph(style=style)
        if depth >= 0:
            self.indent(para, depth, True)
        elif quote:
            self.indent(para, 0)
        if prefix:
            self.addRun(para, prefix)
        self.addInline(para, nodes)

    def addList(self, node: dict, depth: int = 0, style: str = NORM_STYLE) -> None:
        attrs = node.get("attrs") or {}
        ordered = bool(attrs.get("ordered", False))
        start = int(attrs.get("start") or 1)
        for i, item in enumerate(node.get("children") or []):
            prefix = f"{start + i}. " if ordered else "• "
            first = True
            for child in item.get("children") or []:
                kind = str(child.get("type", ""))
                if kind in {"block_text", "paragraph"}:
                    self.addPara(child.get("children") or [], style,
                                 prefix if first else "", depth)
                    first = False
                elif kind == "list":
                    self.addList(child, depth + 1, style)
                else:
                    self.addBlock(child, depth, use_def=style == DEF_STYLE)
            if first:
                self.addPara([], style, prefix, depth)

    def addCode(self, node: dict, quote: bool = False) -> None:
        raw = str(node.get("raw", ""))
        if self.code_para:
            para = self.doc.add_paragraph(style=CODE_STYLE)
            self.addRun(para, raw)
        else:
            para = self.doc.add_paragraph(style=NORM_STYLE)
            self.addRun(para, raw, code=True)
        if quote:
            self.indent(para, 0)
        para.paragraph_format.keep_together = True

    def addBlock(self, node: dict, depth: int = 0, quote: bool = False,
                 use_def: bool = False) -> None:
        kind = str(node.get("type", ""))
        kids = node.get("children") or []
        body = DEF_STYLE if use_def else NORM_STYLE
        if kind == "heading":
            level = int((node.get("attrs") or {}).get("level", 1))
            self.addPara(kids, HEAD_STYLES.get(level, NORM_STYLE))
        elif kind in {"paragraph", "block_text"}:
            self.addPara(kids, body, quote=quote)
        elif kind == "block_code":
            self.addCode(node, quote)
        elif kind == "list":
            self.addList(node, depth, body)
        elif kind == "block_quote":
            for child in kids:
                self.addBlock(child, depth, False, True)
        elif kind == "thematic_break":
            self.addPara([{"type": "text", "raw": "────────────────"}])
        elif kind == "blank_line":
            return
        elif isinstance(node.get("raw"), str):
            self.addPara([{"type": "text", "raw": str(node["raw"])}], body, quote=quote)
        else:
            for child in kids:
                self.addBlock(child, depth, quote, use_def)


def nodeText(node: dict) -> str:
    if str(node.get("type", "")) in {"linebreak", "softbreak"}:
        return "\n"
    if isinstance(node.get("raw"), str):
        return node["raw"]
    return "".join(nodeText(n) for n in node.get("children") or [] if isinstance(n, dict))


def makeDocx(src: Path, out: Path, tpl: Path) -> None:
    """Mở bản sao của template, xóa phần thân, thêm nội dung Markdown."""
    if out.resolve() == tpl.resolve():
        raise DocxError("File đầu ra trùng với template.")
    nodes = mistune.create_markdown(renderer="ast")(src.read_text(encoding="utf-8"))
    if not isinstance(nodes, list):
        raise DocxError("Không phân tích được Markdown.")
    doc = Document(tpl)
    body = doc.element.body
    for child in list(body):
        if not child.tag.endswith("}sectPr"):
            body.remove(child)
    writer = DocWriter(doc)
    for node in nodes:
        writer.addBlock(node)
    buf = io.BytesIO()
    doc.save(buf)
    Document(io.BytesIO(buf.getvalue()))  # kiểm tra mở lại được
    writeAtomic(out, buf.getvalue())


def saveDocx(book: Book, keys: list[str]) -> None:
    """EPUB: ghi thông tin bản dịch và DOCX vào manifest.json."""
    mani = readJson(book.mani_path)
    if not isinstance(mani, dict) or not isinstance(mani.get("parts"), list):
        return
    for part in mani["parts"]:
        key = part.get("key") if isinstance(part, dict) else None
        if key not in keys:
            continue
        md, docx = book.tranPath(key), book.docxPath(key)
        if not (md.is_file() and docx.is_file()):
            continue
        part["translation"] = {
            "output": relName(md, book.work),
            "characters": len(md.read_text(encoding="utf-8")),
            "size_bytes": md.stat().st_size,
            "sha256": fileHash(md),
        }
        part["docx"] = {
            "output": relName(docx, book.work),
            "size_bytes": docx.stat().st_size,
            "sha256": fileHash(docx),
        }
    writeJson(book.mani_path, mani)


def docxBook(
    book: Book, keys: list[str], overwrite: bool, log: RunLog, tpl: Path = TEMPLATE
) -> list[str]:
    """Trả về danh sách chương bị lỗi."""
    checkTpl(tpl)

    def work(key: str, src: Path, out: Path) -> str:
        makeDocx(src, out, tpl)
        return "xong"

    fails = eachPart(
        log, keys, lambda k: (book.tranPath(k), book.docxPath(k)), work,
        overwrite, "chưa có bản dịch (bước 3)",
    )
    if book.kind == "epub":
        saveDocx(book, keys)
    return fails
