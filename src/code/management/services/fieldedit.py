"""Editing the field tree from the app (Management › Phân loại › Cây lĩnh vực): POST /api/admin/fields/apply.

The operations are applied in memory first (services/fieldtree.py) and checked as a whole; with any problem nothing
is written. Then: back up (database, summaries, paths, taxonomy.txt, field_style.json); in one transaction change the
database and stage every file (taxonomy.txt, the field section of changed summaries, renamed path files,
field_style.json) as temp files (services/filestage.py) — a failure here rolls back and leaves the disk as it was;
after the commit the temp files take their places and a line per change goes to logs/fields-YYYY-MM.log.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from app.config import Settings
from app.db import transaction
from management.repositories import fields as fields_repo
from management.repositories import links as links_repo
from management.services import paths as paths_service
from management.services import summary, taxonomy
from management.services.fieldtree import Tree
from management.services.filestage import Stage, stageFile
from management.services.retaxonomy import LEGACY, backupAll, oldFields, swapFields

STYLE_FILE = "field_style.json"


def styleFile(settings: Settings) -> Path:
    return settings.data_dir / STYLE_FILE


def readStyles(settings: Settings) -> dict[str, dict]:
    """{top field name: {code, color}} chosen in the app (the web app falls back to its fixed table)."""
    try:
        return json.loads(styleFile(settings).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def loadTree(con: sqlite3.Connection) -> Tree:
    rows = con.execute("SELECT id, name, parent_id, grp FROM fields ORDER BY sort, id").fetchall()
    books: dict[int, set[int]] = {}
    for r in con.execute("SELECT book_id, field_id FROM book_fields"):
        books.setdefault(r["field_id"], set()).add(r["book_id"])
    return Tree(rows, books)


def apply(con: sqlite3.Connection, settings: Settings, ops: list[dict]) -> dict:
    tree = loadTree(con).apply(ops)                 # raises InvalidInput, nothing written
    before = oldFields(con)
    folder = backupAll(con, settings, tag="fields")
    text = tree.render(_header(settings))
    stage = Stage()
    try:
        with transaction(con):
            _writeTree(con, tree, text)
            stage.writes.append((stageFile(settings.taxonomy_file, text), settings.taxonomy_file))
            rewritten = _summaries(con, settings, before, oldFields(con), stage)
            moved = _pathFiles(con, settings, tree, stage)
            _styles(settings, tree, stage)
    except BaseException:
        stage.drop()
        raise
    problems = stage.finish()
    _log(settings, ops)
    out = {"backup": str(folder), "rewritten": rewritten, "paths": moved,
           "added": sum(isinstance(k, str) for k in tree.order()), "deleted": len(tree.gone)}
    if problems:
        out["partial"] = (f"Database đã đổi nhưng {len(problems)} file chưa ghi được ({problems[0]}). "
                          f"Đóng chương trình đang mở file rồi khôi phục từ bản sao lưu {folder} nếu cần.")
    return out


def _header(settings: Settings) -> str:
    """The comment lines at the top of taxonomy.txt (kept as they are)."""
    if not settings.taxonomy_file.exists():
        return ""
    out = []
    for line in settings.taxonomy_file.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("#"):
            break
        out.append(line)
    return "\n".join(out) + ("\n\n" if out else "")


def _writeTree(con: sqlite3.Connection, tree: Tree, text: str) -> None:
    alive = [k for k in tree.order() if isinstance(k, int)]
    gone = [k for k in tree.gone if isinstance(k, int)]
    # 1. temporary names first, so swapping two names (or re-adding a deleted one) never hits UNIQUE(parent_id, name)
    con.executemany("UPDATE fields SET name = ? WHERE id = ?", [(f"~{k}~", k) for k in alive + gone])
    # 2. new fields (parents before children), so an existing field can move into one of them
    ids: dict = {}
    for k in tree.order():
        if isinstance(k, str):
            parent = tree.nodes[k].parent
            ids[k] = con.execute("INSERT INTO fields (name, parent_id, depth, sort) VALUES (?, ?, ?, 0)",
                                 (tree.nodes[k].name, ids.get(parent, parent), tree.depth(k))).lastrowid
    to_id = lambda key: ids.get(key, key)
    # 3. final name, parent and depth of every field kept
    for k in alive:
        n = tree.nodes[k]
        con.execute("UPDATE fields SET name = ?, parent_id = ?, depth = ? WHERE id = ?", (n.name, to_id(n.parent), tree.depth(k), k))
    taxonomy.seedTree(con, text)                     # order and tab groups (every field exists by now)
    # 4. books of deleted fields go to the field chosen for each, then the deleted fields go (links with them)
    touched = {b for k in gone for b in tree.books.get(k, set())}
    for book_id in touched:
        cur = [r["field_id"] for r in con.execute("SELECT field_id FROM book_fields WHERE book_id = ? ORDER BY rowid", (book_id,))]
        new = [f if f not in tree.gone else to_id(tree.target(f)) for f in cur]
        auto = con.execute("SELECT fields_auto FROM books WHERE id = ?", (book_id,)).fetchone()[0]
        con.execute("DELETE FROM book_fields WHERE book_id = ?", (book_id,))
        con.executemany("INSERT INTO book_fields (book_id, field_id) VALUES (?, ?)", [(book_id, f) for f in dict.fromkeys(new) if f is not None])
        con.execute("UPDATE books SET fields_auto = ? WHERE id = ?", (auto, book_id))
    fields_repo.delete_ids(con, gone)


def _summaries(con: sqlite3.Connection, settings: Settings, before: dict, after: dict, stage: Stage) -> int:
    """Stage the new text of every summary file whose field paths changed (only its field section); meta_hash follows."""
    n = 0
    for book_id, paths in after.items():
        if paths == before.get(book_id):
            continue
        stem = con.execute("SELECT stem FROM books WHERE id = ?", (book_id,)).fetchone()["stem"]
        md = summary.mdPath(settings, stem)
        if not md.exists():
            continue
        text = swapFields(md.read_text(encoding="utf-8"), paths)
        stage.writes.append((stageFile(md, text), md))
        con.execute("UPDATE books SET meta_hash = ? WHERE id = ?", (summary.textHash(text), book_id))
        n += 1
    return n


def _pathFiles(con: sqlite3.Connection, settings: Settings, tree: Tree, stage: Stage) -> int:
    """Stage the path file of every branch whose path changed under its new name (and with the new path inside); a
    deleted branch's file goes to data/paths/_legacy/. Every file is read before any is replaced, so swapping two
    names never overwrites one with the other."""
    folder, moved = settings.data_dir / "paths", 0
    if not folder.is_dir():
        return 0
    by_old = {p.lower(): k for k, p in tree.old.items()}
    for file in sorted(folder.glob("*.md")):
        text = file.read_text(encoding="utf-8")
        meta, _ = summary.parseMd(text)
        key = by_old.get(meta.get("field", "").lower())
        if key is None:
            continue
        if not tree.alive(key):
            stage.moves.append((file, folder / LEGACY / file.name))
            moved += 1
            continue
        old, new = tree.old[key], tree.path(key)
        if old == new:
            continue
        body = text.replace(f"\nfield: {old}\n", f"\nfield: {new}\n", 1).replace(f"\n# {old}\n", f"\n# {new}\n", 1)
        target = paths_service.mdFile(settings, new)
        stage.writes.append((stageFile(target, body), target))
        stage.removes.append(file)
        links_repo.markBranch(con, key, meta.get("by", "claude"), summary.textHash(body))
        moved += 1
    return moved


def _styles(settings: Settings, tree: Tree, stage: Stage) -> None:
    styles = readStyles(settings)
    new: dict[str, dict] = {}
    for k in tree.roots:
        name = tree.nodes[k].name
        entry = dict(styles.get(tree.old.get(k, ""), styles.get(name, {})))
        s = tree.style.get(k, {})
        if "code" in s:
            entry["code"] = s["code"].upper()
        if "color" in s:
            entry["color"] = s["color"].lower()
        if entry:
            new[name] = entry
    if new != styles:
        stage.writes.append((stageFile(styleFile(settings), json.dumps(new, ensure_ascii=False, indent=2) + "\n"), styleFile(settings)))


def _log(settings: Settings, ops: list[dict]) -> None:
    now = datetime.now()
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    with (settings.logs_dir / f"fields-{now:%Y-%m}.log").open("a", encoding="utf-8") as f:
        for op in ops:
            f.write(f"{now:%Y-%m-%d %H:%M:%S} {json.dumps(op, ensure_ascii=False)}\n")
