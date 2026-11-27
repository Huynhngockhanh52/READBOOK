"""Gợi ý bảng chương cho book.toml (--init và nút "Gợi ý lại từ mục lục" trên web).

PDF: đọc bookmark (mục lục bên trái khi mở PDF). Mục cấp 1, riêng mục
"Part ..." thì lấy các chương cấp 2 bên trong. Trang cuối = trang đầu mục sau - 1.
EPUB: mỗi mục spine có tên trong mục lục mở đầu một chương; các mục sau nó
(chưa có tên) gộp vào chương đó.
"""

from __future__ import annotations

import re
from pathlib import Path

from translate.epub.split import readInfo
from translate.workspace import Chapter, tomlValue


NAMED = (
    "preface", "foreword", "introduction", "prologue", "epilogue",
    "conclusion", "afterword", "glossary", "index", "bibliography",
    "references", "acknowledgments", "acknowledgements",
)


def makeKey(title: str, used: set[str]) -> str:
    """'Chapter 3. Foo' -> '03', 'Appendix B' -> 'appendix_b', 'Preface' -> 'preface'."""
    low = title.strip().lower()
    m = re.match(r"(?:chapter|ch\.?)\s*(\d+)", low) or re.match(r"(\d+)\b", low)
    m_app = re.match(r"appendix\s+([a-z0-9]+)", low)
    if m:
        key = f"{int(m.group(1)):02d}"
    elif m_app:
        key = f"appendix_{m_app.group(1)}"
    else:
        words = re.findall(r"[a-z0-9]+", low)
        named = next((w for w in words if w in NAMED), None)
        key = named or "_".join(words[:2]) or "part"
    base, n = key, 2
    while key in used:
        key, n = f"{base}_{n}", n + 1
    used.add(key)
    return key


def pdfItems(toc: list[list]) -> list[tuple[str, int]]:
    items: list[tuple[str, int]] = []
    in_part = False
    for lvl, raw, page, *_ in toc:
        if page < 1:
            continue
        title = " ".join(raw.split())  # bookmark có thể chứa xuống dòng
        if lvl == 1:
            in_part = bool(re.match(r"part\s+([ivxlc]+|\d+)\b", title.lower()))
            if not in_part:
                items.append((title, page))
        elif lvl == 2 and in_part:
            items.append((title, page))
    seen: set[int] = set()
    unique: list[tuple[str, int]] = []
    for title, page in items:
        if page not in seen:
            seen.add(page)
            unique.append((title, page))
    return unique


def pdfChapters(src: Path) -> tuple[list[Chapter], int]:
    """(các chương gợi ý, số trang)."""
    import pymupdf

    with pymupdf.open(src) as doc:
        toc = doc.get_toc(simple=True)
        total = doc.page_count
    items = pdfItems(toc)
    used: set[str] = set()
    chapters = []
    for i, (title, page) in enumerate(items):
        end = items[i + 1][1] - 1 if i + 1 < len(items) else total
        chapters.append(Chapter(makeKey(title, used), title, pages=[page, max(page, end)]))
    return chapters, total


def epubChapters(src: Path) -> list[Chapter]:
    info = readInfo(src)
    groups: list[list] = []  # [tên, đầu, cuối]
    for item in info.spine:
        if item.toc_title:
            groups.append([item.toc_title, item.index, item.index])
        elif groups:
            groups[-1][2] = item.index
    used: set[str] = set()
    return [Chapter(makeKey(title, used), title, spine=start if start == end else [start, end])
            for title, start, end in groups]


def suggestChapters(src: Path, kind: str) -> list[Chapter]:
    """Bảng chương gợi ý; PDF không có bookmark thì trả về []."""
    return pdfChapters(src)[0] if kind == "pdf" else epubChapters(src)


def chapterToml(chapters: list[Chapter]) -> list[str]:
    lines: list[str] = []
    for ch in chapters:
        rng = f"pages = {tomlValue(ch.pages)}" if ch.pages is not None else f"spine = {tomlValue(ch.spine)}"
        lines += ["[[chapters]]", f"key = {tomlValue(ch.key)}", f"title = {tomlValue(ch.title)}", rng, ""]
    return lines


def suggest(src: Path, kind: str) -> str:
    """Gợi ý dạng các khối [[chapters]] của book.toml, để xem hoặc chép tay."""
    if kind == "pdf":
        chapters, total = pdfChapters(src)
        if not chapters:
            return (f"# {src.name}: PDF không có bookmark ({total} trang).\n"
                    "# Hãy tự điền [[chapters]] (key, title, pages = [đầu, cuối]) vào book.toml.")
        head = [f"# {src.name}: {total} trang, gợi ý từ bookmark.",
                "# Trang cuối có thể dư vài trang trắng/cuối chương; xoá mục không cần dịch."]
    else:
        info = readInfo(src)
        chapters = epubChapters(src)
        head = [f"# {src.name}: spine có {len(info.spine)} mục (số = vị trí spine)."]
        head += [f"#   {item.index:>3}  {item.href}" + (f"  {item.toc_title}" if item.toc_title else "")
                 for item in info.spine]
        head.append("# Gợi ý: mỗi mục có tên trong mục lục là một chương; xoá mục không cần dịch.")
    return "\n".join(head + [""] + chapterToml(chapters)).rstrip() + "\n"
