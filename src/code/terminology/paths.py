"""Mọi đường dẫn trong data/terminology/ (thiết kế 18) và cách ghi file an toàn (file tạm rồi đổi tên)."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path


class TermPaths:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.notes = self.root / "notes"          # sổ tay: notes/<stem>.md
        self.index = self.root / "index"          # Index trích: index/<stem>.json; dán tay: index/<stem>.txt
        self.terms = self.root / "terms"          # file thuật ngữ: terms/<key>.md (giai đoạn B)
        self.scopes = self.root / "scopes"        # cụm và tầng theo lĩnh vực (giai đoạn B)
        self.figures = self.root / "figures"
        self.filters = self.root / "filter"       # đề xuất AI lọc thuật ngữ của một cuốn: filter/<stem>.json (bước f)
        self.logs = self.root / "logs"            # nhật ký thay đổi: logs/changes-YYYY-MM.log
        self.db_dir = self.root / "db"
        self.db_file = self.db_dir / "terminology.db"
        self.snaps = self.db_dir / "snap"         # bản sổ tay đã biết, để so ra thay đổi
        self.merges = self.root / "merges.json"

    def make(self) -> "TermPaths":
        for p in (self.notes, self.index, self.terms, self.scopes, self.figures, self.filters, self.logs, self.db_dir, self.snaps):
            p.mkdir(parents=True, exist_ok=True)
        return self


def readText(path: Path) -> str:
    """Đọc UTF-8 đúng như trên đĩa: không đổi CRLF thành LF (BOM nằm trong chữ, ghi lại y nguyên)."""
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def writeAtomic(path: Path, text: str) -> None:
    """Ghi UTF-8 (không tự thêm BOM, không đổi kiểu xuống dòng): ghi file tạm cùng thư mục rồi os.replace."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
