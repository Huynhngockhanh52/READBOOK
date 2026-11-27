"""Đường dẫn gốc của READBOOK; đọc config/env.py (Gemini) và config/env_split.py.

env_split.py (pdf_splits / epub_splits) chỉ còn dùng cho công cụ chuyển dữ liệu cũ (translate/migrate.py);
bảng chương của mỗi cuốn nay nằm trong data/<năm>/<tên>/book.toml."""

from __future__ import annotations

import importlib.util
import re
import runpy
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[3]
INSTR_DIR = ROOT_DIR / "src" / "instructions"
TPL_DIR = ROOT_DIR / "src" / "assets" / "templates"
BAD_CHARS = '<>:"/\\|?*'


class ConfigError(RuntimeError):
    """Config thiếu hoặc sai."""


@dataclass(frozen=True)
class SplitCfg:
    pdf: dict[str, Any]
    epub: dict[str, Any]


def getRoot() -> Path:
    return ROOT_DIR


def checkName(raw: Any, label: str) -> str:
    """Tên dùng làm thư mục hoặc hậu tố file phải hợp lệ trên Windows."""
    if not isinstance(raw, str) or not raw.strip():
        raise ConfigError(f"{label} phải là chuỗi không rỗng: {raw!r}")
    name = raw.strip()
    if name in {".", ".."} or any(c in BAD_CHARS for c in name):
        raise ConfigError(f"{label} chứa ký tự không hợp lệ: {name!r}")
    if name.endswith("."):
        raise ConfigError(f"{label} không được kết thúc bằng dấu chấm: {name!r}")
    return name


def partSuffix(key: Any) -> str:
    """Khóa chương -> hậu tố tên file: '01' -> '_01', '_01' giữ nguyên."""
    name = checkName(key, "Tên chương")
    return name if name.startswith("_") else f"_{name}"


def loadSplit(path: Path | None = None) -> SplitCfg:
    path = path or ROOT_DIR / "config" / "env_split.py"
    if not path.is_file():
        raise ConfigError(
            f"Không tìm thấy {path}. Sao chép từ config/env_split.example.py."
        )
    try:
        data = runpy.run_path(str(path))
    except Exception as exc:
        raise ConfigError(f"Lỗi khi đọc {path}: {exc}") from exc
    pdf = data.get("pdf_splits", {})
    epub = data.get("epub_splits", {})
    for name, val in (("pdf_splits", pdf), ("epub_splits", epub)):
        if not isinstance(val, dict):
            raise ConfigError(f"{name} trong {path.name} phải là dict.")
    return SplitCfg(pdf=pdf, epub=epub)


def loadEnv(path: Path | None = None) -> object:
    """Nạp config/env.py như một module (API key, model Gemini)."""
    path = path or ROOT_DIR / "config" / "env.py"
    if not path.is_file():
        raise ConfigError(f"Không tìm thấy {path}. Sao chép từ config/env.example.py.")
    spec = importlib.util.spec_from_file_location("readbook_env", path)
    if spec is None or spec.loader is None:
        raise ConfigError(f"Không thể nạp {path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise ConfigError(f"Lỗi khi nạp {path}: {exc}") from exc
    return module


def readPrompt(path: Path) -> str:
    """Đọc file prompt; thiếu file hoặc file rỗng thì báo lỗi."""
    path = path.expanduser().resolve()
    if not path.is_file():
        raise ConfigError(f"Không tìm thấy prompt: {path}")
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise ConfigError(f"Prompt rỗng: {path}")
    return text


_QUOTED = re.compile(r"""(['"])([A-Za-z]:[\\/][^'"]*)\1""")
_BARE = re.compile(r"""[A-Za-z]:[\\/][^\s'"()]*""")


def shortPaths(text: str) -> str:
    """Thông báo lỗi đưa lên web chỉ giữ tên file: 'C:\\…\\X_01.pptx' -> 'X_01.pptx' (không lộ thư mục của máy chủ)."""
    text = _QUOTED.sub(lambda m: m.group(1) + PureWindowsPath(m.group(2)).name + m.group(1), text)
    return _BARE.sub(lambda m: PureWindowsPath(m.group(0)).name, text)
