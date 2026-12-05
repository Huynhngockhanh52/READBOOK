"""Moving the whole library to a new field tree in one go: `python -m app retaxonomy [--apply]`.

`taxonomy.seed()` only ever adds fields, so renaming or reshaping the tree needs this step:
- the new tree is data/taxonomy.txt;
- data/taxonomy_map.txt says where every old field goes ("Old/Path -> New/Path") and, for single books,
  their exact new fields ("@Stem -> New/Path; New/Path", main field first);
- books with a summary (or edited by hand) are moved with the map and their data/summaries/<stem>.md
  is rewritten (only the field section); books whose fields were guessed get guessed again;
- learning paths hang on branches, which change, so they are dropped. Path files the admin wrote by hand
  (by: ban) are kept in data/paths/_legacy/; the others stay only in the backup.

Without --apply nothing changes: the plan is printed and any problem is reported as an error.
"""
from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from app.config import MAX_FIELDS_PER_BOOK, Settings
from app.db import transaction
from app.errors import InvalidInput
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.services import classifier, summary, taxonomy

MAP_FILE = "taxonomy_map.txt"
LEGACY = "_legacy"
ARROW = " -> "


def readMap(text: str) -> tuple[dict[str, str], dict[str, list[str]]]:
    """({old path (lower case): new path}, {stem (lower case): [new paths]})."""
    fields, books = {}, {}
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ARROW not in line:
            raise InvalidInput(f"{MAP_FILE} dòng {number}: thiếu '{ARROW.strip()}'")
        left, _, right = line.partition(ARROW)
        if left.startswith("@"):
            books[left[1:].strip().lower()] = [p.strip() for p in right.split(";") if p.strip()]
        else:
            fields[left.strip().lower()] = right.strip()
    return fields, books


def oldFields(con: sqlite3.Connection) -> dict[int, list[str]]:
    """{book id: [field path, ...]} in the stored order (main field first)."""
    names = fields_repo.paths(con)
    out: dict[int, list[str]] = {}
    for row in con.execute("SELECT book_id, field_id FROM book_fields ORDER BY rowid"):
        out.setdefault(row["book_id"], []).append(names[row["field_id"]])
    return out


def pathFiles(settings: Settings) -> list[tuple[Path, str]]:
    """[(path file, who wrote it)] for data/paths/*.md."""
    folder = settings.data_dir / "paths"
    if not folder.is_dir():
        return []
    return [(f, summary.parseMd(f.read_text(encoding="utf-8"))[0].get("by", "claude")) for f in sorted(folder.glob("*.md"))]


def planMove(con: sqlite3.Connection, settings: Settings) -> dict:
    """What --apply would do. 'errors' lists everything that must be fixed in the map or the tree first."""
    tree_text = settings.taxonomy_file.read_text(encoding="utf-8")
    new_paths = taxonomy.treePaths(tree_text)
    canon = {p.lower(): p for p in new_paths}
    map_file = settings.data_dir / MAP_FILE
    field_map, book_map = readMap(map_file.read_text(encoding="utf-8")) if map_file.exists() else ({}, {})
    current = fields_repo.paths(con)
    old = oldFields(con)
    errors = [f"{MAP_FILE}: '{new}' không có trong taxonomy.txt"
              for new in sorted({*field_map.values(), *(p for ps in book_map.values() for p in ps)})
              if new.lower() not in canon]

    moved, reguess = [], []
    rows = con.execute("SELECT id, stem, title, origin, meta_by FROM books ORDER BY title").fetchall()
    for book in rows:
        before = old.get(book["id"], [])
        has_md = summary.mdPath(settings, book["stem"]).exists()
        if not (has_md or book["meta_by"] in ("claude", "ban")):
            if any(p.lower() not in canon for p in before) or not before:
                reguess.append({"id": book["id"], "title": book["title"],
                                "guess": classifier.guess(book["title"], book["origin"])})
            continue
        if book["stem"].lower() in book_map:
            after = book_map[book["stem"].lower()]
        else:
            after = []
            for p in before:
                if p.lower() in canon:
                    after.append(p)                       # already on the new tree (a re-run)
                elif p.lower() in field_map:
                    after.append(field_map[p.lower()])
                else:
                    errors.append(f"{book['stem']}: lĩnh vực cũ '{p}' chưa có trong {MAP_FILE}")
        after = list(dict.fromkeys(canon.get(p.lower(), p) for p in after))[:MAX_FIELDS_PER_BOOK]
        if not after:
            errors.append(f"{book['stem']}: không còn lĩnh vực nào sau khi chuyển")
        moved.append({"id": book["id"], "stem": book["stem"], "by": book["meta_by"], "md": has_md,
                      "before": before, "after": after})

    stems = {b["stem"].lower() for b in rows}
    errors += [f"{MAP_FILE}: không có cuốn '@{s}' trong thư viện" for s in sorted(book_map) if s not in stems]
    lowered = {p.lower() for p in current.values()}
    files = pathFiles(settings)
    return {
        "add": [p for p in new_paths if p.lower() not in lowered],
        "drop": sorted(fid for fid, p in current.items() if p.lower() not in canon),
        "drop_names": sorted(p for p in current.values() if p.lower() not in canon),
        "moved": moved,
        "reguess": reguess,
        "paths_drop": [f.name for f, by in files if by != "ban"],
        "paths_keep": [f.name for f, by in files if by == "ban"],
        "errors": errors,
    }


def swapFields(text: str, new_paths: list[str]) -> str:
    """The summary file with its field section replaced; every other line is kept as it was."""
    lines = text.splitlines()
    head = f"## {summary.H_FIELDS}"
    if head not in lines:
        return text
    start = lines.index(head) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    body = [f"- {p}" for p in new_paths] + [""]
    return "\n".join(lines[:start] + body + lines[end:]) + ("\n" if text.endswith("\n") else "")


def backupAll(con: sqlite3.Connection, settings: Settings, tag: str = "retaxonomy") -> Path:
    """Database (SQLite backup API, safe while the app runs), summaries, paths, both taxonomy files and the field styles."""
    base = settings.data_dir / "backup" / f"{datetime.now():%Y-%m-%d_%H%M%S}_{tag}"
    folder, n = base, 1
    while folder.exists():                          # two backups in the same second
        n += 1
        folder = base.with_name(f"{base.name}_{n}")
    folder.mkdir(parents=True)
    target = sqlite3.connect(folder / settings.db_path.name)
    try:
        con.backup(target)
    finally:
        target.close()
    for name in ("summaries", "paths"):
        if (settings.data_dir / name).is_dir():
            shutil.copytree(settings.data_dir / name, folder / name)
    for name in ("taxonomy.txt", MAP_FILE, "field_style.json"):
        if (settings.data_dir / name).exists():
            shutil.copy2(settings.data_dir / name, folder / name)
    return folder


def applyMove(con: sqlite3.Connection, settings: Settings, log=lambda _: None) -> dict:
    """Do the move planned by planMove(). Refuses to start while the plan has errors."""
    plan = planMove(con, settings)
    if plan["errors"]:
        raise InvalidInput("Chưa chuyển được:\n- " + "\n- ".join(plan["errors"]))
    folder = backupAll(con, settings)
    log(f"Đã sao lưu vào {folder}")

    rewrites: dict[Path, str] = {}
    with transaction(con):
        added = taxonomy.seedTree(con, settings.taxonomy_file.read_text(encoding="utf-8"))
        ids = fields_repo.id_by_path(con)
        for book in plan["moved"]:
            books_repo.set_fields(con, book["id"], [ids[p.lower()] for p in book["after"]], auto=False)
        for book in plan["reguess"]:
            con.execute("DELETE FROM book_fields WHERE book_id = ?", (book["id"],))
        con.execute("DELETE FROM book_links")
        con.execute("DELETE FROM path_branches")
        fields_repo.delete_ids(con, plan["drop"])
        guessed = classifier.guessMissing(con)
        for book in plan["moved"]:
            md = summary.mdPath(settings, book["stem"])
            if book["md"]:
                text = swapFields(md.read_text(encoding="utf-8"), book["after"])
                rewrites[md] = text
                con.execute("UPDATE books SET meta_hash = ? WHERE id = ?", (summary.textHash(text), book["id"]))

    for md, text in rewrites.items():
        md.write_text(text, encoding="utf-8", newline="\n")
    legacy = settings.data_dir / "paths" / LEGACY
    for file, by in pathFiles(settings):
        if by == "ban":
            legacy.mkdir(exist_ok=True)
            shutil.move(str(file), legacy / file.name)
        else:
            file.unlink()
    return {**plan, "backup": str(folder), "added": added, "guessed": guessed, "rewritten": len(rewrites)}
