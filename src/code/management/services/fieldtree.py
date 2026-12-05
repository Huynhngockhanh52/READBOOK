"""The field tree in memory, for editing it in one go (services/fieldedit.py): apply the admin's operations in order,
check the result as a whole (at most 3 levels, names, siblings, where deleted books go), and write it as taxonomy.txt.
Nothing here touches the database or a file.

An operation is a dict: {"op": "add", "ref", "parent", "name", "index"?} | {"op": "rename", "id", "name"} |
{"op": "move", "id", "parent", "index"?} | {"op": "delete", "id", "to"?} | {"op": "style", "id", "group"?, "code"?,
"color"?}. "id" / "parent" / "to" are field ids, or the "ref" of a field added earlier in the same list."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.config import MAX_FIELD_DEPTH
from app.errors import InvalidInput

SEP = "/"
INDENT = "  "
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
CODE = re.compile(r"^[A-Z0-9]{1,8}$")
GROUP_LINE = re.compile(r"^\[.+\]$")                 # taxonomy.txt reads "[X]" as a group and "#…" as a comment
OPS = ("add", "rename", "move", "delete", "style")

Key = int | str


@dataclass
class Node:
    key: Key
    name: str
    parent: Key | None
    group: str | None = None
    kids: list[Key] = field(default_factory=list)


class Tree:
    """rows: (id, name, parent_id, grp) in tree order; books: {field id: {book id}}."""

    def __init__(self, rows, books: dict[int, set[int]]):
        self.nodes: dict[Key, Node] = {}
        self.roots: list[Key] = []
        for r in rows:
            self.nodes[r["id"]] = Node(r["id"], r["name"], r["parent_id"], r["grp"] if r["parent_id"] is None else None)
        for n in self.nodes.values():
            (self.nodes[n.parent].kids if n.parent is not None else self.roots).append(n.key)
        self.books = books
        self.old = {k: self.path(k) for k in self.nodes}           # path of every field before the edit
        self.gone: dict[Key, Key | None] = {}                       # deleted field → where its books go
        self.style: dict[Key, dict] = {}
        self.errors: list[str] = []

    # ---------- reading ----------
    def path(self, key: Key) -> str:
        parts, k = [], key
        while k is not None:
            parts.append(self.nodes[k].name)
            k = self.nodes[k].parent
        return SEP.join(reversed(parts))

    def depth(self, key: Key) -> int:
        d, k = 0, key
        while k is not None:
            d, k = d + 1, self.nodes[k].parent
        return d

    def height(self, key: Key) -> int:
        """Levels from this field down to its deepest sub-field (1 = no sub-field)."""
        return 1 + max((self.height(k) for k in self.nodes[key].kids), default=0)

    def subtree(self, key: Key) -> list[Key]:
        out = [key]
        for k in self.nodes[key].kids:
            out += self.subtree(k)
        return out

    def siblings(self, parent: Key | None) -> list[Key]:
        return self.roots if parent is None else self.nodes[parent].kids

    def alive(self, key: Key) -> bool:
        return key in self.nodes and key not in self.gone

    def order(self) -> list[Key]:
        """Every field still in the tree, parents before children, in tree order."""
        out = []
        for k in self.roots:
            out += self.subtree(k)
        return out

    # ---------- editing ----------
    def apply(self, ops: list[dict]) -> "Tree":
        for i, op in enumerate(ops, start=1):
            try:
                getattr(self, f"_{op['op']}")(op) if op.get("op") in OPS else self._unknown(op)
            except KeyError as e:
                self.errors.append(f"Thao tác {i}: thiếu {e}")
            except (TypeError, ValueError, AttributeError) as e:
                self.errors.append(f"Thao tác {i} không hợp lệ: {e}")
        self.check()
        if self.errors:
            raise InvalidInput("Chưa áp dụng được:\n- " + "\n- ".join(dict.fromkeys(self.errors)))
        return self

    def _unknown(self, op):
        self.errors.append(f"Thao tác không rõ: {op.get('op')}")

    def _need(self, key, what="Lĩnh vực") -> bool:
        if not self.alive(key):
            self.errors.append(f"{what} {key} không có (hoặc đã xoá trong lượt này)")
            return False
        return True

    def _place(self, key: Key, parent: Key | None, index: int | None):
        sibs = self.siblings(parent)
        sibs.insert(len(sibs) if index is None else max(0, min(int(index), len(sibs))), key)
        self.nodes[key].parent = parent

    def _add(self, op):
        ref, parent = op["ref"], op.get("parent")
        if not isinstance(ref, str) or ref in self.nodes:
            self.errors.append(f"Mã tạm '{ref}' của lĩnh vực mới không hợp lệ hoặc trùng")
            return
        if parent is not None and not self._need(parent, "Lĩnh vực cha"):
            return
        self.nodes[ref] = Node(ref, str(op["name"]).strip(), parent)
        self._place(ref, parent, op.get("index"))

    def _rename(self, op):
        if self._need(op["id"]):
            self.nodes[op["id"]].name = str(op["name"]).strip()

    def _move(self, op):
        key, parent = op["id"], op.get("parent")
        if not self._need(key) or (parent is not None and not self._need(parent, "Lĩnh vực cha")):
            return
        if parent is not None and parent in self.subtree(key):
            self.errors.append(f"Không chuyển '{self.nodes[key].name}' vào chính nó hoặc lĩnh vực con của nó")
            return
        self.siblings(self.nodes[key].parent).remove(key)
        self._place(key, parent, op.get("index"))

    def _delete(self, op):
        key = op["id"]
        if not self._need(key):
            return
        self.siblings(self.nodes[key].parent).remove(key)
        for k in self.subtree(key):
            self.gone[k] = None
        self.gone[key] = op.get("to")

    def _style(self, op):
        key = op["id"]
        if not self._need(key):
            return
        s = self.style.setdefault(key, {})
        for k in ("group", "code", "color"):
            if op.get(k) is not None:
                s[k] = str(op[k]).strip()

    # ---------- the result as a whole ----------
    def check(self) -> None:
        for key in self.order():
            n = self.nodes[key]
            if not n.name:
                self.errors.append(f"Tên lĩnh vực không được để trống (trong '{self.path(n.parent) if n.parent is not None else 'gốc'}')")
            if SEP in n.name:
                self.errors.append(f"Tên '{n.name}' không được chứa '{SEP}'")
            if n.name.startswith("#") or GROUP_LINE.match(n.name):
                self.errors.append(f"Tên '{n.name}' không được bắt đầu bằng '#' hay có dạng [Nhóm]")
            if self.depth(key) > MAX_FIELD_DEPTH:
                self.errors.append(f"'{self.path(key)}' sâu quá {MAX_FIELD_DEPTH} cấp")
        for parent in [None, *self.order()]:
            seen: dict[str, str] = {}
            for k in self.siblings(parent):
                low = self.nodes[k].name.lower()
                if low and low in seen:
                    self.errors.append(f"Hai lĩnh vực cùng tên '{self.nodes[k].name}' trong cùng một nhánh")
                seen[low] = self.nodes[k].name
        for key, to in self.gone.items():
            if to is None:
                if key in self.nodes and self.nodes[key].parent not in self.gone and self._booksUnder(key):
                    self.errors.append(f"'{self.old.get(key, key)}' có {len(self._booksUnder(key))} cuốn: chọn nơi chuyển sách trước khi xoá")
            elif not self.alive(to):
                self.errors.append(f"Nơi chuyển sách của '{self.old.get(key, key)}' không còn trong cây")
        for key, s in self.style.items():
            if self.alive(key) and self.nodes[key].parent is not None:
                self.errors.append(f"Nhóm, mã và màu chỉ đặt cho lĩnh vực gốc ('{self.path(key)}' là lĩnh vực con)")
            if "code" in s and not CODE.match(s["code"].upper()):
                self.errors.append(f"Mã '{s['code']}' chỉ gồm chữ và số, tối đa 8 ký tự")
            if "color" in s and not HEX.match(s["color"]):
                self.errors.append(f"Màu '{s['color']}' phải có dạng #rrggbb")

    def _booksUnder(self, key: Key) -> set[int]:
        out: set[int] = set()
        for k in self.gone:
            if k != key and self.gone[k] is not None:                  # deleted on its own, with its own target
                continue
            k2 = k
            while k2 is not None and k2 != key and k2 in self.nodes:      # k is key itself or below it
                k2 = self.nodes[k2].parent
            if k2 == key:
                out |= self.books.get(k, set())
        return out

    def target(self, key: Key) -> Key | None:
        """Where the books of a deleted field go: its own target, else the target of the deleted field above it."""
        k = key
        while k is not None and k in self.gone:
            if self.gone[k] is not None:
                return self.gone[k]
            k = self.nodes[k].parent
        return None

    def render(self, header: str = "") -> str:
        """taxonomy.txt: the header comments, then "[Group]" lines before the top fields whose group changes."""
        lines, group = [header.rstrip("\n")] if header.strip() else [], object()
        for root in self.roots:
            g = self.style.get(root, {}).get("group", self.nodes[root].group)
            if g and g != group:
                lines += (["", f"[{g}]"] if lines else [f"[{g}]"])
                group = g
            for k in self.subtree(root):
                lines.append(INDENT * (self.depth(k) - 1) + self.nodes[k].name)
        return "\n".join(lines) + "\n"
