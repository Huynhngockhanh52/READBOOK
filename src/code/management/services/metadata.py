"""Import and export of book metadata (fields, tags, summaries) as JSON files in data/meta.

File format:
{
  "version": 1,
  "books": [
    {"stem": "Practical Binary Analysis (2018)",
     "fields": ["Malware & Reverse Engineering/Reverse Engineering/Binary Analysis"],
     "tags": ["ELF", "Reverse engineering"],
     "summary": "...", "learn": "..."}
  ]
}
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass, field
from pathlib import Path

from app.config import LEVELS, MARKS, MAX_FIELDS_PER_BOOK, STATUSES
from app.db import transaction
from app.errors import InvalidInput
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo

FORMAT_VERSION = 1


@dataclass
class ImportReport:
    updated: int = 0
    skipped_edited: list[str] = field(default_factory=list)   # you edited these in the app; kept as they are
    unknown_books: list[str] = field(default_factory=list)
    unknown_fields: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)


def import_file(con: sqlite3.Connection, path: Path, overwrite_edited: bool = False) -> ImportReport:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != FORMAT_VERSION:
        raise InvalidInput(f"{path.name}: cần 'version': {FORMAT_VERSION}")
    report = ImportReport()
    ids = fields_repo.id_by_path(con)
    with transaction(con):
        for entry in data.get("books", []):
            stem = entry["stem"]
            book = books_repo.find_by_stem(con, stem)
            if book is None:
                report.unknown_books.append(stem)
                continue
            # present only in backups made by export_all: reading progress is always restored
            progress = {}
            if entry.get("status") in STATUSES:
                progress["status"] = entry["status"]
            if "note" in entry:
                progress["note"] = entry["note"]
            if isinstance(entry.get("marks"), list):
                books_repo.set_marks(con, book["id"], [m for m in entry["marks"] if m in MARKS])
            if "reviewed" in entry:
                progress["reviewed"] = int(bool(entry["reviewed"]))
            if (book["meta_by"] == "ban" or book["reviewed"]) and not overwrite_edited:
                # the content you wrote in the app wins; only the reading progress comes from the file
                if progress:
                    books_repo.update(con, book["id"], **progress)
                report.skipped_edited.append(stem)
                continue
            field_ids = []
            for p in entry.get("fields", []):
                if p.lower() in ids:
                    field_ids.append(ids[p.lower()])
                else:
                    report.unknown_fields.append(f"{stem}: {p}")
            if len(field_ids) > MAX_FIELDS_PER_BOOK:
                raise InvalidInput(f"{stem}: quá {MAX_FIELDS_PER_BOOK} lĩnh vực")
            if field_ids:
                books_repo.set_fields(con, book["id"], field_ids, auto=bool(entry.get("fields_auto", False)))
            if "tags" in entry:
                books_repo.set_tags(con, book["id"], entry["tags"])
            values = {"summary": entry.get("summary"), "learn": entry.get("learn"),
                      "meta_by": entry.get("meta_by") or "claude", **progress}
            if entry.get("level") in LEVELS:
                values["level"] = entry["level"]
            books_repo.update(con, book["id"], **values)
            report.updated += 1
    return report


def export_all(con: sqlite3.Connection, path: Path) -> int:
    """Write everything you would lose with library.db to one JSON file; import_file restores it."""
    paths = fields_repo.paths(con)
    books = books_repo.list_for_api(con)
    out = {"version": FORMAT_VERSION, "books": [{
        "stem": b["stem"],
        "fields": [paths[f] for f in b["field_ids"]],
        "fields_auto": b["fields_auto"],
        "tags": b["tags"],
        "summary": b["summary"],
        "learn": b["learn"],
        "meta_by": b["meta_by"],
        "level": b["level"],
        "status": b["status"],
        "note": b["note"],
        "marks": b["marks"],
        "reviewed": b["reviewed"],
    } for b in books]}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(books)
