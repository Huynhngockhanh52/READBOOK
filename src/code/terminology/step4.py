"""Terminology step 4 for terminology/run.py: which terms (--keys, --random N of --books, or --top N of --field), the
book files for excerpts and figures, then the pages written in parallel batches — each batch one model session, like
translation (prompt src/instructions/term_page.md once, then term_page_next.md per term; write.writeTerms)."""
from __future__ import annotations

import argparse
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from terminology.db import openDb
from terminology.paths import TermPaths
from terminology.pick import pickRandom, pickTop
from terminology.scope import bookFile, booksOf
from terminology.write import writeTerms
from utils.llm import QuotaError, makeBackend
from utils.steps import EXIT_ERR, EXIT_OK, EXIT_QUOTA

INSTR = Path(__file__).resolve().parents[2] / "instructions"
PROMPT, FOLLOW = INSTR / "term_page.md", INSTR / "term_page_next.md"


def chooseKeys(paths: TermPaths, args: argparse.Namespace, prefer: list[str]) -> list[str]:
    with openDb(paths.db_file) as con:
        if args.keys:
            return [k for k in args.keys.split("|") if k.strip()]
        if args.random:
            stems = prefer or [b["stem"] for b in booksOf(args.library, args.field)]
            have = set() if args.redo else {f.stem for f in paths.terms.glob("*.md")}
            return [t["key"] for t in pickRandom(con, stems, args.random, args.seed, have)]
        stems = [b["stem"] for b in booksOf(args.library, args.field)] if args.field is not None else None
        return [t["key"] for t in pickTop(con, stems, args.top or 50)]


def bookFiles(paths: TermPaths, args: argparse.Namespace, keys: list[str]) -> dict[str, dict]:
    """{stem: {title, path}} of the books that mention the keys (only those are looked for on disk)."""
    with openDb(paths.db_file) as con:
        marks = ",".join("?" * len(keys)) or "''"
        want = {r[0] for r in con.execute(f"SELECT DISTINCT book FROM mentions WHERE key IN ({marks})", keys)}
    return {b["stem"]: {"title": b["title"], "path": bookFile(args.sources, b["files"])} for b in booksOf(args.library, None) if b["stem"] in want}


def runStep4(paths: TermPaths, args: argparse.Namespace, say: Callable[[str], None]) -> int:
    prefer = [s for s in args.books.split("|") if s.strip()]
    keys = chooseKeys(paths, args, prefer)
    books = bookFiles(paths, args, keys)
    prompt, follow = PROMPT.read_text(encoding="utf-8"), FOLLOW.read_text(encoding="utf-8")
    jobs = max(1, min(args.jobs, len(keys) or 1))
    say(f"[VIẾT] {len(keys)} thuật ngữ · model {args.model} · {jobs} hội thoại song song · {len(books)} cuốn có đoạn trích")
    halt, quota = threading.Event(), []

    def batch(part: list[str]) -> dict:
        session = makeBackend(args.model, prompt, follow=follow, timeout=900)
        try:
            return writeTerms(paths, part, session, books, who=args.model.replace("non-", ""), scope=args.scope_name,
                              say=say, stop=halt.is_set, prefer=prefer, redo=args.redo)
        except QuotaError as exc:
            halt.set()
            quota.append(str(exc))
            return {"written": 0, "skipped": 0, "failed": []}

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        reps = list(pool.map(batch, [keys[i::jobs] for i in range(jobs)]))
    failed = [n for r in reps for n in r["failed"]]
    say(f"[VIẾT] xong {sum(r['written'] for r in reps)} · bỏ qua {sum(r['skipped'] for r in reps)} (đã có) · lỗi {len(failed)}"
        + (f": {', '.join(failed)}" if failed else ""))
    if quota:
        say(f"[DỪNG] hết quota: {quota[0]}. Chạy lại lệnh khi quota hồi: trang đã viết được bỏ qua.")
        return EXIT_QUOTA
    return EXIT_ERR if failed else EXIT_OK
