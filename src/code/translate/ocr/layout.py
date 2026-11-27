"""Xếp các khung chữ OCR của một trang thành dòng và đoạn theo thứ tự đọc."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Sequence


PARA_GAP = 0.6  # khoảng trống giữa 2 dòng > 0.6 chiều cao dòng -> đoạn mới
SHORT_END = 0.8  # dòng kết thúc trước 80% bề rộng cột -> hết đoạn


@dataclass(frozen=True)
class Box:
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    score: float

    @property
    def mid(self) -> float:
        return (self.y0 + self.y1) / 2


def toBox(points: Sequence[Sequence[float]], text: str, score: float) -> Box:
    """4 góc của khung (theo thứ tự bất kỳ) -> Box."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return Box(min(xs), min(ys), max(xs), max(ys), str(text).strip(), float(score))


def groupLines(boxes: list[Box]) -> list[list[Box]]:
    """Khung có tâm nằm trong chiều cao của dòng đang xét thì cùng dòng."""
    lines: list[list[Box]] = []
    for b in sorted(boxes, key=lambda b: (b.mid, b.x0)):
        if lines:
            last = lines[-1]
            if min(c.y0 for c in last) <= b.mid <= max(c.y1 for c in last):
                last.append(b)
                continue
        lines.append([b])
    return [sorted(n, key=lambda b: b.x0) for n in lines]


def colText(boxes: list[Box]) -> list[str]:
    """Các đoạn của một cột; đoạn mới khi cách xa dòng trên hoặc dòng trên ngắn."""
    lines = groupLines(boxes)
    if not lines:
        return []
    tall = median(max(b.y1 for b in n) - min(b.y0 for b in n) for n in lines)
    left = min(b.x0 for b in boxes)
    right = max(b.x1 for b in boxes)
    cut = left + SHORT_END * (right - left)
    paras: list[str] = []
    cur: list[str] = []
    prev: list[Box] = []
    for n in lines:
        if prev:
            gap = min(b.y0 for b in n) - max(b.y1 for b in prev)
            if gap > PARA_GAP * tall or max(b.x1 for b in prev) < cut:
                paras.append("\n".join(cur))
                cur = []
        cur.append(" ".join(b.text for b in n))
        prev = n
    paras.append("\n".join(cur))
    return paras


def pageText(boxes: list[Box], cols: int = 1, width: float = 0.0) -> str:
    """Text của một trang: hết cột trái rồi sang cột phải, đoạn cách nhau dòng trống."""
    boxes = [b for b in boxes if b.text]
    if not boxes:
        return ""
    col_w = (width or max(b.x1 for b in boxes)) / cols
    groups: list[list[Box]] = [[] for _ in range(cols)]
    for b in boxes:
        groups[min(int(b.x0 / col_w), cols - 1)].append(b)
    return "\n\n".join(p for g in groups for p in colText(g))
