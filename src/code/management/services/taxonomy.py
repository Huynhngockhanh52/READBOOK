"""Loading the field tree from data/taxonomy.txt (two spaces of indent per level).

A line "[Group name]" starts a group: the top-level fields after it are shown together in the tabs.
Groups are only a display label, not a fourth level."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from app.config import MAX_FIELD_DEPTH
from app.db import transaction
from app.errors import InvalidInput
from management.repositories import fields as fields_repo

INDENT = 2
GROUP = re.compile(r"^\[(.+)\]\s*$")


def parse(text: str) -> list[tuple[int, str]]:
    """[(depth, name)] in file order; raises InvalidInput on a bad line."""
    return [(depth, name) for depth, name, _ in parseTree(text)]


def parseTree(text: str) -> list[tuple[int, str, str | None]]:
    """[(depth, name, group)] in file order; group is the last "[...]" line above (None before any)."""
    out, depth_before, group = [], 0, None
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if GROUP.match(line):
            group, depth_before = GROUP.match(line).group(1).strip(), 0
            continue
        indent = len(line) - len(line.lstrip(" "))
        depth = indent // INDENT + 1
        name = line.strip()
        if indent % INDENT or depth > MAX_FIELD_DEPTH or depth > depth_before + 1:
            raise InvalidInput(f"taxonomy.txt dòng {number}: '{name}' thụt lề sai (tối đa {MAX_FIELD_DEPTH} cấp)")
        if fields_repo.SEP in name:
            raise InvalidInput(f"taxonomy.txt dòng {number}: tên lĩnh vực không được chứa '{fields_repo.SEP}'")
        out.append((depth, name, group))
        depth_before = depth
    return out


def seed(con: sqlite3.Connection, taxonomy_file: Path) -> int:
    """Add fields from the file that the database lacks, and keep order and groups in step with the file.
    Never deletes or renames a field (moving to a new tree is `retaxonomy`)."""
    if not taxonomy_file.exists():
        return 0
    with transaction(con):
        return seedTree(con, taxonomy_file.read_text(encoding="utf-8"))


def seedTree(con: sqlite3.Connection, text: str) -> int:
    """seed() without its own transaction, for callers that already hold one. Returns fields added."""
    added, stack = 0, []
    for order, (depth, name, group) in enumerate(parseTree(text)):
        stack = stack[: depth - 1]
        parent = stack[-1] if stack else None
        field_id = fields_repo.find_child(con, name, parent)
        if field_id is None:
            field_id = fields_repo.create(con, name, parent, sort=order)
            added += 1
        fields_repo.place(con, field_id, order, group if depth == 1 else None)
        stack.append(field_id)
    return added


def treePaths(text: str) -> list[str]:
    """Full paths ('A/B/C') of every field in a taxonomy text, in file order."""
    out, stack = [], []
    for depth, name, _ in parseTree(text):
        stack = stack[: depth - 1] + [name]
        out.append(fields_repo.SEP.join(stack))
    return out
