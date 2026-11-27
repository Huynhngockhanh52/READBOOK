"""Template slide = <tên>.pptx (khung, sửa trong Master View) + <tên>.yaml (mô tả cho model),
đặt cùng nhau trong src/assets/templates/.

YAML có mục `layouts`: <tên layout> -> {purpose, use_when, fields: {<tên ô>: mô tả · sức chứa}}.
Các mục khác (rules...) chỉ để model đọc. Cả file được gửi kèm prompt ở bước 3.
Quy ước chung mọi template: slide mở đầu là layout COVER (ô COVER_KEYS: tên sách, tên
chương), từ đó code tự điền ô chân trang FOOT nên ô này không khai báo trong yaml.
Khi nạp, mọi tên layout và tên ô trong yaml phải có trong file .pptx.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml
from pptx import Presentation

from utils.config import TPL_DIR, ConfigError


COVER = "Background"
COVER_KEYS = ("TITLE", "TXT_CHAPTER")
FOOT = "TXT_FOOT"


@dataclass(frozen=True)
class Tpl:
    name: str
    pptx: Path
    layouts: dict[str, tuple[str, ...]]  # layout -> các ô model được điền
    text: str  # nội dung yaml, gửi cho model


def loadTpl(name: str) -> Tpl:
    base = TPL_DIR / name
    pptx, conf = Path(f"{base}.pptx"), Path(f"{base}.yaml")
    for p in (pptx, conf):
        if not p.is_file():
            raise ConfigError(f"Không tìm thấy {p}. Template cần cả {name}.pptx và {name}.yaml.")
    text = conf.read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{conf.name} sai cú pháp YAML: {exc}") from exc
    raw = data.get("layouts") if isinstance(data, dict) else None
    if not isinstance(raw, dict) or not raw:
        raise ConfigError(f"{conf.name} thiếu mục layouts.")
    layouts = {}
    for lay, spec in raw.items():
        fields = spec.get("fields") if isinstance(spec, dict) else None
        if not isinstance(fields, dict) or not fields:
            raise ConfigError(f"{conf.name}: layout {lay!r} thiếu mục fields.")
        layouts[str(lay)] = tuple(str(f) for f in fields)
    tpl = Tpl(name, pptx, layouts, text.strip())
    checkTpl(tpl)
    return tpl


def checkTpl(tpl: Tpl) -> None:
    """Tên layout, tên ô trong yaml phải có trong .pptx (bắt lỗi đổi tên trong Master View)."""
    prs = Presentation(str(tpl.pptx))
    have = {lay.name: {p.name for p in lay.placeholders} for lay in prs.slide_layouts}
    bad = []
    for lay, fields in tpl.layouts.items():
        if lay not in have:
            bad.append(f"thiếu layout {lay!r}")
            continue
        miss = [f for f in fields if f not in have[lay]]
        if miss:
            bad.append(f"layout {lay!r} thiếu ô {', '.join(miss)}")
    if bad:
        raise ConfigError(f"{tpl.pptx.name} không khớp {tpl.name}.yaml: {'; '.join(bad)}")
