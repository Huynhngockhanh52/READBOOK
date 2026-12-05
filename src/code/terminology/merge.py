"""Bước 2 — gộp: mọi index/<stem>.json + mọi sổ tay + merges.json → terminology.db (không AI).

Nhóm: các tên có chung một dạng (aliasForms: số ít của từ cuối, acronym trong ngoặc) là một thuật ngữ; merges.json
thêm cặp "gop" (bí danh → đích) và chặn cặp "khong_gop". Key của nhóm: key của mục sổ tay nếu nhóm có tên anh/chị đã
ghi; không thì termKey của tên dài nhất (bỏ acronym trong ngoặc, giữ chữ như sách viết).

Dựng lại toàn bộ phần Index của DB trong một transaction: mentions(source='index'), links, aliases và các terms chỉ
có trong Index. Dòng của sổ tay (bước sync) và tên anh/chị đặt thì giữ nguyên.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from terminology.changelog import logChange
from terminology.db import openDb
from terminology.keys import PAREN, acronymPair, aliasForms, normKey, termKey
from terminology.paths import TermPaths, writeAtomic
from terminology.sync import syncNotes

CO_MIN = 2                                         # a "co" link needs the pair on one page in >= 2 books
CO_TOP = 6                                         # keep the strongest 6 "co" links of each term


def readMerges(paths: TermPaths) -> dict:
    try:
        data = json.loads(paths.merges.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    # chi_so_tay: the list holds only the notebooks' terms; the Index then only adds the pages where they appear
    return {"gop": dict(data.get("gop") or {}), "khong_gop": list(data.get("khong_gop") or []), "chi_so_tay": bool(data.get("chi_so_tay"))}


def writeMerges(paths: TermPaths, data: dict) -> None:
    writeAtomic(paths.merges, json.dumps(data, ensure_ascii=False, indent=1))


def saveMerge(paths: TermPaths, alias: str, target: str) -> None:
    """Gộp: `alias` là tên gọi khác của `target`."""
    data = readMerges(paths)
    a, b = normKey(alias), normKey(target)
    data["gop"][a] = b
    data["khong_gop"] = [x for x in data["khong_gop"] if set(x.split("|", 1)) != {a, b}]
    writeMerges(paths, data)
    logChange(paths, "merge", f"{alias} → {target}", "GỘP")


def saveSplit(paths: TermPaths, first: str, second: str) -> None:
    """Không gộp: hai tên này là hai thuật ngữ khác nhau, kể cả khi app tự thấy giống."""
    data = readMerges(paths)
    a, b = normKey(first), normKey(second)
    if not any(set(x.split("|", 1)) == {a, b} for x in data["khong_gop"]):
        data["khong_gop"].append(f"{a}|{b}")
    data["gop"] = {k: v for k, v in data["gop"].items() if {k, v} != {a, b}}
    writeMerges(paths, data)
    logChange(paths, "merge", f"{first} | {second}", "KHÔNG GỘP")


class Groups:
    """Union-find over normKeys; a pair in `forbid` never ends up in one group."""

    def __init__(self, forbid: list[tuple[str, str]]) -> None:
        self.up: dict[str, str] = {}
        self.members: dict[str, set[str]] = {}
        self.forbid = forbid

    def add(self, x: str) -> None:
        if x not in self.up:
            self.up[x] = x
            self.members[x] = {x}

    def find(self, x: str) -> str:
        while self.up[x] != x:
            self.up[x] = self.up[self.up[x]]
            x = self.up[x]
        return x

    def union(self, x: str, y: str) -> None:
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return
        mx, my = self.members[rx], self.members[ry]
        for a, b in self.forbid:
            if (a in mx and b in my) or (b in mx and a in my):
                return
        if len(mx) < len(my):
            rx, ry, mx, my = ry, rx, my, mx
        self.up[ry] = rx
        mx |= my
        del self.members[ry]

    def addName(self, name: str) -> None:
        forms = aliasForms(name)
        for f in forms:
            self.add(f)
        for f in forms[1:]:
            self.union(forms[0], f)


def cleanName(name: str) -> str:
    """Tên dùng làm key: bỏ acronym trong ngoặc khi nó đúng là chữ viết tắt của phần còn lại
    ('large language models (LLMs)' -> 'large language models'); 'Lambda (AWS)' giữ nguyên."""
    m = PAREN.match(name.strip())
    side = acronymPair(m["out"], m["inn"]) if m else None
    if side == "inn":
        return m["out"].strip()
    if side == "out":
        return m["inn"].strip()
    return name.strip()


def readIndexes(paths: TermPaths) -> dict[str, list[dict]]:
    books = {}
    for f in sorted(paths.index.glob("*.json")):
        try:
            books[f.stem] = json.loads(f.read_text(encoding="utf-8")).get("entries") or []
        except (OSError, ValueError):
            continue
    return books


def coLinks(rows: set[tuple]) -> list[tuple[str, str, int]]:
    """Cặp thuật ngữ cùng một trang ở >= CO_MIN cuốn; mỗi thuật ngữ giữ tối đa CO_TOP liên kết (tính ở cả hai đầu)."""
    pages: dict = defaultdict(set)                    # (book, page) -> keys, one pass over the rows
    for k, book, _c, label, pdf, _p in rows:
        if pdf is not None or label is not None:
            pages[(book, pdf if pdf is not None else ("L", label))].add(k)
    per_book: dict[str, set] = defaultdict(set)
    for (book, _page), keys in pages.items():
        ks = sorted(keys)
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                per_book[book].add((ks[i], ks[j]))
    pair_books: Counter = Counter()
    for pairs in per_book.values():
        pair_books.update(pairs)
    strong = sorted(((w, a, b) for (a, b), w in pair_books.items() if w >= CO_MIN), key=lambda t: (-t[0], t[1], t[2]))
    rank: Counter = Counter()
    out = []
    for w, a, b in strong:
        if rank[a] < CO_TOP and rank[b] < CO_TOP:
            out.append((a, b, w))
            rank[a] += 1
            rank[b] += 1
    return out


def mergeAll(paths: TermPaths) -> dict:
    paths.make()
    con = openDb(paths.db_file)
    try:
        syncNotes(paths, con)
        rules = readMerges(paths)
        forbid = [tuple(x.split("|", 1)) for x in rules["khong_gop"] if "|" in x]
        books = readIndexes(paths)
        notes = [(r["name"], r["key"]) for r in con.execute(
            "SELECT DISTINCT t.name, t.key FROM terms t JOIN mentions m ON m.key = t.key AND m.source = 'note' ORDER BY t.key")]
        note_of = {normKey(n): k for n, k in notes}
        note_name = {k: n for n, k in notes}
        targets = set(rules["gop"].values())          # "Gộp X → Y": Y names the group
        gop_from = set(rules["gop"])

        uf = Groups(forbid)
        surfaces: Counter = Counter()
        for entries in books.values():
            for e in entries:
                surfaces[e["name"]] += 1
        for name in surfaces:
            uf.addName(name)
        for name, _ in notes:
            uf.addName(name)
        for alias, target in rules["gop"].items():
            uf.add(alias)
            uf.add(target)
            uf.union(alias, target)

        shown: dict[str, str] = {}                    # normKey -> how a book / notebook writes it (most common wins)
        for name, _n in sorted(surfaces.items(), key=lambda t: t[1]):
            shown[normKey(name)] = name
        for name, _k in notes:
            shown[normKey(name)] = name
        by_root: dict[str, list[str]] = defaultdict(list)
        for name in surfaces:
            by_root[uf.find(normKey(name))].append(name)
        group_key: dict[str, str] = {}
        canon: dict[str, str] = {}                    # root -> normKey of the name the key was made from
        names: dict[str, str] = {}
        for root, mem in uf.members.items():
            aimed = sorted(m for m in mem if m in targets)
            held = sorted(note_of[m] for m in mem if m in note_of)
            if rules["chi_so_tay"] and not held:          # Index-only group: not a term of the list
                continue
            if aimed and aimed[0] in note_of:
                key = note_of[aimed[0]]
                group_key[root], canon[root], names[key] = key, aimed[0], note_name[key]
            elif aimed and aimed[0] in shown:
                key = termKey(cleanName(shown[aimed[0]]))
                group_key[root], canon[root], names[key] = key, aimed[0], shown[aimed[0]]
            elif held:
                key = held[0]
                group_key[root], canon[root], names[key] = key, normKey(note_name[key]), note_name[key]
            else:
                surf = by_root.get(root)
                if not surf:
                    continue
                best = min(surf, key=lambda s: (-len(normKey(cleanName(s))), normKey(cleanName(s))))
                key = termKey(cleanName(best))
                group_key[root], canon[root] = key, normKey(cleanName(best))
                names[key] = max(surf, key=lambda s: (surfaces[s], len(s), s))

        memo: dict[str, str | None] = {}

        def keyOf(name: str) -> str | None:
            if name not in memo:
                memo[name] = None
                for f in [normKey(name), *aliasForms(name)]:
                    if f in uf.up:
                        memo[name] = group_key.get(uf.find(f))
                        break
            return memo[name]

        rows, see, mains = set(), set(), set()
        for book, entries in books.items():
            for e in entries:
                k = keyOf(e["name"])
                if not k:
                    continue
                parent = keyOf(e["parent"]) if e.get("parent") else None
                rows.add((k, book, e.get("chapter") or "", e.get("page_label"), e.get("page_pdf"), parent))
                if not e.get("parent"):
                    mains.add(k)
                for t in e.get("see") or []:
                    tk = keyOf(t)
                    if tk and tk != k:
                        see.add((k, tk))
        subs = {(r[5], r[0]) for r in rows if r[5] and r[0] in mains and r[5] != r[0]}
        co = coLinks(rows)

        alias_rows = []
        moved = []                                    # (group key, notebook key) for notebook terms gộp elsewhere
        for root, mem in uf.members.items():
            key = group_key.get(root)
            if key is None:
                continue
            for m in sorted(mem):
                if m == canon[root] or (m not in shown and m not in gop_from) or shown.get(m) == names.get(key):
                    continue
                alias_rows.append((m, key, shown.get(m, m)))
            moved += [(key, note_of[m]) for m in mem if m in note_of and note_of[m] != key]

        with con:
            con.execute("DELETE FROM mentions WHERE source = 'index'")
            con.execute("DELETE FROM links")
            con.execute("DELETE FROM aliases")
            for key, old in moved:
                con.execute("UPDATE mentions SET key = ? WHERE key = ? AND source = 'note'", (key, old))
            con.execute("DELETE FROM terms WHERE key NOT IN (SELECT key FROM mentions WHERE source = 'note')")
            con.executemany("INSERT OR IGNORE INTO terms (key, name) VALUES (?, ?)", sorted(names.items()))
            for key, _old in moved:
                con.execute("UPDATE terms SET name = ? WHERE key = ?", (names[key], key))
            con.executemany("INSERT INTO mentions (key, book, chapter, page, pdf, source, parent) "
                            "VALUES (?, ?, ?, ?, ?, 'index', ?)", sorted(rows, key=lambda r: tuple(str(x) for x in r)))
            con.executemany("INSERT OR IGNORE INTO links (a, b, type, weight) VALUES (?, ?, 'see', 1)", sorted(see))
            con.executemany("INSERT OR IGNORE INTO links (a, b, type, weight) VALUES (?, ?, 'sub', 1)", sorted(subs))
            con.executemany("INSERT OR IGNORE INTO links (a, b, type, weight) VALUES (?, ?, 'co', ?)", co)
            con.executemany("INSERT OR IGNORE INTO aliases (alias, key, name) VALUES (?, ?, ?)", alias_rows)
        return {"terms": con.execute("SELECT COUNT(*) FROM terms").fetchone()[0], "mentions": len(rows),
                "links": con.execute("SELECT COUNT(*) FROM links").fetchone()[0], "books": len(books)}
    finally:
        con.close()
