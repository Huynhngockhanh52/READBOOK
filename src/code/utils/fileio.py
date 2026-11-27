"""Đọc/ghi file an toàn dùng chung."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def writeAtomic(path: Path, data: bytes | str) -> None:
    """Ghi ra file tạm cạnh đích rồi đổi tên, tránh để lại file ghi dở."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_raw = tempfile.mkstemp(
        prefix=f".{path.stem}_", suffix=path.suffix, dir=str(path.parent)
    )
    os.close(fd)
    tmp_path = Path(tmp_raw)
    try:
        tmp_path.write_bytes(data)
        tmp_path.replace(path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def fileHash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for blk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(blk)
    return digest.hexdigest()


def textHash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def relName(path: Path, base: Path) -> str:
    """Đường dẫn tương đối dạng a/b/c; nằm ngoài base thì trả đường dẫn đầy đủ."""
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def readJson(path: Path) -> Any | None:
    """Đọc JSON; file không có hoặc hỏng thì trả None."""
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def writeJson(path: Path, data: Any) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    writeAtomic(path, text)


def isNewer(src: Path, out: Path) -> bool:
    """File đầu vào được sửa sau file đầu ra."""
    try:
        return src.stat().st_mtime > out.stat().st_mtime
    except OSError:
        return False
