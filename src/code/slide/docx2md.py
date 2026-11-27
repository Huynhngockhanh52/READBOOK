"""Bước 1: DOCX đã duyệt -> Markdown, kèm các hình có chú thích.

done/Sách_01.docx -> slide/md/Sách_01.md, slide/md/img/01.1.jpg, 01.2.jpg ...

Style lấy theo template Word của phần dịch (Heading 1, KC H2-H4, KC DEF, Command).
Hình không có chú thích ngay bên dưới bị bỏ qua (thường là hình trang trí).
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run
from PIL import Image

from translate.core.md2docx import CODE_STYLE, DEF_STYLE, HEAD_STYLES
from utils.bookdir import Book, listDocx
from utils.config import partSuffix
from utils.fileio import writeAtomic
from utils.runlog import RunLog, eachPart


HEADS = {v.casefold(): k for k, v in HEAD_STYLES.items()} | {f"heading {n}": n for n in (2, 3, 4)}
CODE = CODE_STYLE.casefold()
DEF = DEF_STYLE.casefold()
CAP_STYLES = {"caption", "figure caption", "image caption", "chú thích", "chú thích hình"}
CAP_RE = re.compile(
    r"^\s*(?:hình|ảnh|figure|fig\.?|image|sơ\s+đồ|biểu\s+đồ)(?:\s|\d|[.:–—-])", re.IGNORECASE
)
LIST_RE = re.compile(r"^\s*(?P<mark>(?:\d+[.)]|[•·▪◦-]))\s+")
VML_IMAGE = "{urn:schemas-microsoft-com:vml}imagedata"


@dataclass(frozen=True)
class RunPart:
    text: str
    bold: bool
    italic: bool
    code: bool
    url: str | None


def styleName(obj) -> str:
    return str(getattr(getattr(obj, "style", None), "name", "") or "").strip().casefold()


def iterBlocks(doc) -> Iterator[Paragraph | Table]:
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


def getLink(run_el, para: Paragraph) -> str | None:
    node = run_el.getparent()
    while node is not None and node is not para._p:
        if node.tag == qn("w:hyperlink"):
            rel = para.part.rels.get(node.get(qn("r:id")) or "")
            if rel is not None:
                return str(rel.target_ref)
            anchor = node.get(qn("w:anchor"))
            return f"#{anchor}" if anchor else None
        node = node.getparent()
    return None


def runParts(para: Paragraph, style: str | None = None) -> Iterator[RunPart]:
    """style: style của đoạn nếu đã biết (tra style trong python-docx khá chậm)."""
    para_code = (style if style is not None else styleName(para)) == CODE
    for el in para._p.iter(qn("w:r")):
        run = Run(el, para)
        if run.text:
            # Run không gán style thì khỏi tra (python-docx sẽ quét toàn bộ styles.xml).
            code = para_code or (el.style is not None and styleName(run) == CODE)
            yield RunPart(run.text, bool(run.bold), bool(run.italic), code, getLink(el, para))


def escText(text: str) -> str:
    text = text.replace("\\", "\\\\")
    for c in "*_[]":
        text = text.replace(c, f"\\{c}")
    return text


def wrapCode(text: str) -> str:
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    mark = "`" * (longest + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{mark}{pad}{text}{pad}{mark}"


def formatRun(part: RunPart) -> str:
    if part.code:
        value = wrapCode(part.text)
    else:
        value = escText(part.text)
        if part.bold and part.italic:
            value = f"***{value}***"
        elif part.bold:
            value = f"**{value}**"
        elif part.italic:
            value = f"*{value}*"
    if part.url:
        value = f"[{value}]({part.url.replace(' ', '%20')})"
    return value


def paraText(para: Paragraph, style: str | None = None) -> str:
    return "".join(formatRun(p) for p in runParts(para, style)).strip()


def plainText(para: Paragraph) -> str:
    return "".join(Run(el, para).text for el in para._p.iter(qn("w:r"))).strip()


def codeText(para: Paragraph) -> str:
    """Chữ của khối code: bỏ dòng trống ở đầu và khoảng trắng ở cuối, nhưng giữ thụt lề của dòng đầu."""
    raw = "".join(Run(el, para).text for el in para._p.iter(qn("w:r")))
    return re.sub(r"^(?:[ \t]*\n)+", "", raw).rstrip()


def codeFence(text: str) -> str:
    longest = max((len(m) for m in re.findall(r"`{3,}", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}\n{text.rstrip()}\n{fence}"


def isCodeBlock(para: Paragraph, style: str) -> bool:
    """Đoạn style Command, hoặc đoạn thường mà mọi chữ là code (style ký tự Command) và có nhiều dòng. Đoạn KC DEF
    (định nghĩa, trích dẫn) luôn là trích dẫn, kể cả khi toàn bộ chữ là code."""
    if style == CODE:
        return True
    if style == DEF:
        return False
    parts = list(runParts(para, style))
    words = [p for p in parts if p.text.strip()]
    return bool(words) and all(p.code for p in words) and any("\n" in p.text for p in parts)


def paraMd(para: Paragraph) -> str:
    style = styleName(para)
    text = paraText(para, style)
    if not text:
        return ""
    if style in HEADS:
        return f"{'#' * HEADS[style]} {text}"
    if isCodeBlock(para, style):
        return codeFence(codeText(para))
    match = LIST_RE.match(plainText(para))
    if match:
        mark = match.group("mark")
        text = f"{'-' if mark in '•·▪◦' else mark} {LIST_RE.sub('', text, count=1)}"
    if style == DEF:
        return "\n".join(f"> {line}" for line in text.splitlines())
    return text


def tableMd(table: Table) -> str:
    rows = [["<br>".join(t for t in map(paraText, cell.paragraphs) if t).replace("|", "\\|")
             for cell in row.cells] for row in table.rows]
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    lines = ["| " + " | ".join(r + [""] * (width - len(r))) + " |" for r in rows]
    lines.insert(1, "| " + " | ".join(["---"] * width) + " |")
    return "\n".join(lines)


def imageRels(para: Paragraph) -> list[str]:
    rels = [b.get(qn("r:embed")) for b in para._p.iter(qn("a:blip"))]
    rels += [v.get(qn("r:id")) for v in para._p.iter(VML_IMAGE)]
    return [r for r in rels if r]


def isCaption(para: Paragraph) -> bool:
    text = plainText(para)
    style = styleName(para)
    return bool(text) and (style in CAP_STYLES or "caption" in style or bool(CAP_RE.match(text)))


def nextCaption(blocks: list, start: int) -> int | None:
    """Vị trí đoạn chú thích ngay sau hình (bỏ qua đoạn trống), hoặc None."""
    for i in range(start + 1, len(blocks)):
        block = blocks[i]
        if isinstance(block, Table) or imageRels(block):
            return None
        if plainText(block):
            return i if isCaption(block) else None
    return None


def toJpeg(blob: bytes) -> bytes:
    with Image.open(io.BytesIO(blob)) as img:
        img.load()
        if img.mode in {"RGBA", "LA"} or "transparency" in img.info:
            rgba = img.convert("RGBA")
            img = Image.new("RGB", rgba.size, "white")
            img.paste(rgba, mask=rgba.getchannel("A"))
        elif img.mode != "RGB":
            img = img.convert("RGB")
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=95, optimize=True)
        return out.getvalue()


def docxMd(src: Path, chap: str, allImages: bool = False) -> tuple[str, list[tuple[str, bytes]], int]:
    """Trả về (Markdown, [(tên hình, dữ liệu)], số hình bỏ qua vì không có chú thích).
    allImages: giữ cả hình không có chú thích (alt rỗng), dùng cho bản đọc trên web; slide thì bỏ."""
    doc = Document(str(src))
    blocks = list(iterBlocks(doc))
    used: set[int] = set()
    parts: list[str] = []
    images: list[tuple[str, bytes]] = []
    skipped = 0
    for i, block in enumerate(blocks):
        if i in used:
            continue
        if isinstance(block, Table):
            parts.append(tableMd(block))
            continue
        rels = imageRels(block)
        if rels:
            cap = nextCaption(blocks, i)
            if cap is None and not allImages:
                skipped += len(rels)
            else:
                alt = ""
                if cap is not None:
                    used.add(cap)
                    caption = plainText(blocks[cap])
                    alt = caption.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
                for rel in rels:
                    part = block.part.related_parts.get(rel)
                    if part is None:          # hình liên kết ra ngoài file (không nhúng): bỏ qua
                        continue
                    name = f"{chap}.{len(images) + 1}.jpg"
                    images.append((name, part.blob))
                    parts.append(f"![{alt}](img/{name})")
        parts.append(paraMd(block))
    return "\n\n".join(p for p in parts if p).rstrip() + "\n", images, skipped


def mdPart(src: Path, out: Path, chap: str, allImages: bool = False) -> str:
    markdown, images, skipped = docxMd(src, chap, allImages)
    kept = bad = 0
    for name, blob in images:
        try:
            data = toJpeg(blob)
        except Exception:             # hình không đọc được (EMF/WMF, file hỏng): bỏ riêng hình đó
            bad += 1
            markdown = re.sub(r"!\[.*?\]\(img/" + re.escape(name) + r"\)\n*", "", markdown)
            continue
        writeAtomic(out.parent / "img" / name, data)
        kept += 1
    writeAtomic(out, markdown)
    note = (f" | bỏ {skipped} hình không có chú thích" if skipped else "") + (f" | bỏ {bad} hình lỗi" if bad else "")
    return f"xong | {kept} hình{note}"


def mdBook(book: Book, keys: list[str], overwrite: bool, log: RunLog) -> list[str]:
    known = {book.donePath(k).name for k in book.keys}
    extra = [p.name for p in listDocx(book.done_dir) if p.name not in known]
    if extra:
        log.line(f"Bỏ qua DOCX không khớp tên chương nào: {', '.join(extra)}")

    def work(key: str, src: Path, out: Path) -> str:
        note = mdPart(src, out, partSuffix(key).lstrip("_"))  # tên hình: 01.1.jpg
        return note if src.parent == book.done_dir else f"{note} | bản chưa duyệt (docx/)"

    return eachPart(log, keys, lambda k: (book.slideDocx(k), book.mdPath(k)), work,
                    overwrite, "chưa có DOCX trong done/ hay docx/")
