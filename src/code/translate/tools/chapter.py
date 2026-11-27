"""Thứ tự chương theo hậu tố tên file: Sách_preface, Sách_01, Sách_02 ...

Dùng chung cho docx2pdf.py và merge_pdf.py.
"""

from __future__ import annotations

from pathlib import Path


FRONT_MATTER = {
    "cover": 0,
    "title": 1,
    "copyright": 2,
    "dedication": 3,
    "foreword": 4,
    "preface": 5,
    "introduction": 6,
    "intro": 6,
}


class ChapterError(RuntimeError):
    """Tên file không cho biết vị trí chương."""


def chapterToken(path: Path) -> str:
    """'Sách_01.docx' -> '01'."""
    if "_" not in path.stem:
        raise ChapterError(f"Tên file không đúng dạng <tên>_<chương>: {path.name}")
    token = path.stem.rsplit("_", 1)[1].strip().casefold()
    if not token:
        raise ChapterError(f"Thiếu số chương trong tên file: {path.name}")
    return token


def chapterId(path: Path, front_ok: bool) -> tuple[int, int]:
    """(0, thứ tự) cho phần mở đầu, (1, số chương) cho chương."""
    token = chapterToken(path)
    if front_ok and token in FRONT_MATTER:
        return 0, FRONT_MATTER[token]
    if token.isdecimal():
        return 1, int(token)
    hint = " hoặc dùng --front-matter" if not front_ok else ""
    raise ChapterError(f"Chương phải là số (00, 01, 02){hint}: {path.name}")


def chapterSort(path: Path, front_ok: bool) -> tuple[int, int, str]:
    group, order = chapterId(path, front_ok)
    return group, order, path.name.casefold()


def listChapters(
    folder: Path, ext: str, front_ok: bool, skip: Path | None = None
) -> list[Path]:
    """Các file <tên>_<chương><ext> trong thư mục, sắp theo thứ tự chương.
    Bỏ file tạm của Word (~$...) và file skip; báo lỗi nếu trùng vị trí chương."""
    files = [
        p.resolve() for p in folder.iterdir()
        if p.is_file() and p.suffix.casefold() == ext
        and not p.name.startswith("~$") and p.resolve() != skip
    ]
    seen: dict[tuple[int, int], Path] = {}
    for p in files:
        cid = chapterId(p, front_ok)
        if cid in seen:
            raise ChapterError(f"Trùng vị trí chương: {seen[cid].name}, {p.name}")
        seen[cid] = p
    return sorted(files, key=lambda p: chapterSort(p, front_ok))
