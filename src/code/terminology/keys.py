"""Key của một thuật ngữ: sha1 của tên đã chuẩn hoá (NFC, chữ thường, bỏ khoảng trắng và dấu '-'), lấy 10 ký tự.

Cùng chữ thì cùng key, dù chữ đến từ sổ tay hay từ Index, ở cuốn nào. `aliasForms` cho các dạng khác của một tên
(số ít của từ cuối, acronym trong ngoặc) để bước gộp nhận ra "LLMs" = "large language models (LLMs)".
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

PAREN = re.compile(r"^(?P<out>.*?)\s*\((?P<inn>[^()]+)\)\s*$")


def normKey(name: str) -> str:
    text = unicodedata.normalize("NFC", name).lower()
    return re.sub(r"[\s\-]+", "", text)


def termKey(name: str) -> str:
    return hashlib.sha1(normKey(name).encode("utf-8")).hexdigest()[:10]


def singular(name: str) -> str:
    """Số ít đơn giản của từ cuối: ies -> y; bỏ 's' cuối trừ ss/us/is/ics và từ ≤ 3 ký tự."""
    head, _, last = name.rstrip().rpartition(" ")
    low = last.lower()
    if low.endswith("ies") and len(last) > 4:
        last = last[:-3] + ("Y" if last[-3].isupper() else "y")
    elif low.endswith("s") and not low.endswith(("ss", "us", "is", "ics")) and len(last) > 3:
        last = last[:-1]
    return f"{head} {last}" if head else last


def isAcronym(text: str) -> bool:
    word = text.strip()
    if word.endswith("s"):
        word = word[:-1]
    letters = [c for c in word if c.isalpha()]
    if not 2 <= len(word) <= 8 or not letters or " " in word:
        return False
    return sum(c.isupper() for c in letters) / len(letters) >= 0.6


STOP = {"of", "and", "for", "the", "to", "in", "a", "an", "on", "with"}


def initials(text: str) -> set[str]:
    """Các cách đọc chữ cái đầu của một cụm: tách theo dấu cách, theo cả dấu '-', và bỏ từ nối (of, and…)."""
    words = text.lower().split()
    parts = re.split(r"[\s\-]+", text.lower())
    return {"".join(w[0] for w in ws if w and w[0].isalnum()) for ws in (words, parts, [w for w in words if w not in STOP])}


def spells(short: str, long: str) -> bool:
    letters = "".join(c for c in short.lower() if c.isalnum())
    return bool(letters) and (letters in initials(long) or letters.rstrip("s") in initials(long))


def acronymPair(out: str, inn: str) -> str | None:
    """'large language models (LLMs)' -> 'inn' (the bracket is the acronym of the words); 'MCP (Model Context Protocol)'
    -> 'out'; 'Lambda (AWS)' -> None (a qualifier, not the same term)."""
    if isAcronym(inn) and not isAcronym(out) and spells(inn, out):
        return "inn"
    if isAcronym(out) and not isAcronym(inn) and spells(out, inn):
        return "out"
    return None


def aliasForms(name: str) -> list[str]:
    """normKey của tên, rồi các dạng có thể là cùng thuật ngữ (không trùng lặp, giữ thứ tự)."""
    forms = [normKey(name), normKey(singular(name))]
    m = PAREN.match(name.strip())
    if m and acronymPair(m["out"], m["inn"]):
        for part in (m["out"], m["inn"]):
            forms += [normKey(part), normKey(singular(part))]
    seen: list[str] = []
    for f in forms:
        if f and f not in seen:
            seen.append(f)
    return seen
