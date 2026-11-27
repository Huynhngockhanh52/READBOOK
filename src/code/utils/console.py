"""In ra màn hình: bật UTF-8 và định dạng thời gian."""

from __future__ import annotations

import sys


def setUtf8() -> None:
    """Cho phép in tiếng Việt trên console Windows."""
    for s in (sys.stdout, sys.stderr):
        fix = getattr(s, "reconfigure", None)
        if fix is not None:
            fix(encoding="utf-8", errors="replace")


def fmtTime(secs: float) -> str:
    """134 -> '2m14s', 3720 -> '1h02m'."""
    total = int(round(secs))
    mins, sec = divmod(total, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}h{mins:02d}m"
    if mins:
        return f"{mins}m{sec:02d}s"
    return f"{sec}s"


def fmtChars(num: int) -> str:
    """9800 -> '9.8k'."""
    if num < 1000:
        return str(num)
    return f"{num / 1000:.1f}k"
