"""Which terms get a study page (Terminology step 4): the most mentioned of some books, or a repeatable random draw
from one book; junk Index entries (symbols, numbers, generic words, vendors, cut-off sub-entries) are left out."""
from __future__ import annotations

import json
import random
import re
import sqlite3

JUNK = {"example", "examples", "implementing", "using", "defined", "overview", "introduction", "summary", "definition",
        "figure", "table", "chapter", "see", "also", "and", "the", "for", "with", "how", "what", "why", "use", "uses",
        "building", "creating", "working", "understanding", "best practices", "case study", "exercises", "questions"}
GENERIC = {"models", "model", "architecture", "ai", "images", "features", "limitations", "advantages", "disadvantages",
           "benefits", "challenges", "structure", "data", "capability", "capabilities", "framework", "frameworks", "design",
           "documentation", "functions", "templates", "loops", "metrics", "context", "prompts", "security", "deployment",
           "applications", "components", "concepts", "performance", "python", "code", "text", "systems", "tasks", "users"}
VENDORS = {"openai", "anthropic", "google", "microsoft", "aws", "amazon", "meta", "hugging face", "chatgpt", "claude",
           "gemini", "github", "nvidia"}
TAIL = re.compile(r"\s(of|and|or|by|for|to|in|on|with|from|as|at|vs\.?)$")     # an Index sub-entry cut off ("origins of")
BROKEN = re.compile("[" + chr(0x2010) + chr(0xAD) + r"-]\s+\w|,\s*[ivxlc]+$")   # a line-break hyphen left in, a roman page number
def isJunk(name: str) -> bool:
    """Mục Index không đáng viết thành bài: ký hiệu, số, từ chung chung, quá ngắn."""
    n = name.strip().lower()
    if len(n) < 2 or not re.search(r"[a-z]", n) or n in JUNK or n in GENERIC or n in VENDORS:
        return True
    if re.match(r"^[^a-z0-9]", n) or re.fullmatch(r"[\d\s.,–-]+", n):
        return True
    if TAIL.search(n) or BROKEN.search(n):
        return True
    return bool(re.match(r"^\w+ing$", n) and " " not in n and n not in {"tokenizing", "chunking", "prompting", "fine-tuning", "embedding", "reasoning", "planning", "routing", "caching", "streaming", "logging"})


def pickTop(con: sqlite3.Connection, stems: list[str] | None, n: int = 50) -> list[dict]:
    """Thuật ngữ gặp ở nhiều cuốn nhất (rồi nhiều lần nhất) trong các cuốn `stems` (None = mọi cuốn), bỏ mục rác."""
    where, args = "", []
    if stems is not None:
        where, args = "WHERE m.book IN (SELECT value FROM json_each(?))", [json.dumps(stems)]
    rows = con.execute("SELECT t.key, t.name, COUNT(DISTINCT m.book) AS books, COUNT(*) AS mentions FROM mentions m "
                       f"JOIN terms t ON t.key = m.key {where} GROUP BY t.key ORDER BY books DESC, mentions DESC, t.name", args)
    out, seen = [], set()
    for r in rows:
        base = re.sub(r"^ai\s+", "", r["name"].strip().lower())       # "AI agents" and "agents" are one card
        if isJunk(r["name"]) or base in seen:
            continue
        seen.add(base)
        out.append(dict(r))
        if len(out) >= n:
            break
    return out


def pickRandom(con: sqlite3.Connection, stems: list[str], n: int, seed: int, skip: set[str]) -> list[dict]:
    """n terms drawn at random (repeatable with `seed`) from those the books `stems` mention, leaving out junk and the
    keys in `skip` (terms that already have a page)."""
    rows = con.execute("SELECT t.key, t.name, COUNT(DISTINCT m2.book) AS books FROM terms t JOIN mentions m2 ON m2.key = t.key "
                       "WHERE t.key IN (SELECT key FROM mentions WHERE book IN (SELECT value FROM json_each(?))) "
                       "AND t.key IN (SELECT key FROM mentions WHERE parent IS NULL) "          # a main entry somewhere
                       "GROUP BY t.key ORDER BY t.key", [json.dumps(stems)]).fetchall()
    pool, seen = [], set()
    for r in rows:
        base = re.sub(r"^ai\s+", "", r["name"].strip().lower())
        if r["key"] in skip or isJunk(r["name"]) or base in seen:
            continue
        seen.add(base)
        pool.append(dict(r))
    return random.Random(seed).sample(pool, min(n, len(pool)))
