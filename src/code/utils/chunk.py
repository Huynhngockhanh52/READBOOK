"""Chia văn bản thành khối và phiên dịch.

File text (bước 2) gồm các khối ngăn bởi một dòng '=========='.
Bước 3 gom các khối thành phiên, mỗi phiên không vượt giới hạn ký tự.
"""

from __future__ import annotations

import re


SEP = "=========="
SEP_RE = re.compile(r"(?m)^\s*={10,}\s*$")
PARA_RE = re.compile(r"(?:\r?\n)[ \t]*(?:\r?\n)+")
HEAD_RE = re.compile(r"^#{1,6}\s+\S")
JOIN_SEP = f"\n\n{SEP}\n\n"


def splitBlocks(text: str) -> list[str]:
    return [p.strip() for p in SEP_RE.split(text) if p.strip()]


def makeText(chunks: list[str]) -> str:
    """Nội dung file text: các khối + dòng ngăn, kết thúc bằng một newline."""
    text = JOIN_SEP.join(chunks)
    return f"{text.rstrip()}\n" if text.strip() else ""


def getParas(text: str) -> list[str]:
    """Tách đoạn theo dòng trống, bỏ các dòng ngăn cũ."""
    clean = SEP_RE.sub("\n\n", text)
    return [p.strip() for p in PARA_RE.split(clean) if p.strip()]


def packBlocks(
    blocks: list[str], limit: int, carry: bool = False, sep: str = "\n\n"
) -> tuple[list[str], int]:
    """Gom các đoạn liền nhau thành khối <= limit ký tự (nối bằng sep).

    Đoạn dài hơn limit đứng riêng một khối. carry=True: heading đứng cuối
    khối được chuyển sang khối sau, để heading luôn đi cùng nội dung của nó.
    Trả về (danh sách khối, số đoạn dài hơn limit).
    """
    chunks: list[str] = []
    cur: list[str] = []
    size = 0  # len(sep.join(cur))
    gap = len(sep)
    over = 0
    for b in blocks:
        if len(b) > limit:
            over += 1
        if cur and size + gap + len(b) > limit:
            heads: list[str] = []
            while carry and cur and HEAD_RE.match(cur[-1]):
                heads.insert(0, cur.pop())
            if cur:
                chunks.append(sep.join(cur))
            cur = heads
            size = len(sep.join(cur))
            if cur and size + gap + len(b) > limit:
                chunks.append(sep.join(cur))
                cur, size = [], 0
        size += len(b) + (gap if cur else 0)
        cur.append(b)
    if cur:
        chunks.append(sep.join(cur))
    return chunks, over


def splitMd(text: str, limit: int) -> list[str]:
    """Markdown <= limit giữ nguyên; dài hơn thì gom đoạn thành phần <= limit,
    heading luôn đi cùng nội dung của nó."""
    if len(text) <= limit:
        return [text]
    return packBlocks(getParas(text), limit, carry=True)[0]


def planSess(text: str, limit: int) -> list[str]:
    """Gom các khối của file text thành phiên dịch <= limit ký tự."""
    if limit <= 0:
        raise ValueError("limit phải > 0")
    return packBlocks(splitBlocks(text), limit, sep=JOIN_SEP)[0]
