"""Thư mục làm việc và tên file từng chương của một cuốn sách.

data/<năm>/<Tên sách>/                (translate/workspace.py: quy tắc tên, book.toml)
    book.toml                         tên, file nguồn, loại, bảng chương
    trans/part/01.pdf|.xhtml          bước 1 tách chương
    trans/text/01.txt                 bước 2 trích text
    trans/md/01.md                    bước 3 bản dịch thô
    trans/docx/<Tên sách>_01.docx     bước 4 tạo DOCX
    trans/done/<Tên sách>_01.docx     bản DOCX đã duyệt, đầu vào phần slide (chưa duyệt thì slide lấy bản docx/)
    trans/read/01.md (+ img/)         bản cho thẻ Đọc trên web, tạo từ done/ hoặc docx/
    trans/manifest.json               chỉ có ở EPUB
    slide/md/01.md (+ md/img/)        slide bước 1
    slide/sum/01.md                   slide bước 2
    slide/section/01.md               slide bước 3
    slide/pptx/<Tên sách>_01.pptx     slide bước 4
    slide/pdf/<Tên sách>_01.pdf       slide bước 5 (PowerPoint xuất PDF, để xem trên web)
    slide/_old/<thư mục>/...          bản cũ của sum/section/pptx trước khi bị làm lại

File nội bộ chỉ dùng khoá chương; file hay được gửi đi (docx, done, pptx, pdf) giữ đủ tên sách.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from translate.workspace import TOML, bookFolder, readBook
from utils.config import ConfigError, getRoot


KINDS = {".pdf": "pdf", ".epub": "epub"}


def fileKey(key: str) -> str:
    """Khoá chương dùng trong tên file: bỏ dấu '_' ở đầu ('_part1' -> 'part1')."""
    return key.lstrip("_")


@dataclass(frozen=True)
class Book:
    name: str   # tên sách (không có năm)
    kind: str   # "pdf" | "epub"
    src: Path   # file sách gốc; có thể đã bị xoá hay đổi tên
    work: Path  # data/<năm>/<tên>/
    plan: dict[str, Any]  # khóa chương -> [trang đầu, trang cuối] (PDF) | spine (EPUB) | None

    @property
    def keys(self) -> list[str]:
        return list(self.plan)

    @property
    def trans_dir(self) -> Path:
        return self.work / "trans"

    @property
    def part_dir(self) -> Path:
        return self.trans_dir / "part"

    @property
    def text_dir(self) -> Path:
        return self.trans_dir / "text"

    @property
    def tran_dir(self) -> Path:
        return self.trans_dir / "md"

    @property
    def docx_dir(self) -> Path:
        return self.trans_dir / "docx"

    @property
    def done_dir(self) -> Path:
        return self.trans_dir / "done"

    @property
    def read_dir(self) -> Path:
        return self.trans_dir / "read"

    @property
    def mani_path(self) -> Path:
        return self.trans_dir / "manifest.json"

    @property
    def slide_dir(self) -> Path:
        return self.work / "slide"

    def stem(self, key: str) -> str:
        """Tên file đủ tên sách: 'Tên sách_01'."""
        return f"{self.name}_{fileKey(key)}"

    def partPath(self, key: str) -> Path:
        ext = ".pdf" if self.kind == "pdf" else ".xhtml"
        return self.part_dir / f"{fileKey(key)}{ext}"

    def textPath(self, key: str) -> Path:
        return self.text_dir / f"{fileKey(key)}.txt"

    def tranPath(self, key: str) -> Path:
        return self.tran_dir / f"{fileKey(key)}.md"

    def docxPath(self, key: str) -> Path:
        return self.docx_dir / f"{self.stem(key)}.docx"

    def donePath(self, key: str) -> Path:
        return self.done_dir / f"{self.stem(key)}.docx"

    def slideDocx(self, key: str) -> Path:
        """DOCX làm slide: bản đã duyệt trong done/; chưa duyệt thì bản trong docx/ (như thẻ Đọc).
        Không có cả hai thì trả về đường dẫn trong done/ (để báo thiếu)."""
        done, docx = self.donePath(key), self.docxPath(key)
        return docx if not done.is_file() and docx.is_file() else done

    def readPath(self, key: str) -> Path:
        return self.read_dir / f"{fileKey(key)}.md"

    def mdPath(self, key: str) -> Path:
        return self.slide_dir / "md" / f"{fileKey(key)}.md"

    def sumPath(self, key: str) -> Path:
        return self.slide_dir / "sum" / f"{fileKey(key)}.md"

    def slidePath(self, key: str) -> Path:
        return self.slide_dir / "section" / f"{fileKey(key)}.md"

    def pptxPath(self, key: str) -> Path:
        return self.slide_dir / "pptx" / f"{self.stem(key)}.pptx"

    def pdfPath(self, key: str) -> Path:
        return self.slide_dir / "pdf" / f"{self.stem(key)}.pdf"


def listDocx(folder: Path) -> list[Path]:
    """Các file .docx trong thư mục (bỏ file khóa ~$ của Word), xếp theo tên."""
    return sorted(p for p in folder.glob("*.docx") if not p.name.startswith("~$"))


def bookKind(src: Path) -> str:
    kind = KINDS.get(src.suffix.lower())
    if kind is None:
        raise ConfigError(f"Chỉ hỗ trợ .pdf và .epub: {src.name}")
    return kind


def sourcePath(raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else getRoot() / path


def openBook(src: Path, root: Path | None = None) -> Book:
    """src: thư mục sách data/<năm>/<tên>, file book.toml, hoặc file sách (.pdf/.epub).
    root: thư mục data (mặc định READBOOK/data)."""
    src = Path(src).expanduser()
    if src.is_dir():
        folder = src
    elif src.name == TOML:
        folder = src.parent
    else:
        bookKind(src)
        folder = bookFolder(src.stem, root)
        if not (folder / TOML).is_file():
            raise ConfigError(
                f"Chưa có {folder / TOML}. Tạo bằng: "
                f'python src/code/translate/pipeline.py -i "{src}" --init'
            )
    cfg = readBook(folder)
    if not cfg.chapters:
        raise ConfigError(f"{folder / TOML} chưa có chương nào. Điền [[chapters]] (gợi ý: --init).")
    plan: dict[str, Any] = {}
    for ch in cfg.chapters:
        if ch.key in plan:
            raise ConfigError(f"Hai chương trùng khoá {ch.key!r} trong {folder / TOML}.")
        plan[ch.key] = ch.pages if cfg.kind == "pdf" else ch.spine
    return Book(name=cfg.title, kind=cfg.kind, src=sourcePath(cfg.source), work=folder, plan=plan)
