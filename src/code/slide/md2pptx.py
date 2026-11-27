"""Bước 4: nội dung slide Markdown -> PowerPoint theo template.

slide/section/Sách_01_slide.md -> slide/pptx/Sách_01.pptx

Code chỉ điền chữ và ảnh vào ô của layout; font, cỡ chữ, màu nằm trong Slide Master.
- Chữ trong ô: '- ' gạch đầu dòng (thụt 2 dấu cách = ý con), heading và dòng thường
  không có bullet; **đậm**, *nghiêng*; `code` và [chữ](link) giữ lại chữ; bảng thành
  mỗi hàng một dòng.
- Ô ảnh: đường dẫn (img/01.3.jpg) hoặc ![chú thích](img/01.3.jpg), tìm cạnh file slide
  và trong slide/md/. Ảnh co vừa khung, không cắt. Không thấy ảnh thì bỏ ô, ghi vào log.
- Ô chân trang (layout.FOOT): "<tên sách> · <tên chương>" lấy từ slide mở đầu (layout.COVER).
- Ô không dùng bị xóa (ô mục lục để trống vẫn hiện khung).
- Script vào speaker notes.
- Tên template ghi vào thuộc tính file (category = "template:<tên>").
"""

from __future__ import annotations

import io
import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.oxml.ns import qn
from pptx.shapes.placeholder import PlaceholderPicture

from slide.layout import COVER, COVER_KEYS, FOOT, Tpl
from slide.slidemd import FENCE_RE, Slide, checkSlides, parseSlides
from utils.bookdir import Book
from utils.fileio import writeAtomic
from utils.runlog import RunLog, eachPart


BULLET_RE = re.compile(r"^(\s*)[-+*]\s+(.*)$")
NUM_RE = re.compile(r"^(\s*)(\d+[.)]\s+.*)$")
HEAD_RE = re.compile(r"^#{1,6}\s+(.*)$")
INLINE_RE = re.compile(
    r"\*\*\*(.+?)\*\*\*|\*\*(.+?)\*\*|\*(\S(?:.*?\S)?)\*|`([^`]+)`|\[([^\]]+)\]\([^)]*\)"
)
ESC_RE = re.compile(r"\\([\\`*_\[\]#|<>])")
IMG_RE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)>]+?)>?\s*\)")
IMG_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff"}


def toParas(md: str) -> list[tuple[str, int, bool]]:
    """Markdown của một ô -> các đoạn (chữ, cấp, có bullet)."""
    paras: list[tuple[str, int, bool]] = []
    buf: list[str] = []
    fence = False

    def flush() -> None:
        if buf:
            paras.append((" ".join(buf), 0, False))
            buf.clear()

    for raw in md.splitlines():
        line = raw.rstrip()
        if FENCE_RE.match(line):
            flush()
            fence = not fence
            continue
        text = line.strip()
        if fence or not text:
            flush()
            if text:
                paras.append((text, 0, False))  # code: giữ từng dòng
            continue
        if text.startswith(">"):
            text = text.lstrip("> ").strip()
            line = text
        if text.startswith("|"):
            flush()
            cells = [c.strip() for c in text.strip("|").split("|")]
            if not all(set(c) <= set("-: ") for c in cells):  # bỏ hàng |---|---|
                paras.append((" • ".join(c for c in cells if c), 0, False))
            continue
        bullet, num = BULLET_RE.match(line), NUM_RE.match(line)
        head = HEAD_RE.match(text)
        if bullet or num:
            flush()
            lead, body = (bullet or num).groups()
            level = min(len(lead.replace("\t", "    ")) // 2, 4)
            paras.append((body, level, bool(bullet)))
        elif head:
            flush()
            paras.append((f"**{head.group(1)}**", 0, False))
        else:
            buf.append(text)
    flush()
    return paras


def inline(text: str) -> list[tuple[str, bool, bool]]:
    """Chữ có **đậm**, *nghiêng* -> các đoạn (chữ, đậm, nghiêng)."""
    parts: list[tuple[str, bool, bool]] = []
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            parts.append((text[pos:m.start()], False, False))
        both, bold, ital, code, link = m.groups()
        if both:
            parts.append((both, True, True))
        elif bold:
            parts.append((bold, True, False))
        elif ital:
            parts.append((ital, False, True))
        else:
            parts.append((code or link, False, False))
        pos = m.end()
    if pos < len(text):
        parts.append((text[pos:], False, False))
    return [(ESC_RE.sub(r"\1", t), b, i) for t, b, i in parts if t]


def plain(md: str) -> str:
    """Markdown -> chữ thường (speaker notes, chân trang)."""
    lines = ("".join(t for t, _, _ in inline(text)) for text, _, _ in toParas(md))
    return "\n".join(lines)


def openTpl(path: Path):
    """Mở template, bỏ các slide có sẵn trong file (thư viện icon, slide mẫu)."""
    prs = Presentation(str(path))
    for sid in list(prs.slides._sldIdLst):
        prs.part.drop_rel(sid.rId)
        prs.slides._sldIdLst.remove(sid)
    return prs


def holders(slide) -> dict:
    """Tên ô (theo layout) -> placeholder trên slide, ghép qua idx."""
    names = {p.placeholder_format.idx: p.name for p in slide.slide_layout.placeholders}
    return {names[p.placeholder_format.idx]: p for p in slide.placeholders
            if p.placeholder_format.idx in names}


def fillText(ph, md: str) -> None:
    tf = ph.text_frame
    tf.clear()
    for k, (text, level, bullet) in enumerate(toParas(md)):
        para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        para.level = level
        if not bullet:
            ppr = para._p.get_or_add_pPr()
            ppr.insert(0, ppr.makeelement(qn("a:buNone"), {}))
        for part, bold, ital in inline(text):
            run = para.add_run()
            run.text = part
            if bold:
                run.font.bold = True
            if ital:
                run.font.italic = True


def findImage(md: str, dirs: list[Path]) -> Path | None:
    match = IMG_RE.search(md)
    raw = match.group(1) if match else md.strip().strip("`\"'<>")
    if "\n" in raw or Path(raw).suffix.lower() not in IMG_EXTS:
        return None
    path = Path(raw)
    for p in [path] if path.is_absolute() else [d / path for d in dirs]:
        if p.is_file():
            return p
    return None


def fillImage(ph, path: Path) -> None:
    """Chèn ảnh vừa khung (không cắt), căn giữa trong ô."""
    left, top, box_w, box_h = ph.left, ph.top, ph.width, ph.height
    pic = ph.insert_picture(str(path))
    with Image.open(path) as img:
        ratio = img.width / img.height
    if box_w / box_h < ratio:
        width, height = box_w, int(box_w / ratio)
    else:
        width, height = int(box_h * ratio), box_h
    pic.crop_left = pic.crop_right = pic.crop_top = pic.crop_bottom = 0
    pic.left, pic.top = left + (box_w - width) // 2, top + (box_h - height) // 2
    pic.width, pic.height = width, height


def dropEmpty(slide) -> None:
    """Xóa ô không dùng: ô chữ trống, ô ảnh chưa có ảnh."""
    for ph in list(slide.placeholders):
        if isinstance(ph, PlaceholderPicture):
            continue
        if not ph.has_text_frame or not ph.text_frame.text.strip():
            ph._element.getparent().remove(ph._element)


def footText(slides: list[Slide]) -> str:
    """'<tên sách> · <tên chương>' từ slide mở đầu đầu tiên."""
    for s in slides:
        if s.layout == COVER:
            names = (plain(s.fields.get(k, "")).replace("\n", " ") for k in COVER_KEYS)
            return " · ".join(n for n in names if n)
    return ""


def makePptx(src: Path, out: Path, tpl: Tpl, img_dirs: list[Path]) -> str:
    slides = parseSlides(src.read_text(encoding="utf-8"))
    checkSlides(slides, tpl.layouts)
    prs = openTpl(tpl.pptx)
    lays = {lay.name: lay for lay in prs.slide_layouts}
    foot = footText(slides)
    miss = 0
    for sd in slides:
        slide = prs.slides.add_slide(lays[sd.layout])
        phs = holders(slide)
        for name, val in sd.fields.items():
            ph = phs[name]
            if ph.placeholder_format.type == PP_PLACEHOLDER.PICTURE:
                path = findImage(val, img_dirs)
                if path:
                    fillImage(ph, path)
                else:
                    miss += 1
            else:
                fillText(ph, val)
        if foot and FOOT in phs:
            fillText(phs[FOOT], foot)
        slide.notes_slide.notes_text_frame.text = plain(sd.script)
        dropEmpty(slide)
    prs.core_properties.category = f"template:{tpl.name}"     # web đọc lại (slide/deck.py): chương dựng bằng template nào
    buf = io.BytesIO()
    prs.save(buf)
    writeAtomic(out, buf.getvalue())
    note = f" | thiếu {miss} hình" if miss else ""
    return f"xong | {len(slides)} slide{note}"


def pptxBook(book: Book, keys: list[str], tpl: Tpl, overwrite: bool, log: RunLog) -> list[str]:
    def work(key: str, src: Path, out: Path) -> str:
        return makePptx(src, out, tpl, [src.parent, book.mdPath(key).parent])

    return eachPart(log, keys, lambda k: (book.slidePath(k), book.pptxPath(k)), work,
                    overwrite, "chưa có nội dung slide (bước 3)")
