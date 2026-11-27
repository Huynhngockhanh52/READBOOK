"""Reading title, year and the user's marker out of a file name like 'Title (2024) (chưa xong).pdf'."""
from __future__ import annotations

import re
from dataclasses import dataclass

_NAME = re.compile(r"^(?P<title>.*?)\s\((?P<year>(?:19|20)\d\d)\)(?P<marker>.*)$")
_MARKERS = {
    "_non": "non",
    "_paper": "paper",
    "_thamkhao": "tham khảo",
    "(chưa xong)": "chưa xong",
    "meap": "MEAP",
}


@dataclass(frozen=True)
class ParsedName:
    title: str
    year: int | None
    marker: str | None


def parse_stem(stem: str) -> ParsedName:
    match = _NAME.match(stem.strip())
    if not match:
        return ParsedName(stem.strip(), None, None)
    raw = match["marker"].strip()
    marker = _MARKERS.get(raw.lower(), raw.strip("_() ")) or None
    return ParsedName(match["title"].strip(), int(match["year"]), marker)
