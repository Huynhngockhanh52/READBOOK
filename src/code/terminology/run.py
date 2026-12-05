#!/usr/bin/env python3
"""Terminology, bước 1–2 (không AI): trích Index rồi gộp vào terminology.db; bước 4 (AI): viết file thuật ngữ.

    python src/code/terminology/run.py -s 12 --root data/terminology --library data/management/library.db
        --sources BOOKS [--field <id lĩnh vực>] [--books "stem A|stem B"]

1 Trích  mỗi cuốn (của lĩnh vực, hoặc các stem chỉ định, hoặc cả thư viện): Index → index/<stem>.json;
         file sách chưa đổi thì bỏ qua; không có Index (và không có index/<stem>.txt) thì báo và bỏ qua.
2 Gộp    mọi index/*.json + mọi sổ tay + merges.json → db/terminology.db.
4 Viết   trang học terms/<key>.md (terminology/step4.py): --keys "k1|k2", --random N của --books, hoặc --top N của
         --field; file đã có thì bỏ qua (--redo để viết lại); mỗi nhóm một hội thoại như bước dịch (--model, --jobs).
Mã thoát: 0 xong, 1 lỗi (có cuốn trích lỗi, hoặc tham số sai), 75 hết quota, 130 dừng.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Sequence

CODE_DIR = Path(__file__).resolve().parent.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from terminology.aifilter import runFilters  # noqa: E402
from terminology.changelog import logChange  # noqa: E402
from terminology.extract import extractBook  # noqa: E402
from terminology.merge import mergeAll  # noqa: E402
from terminology.paths import TermPaths  # noqa: E402
from terminology.scope import bookFile, booksOf, fieldTree  # noqa: E402
from utils.console import setUtf8  # noqa: E402
from terminology.db import openDb  # noqa: E402
from terminology.step4 import runStep4  # noqa: E402
from utils.steps import EXIT_ERR, EXIT_OK, EXIT_QUOTA, EXIT_STOP  # noqa: E402



def parseArgs(argv: Sequence[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="terminology/run.py", description="Terminology: trích Index (1) và gộp (2).")
    ap.add_argument("-s", "--steps", default="12", choices=("1", "2", "12", "4", "f"))
    ap.add_argument("--root", required=True, type=Path, help="data/terminology")
    ap.add_argument("--library", required=True, type=Path, help="data/management/library.db (chỉ đọc)")
    ap.add_argument("--sources", required=True, type=Path, help="thư mục sách BOOKS/")
    ap.add_argument("--field", type=int, help="id lĩnh vực (gồm mọi nhánh con)")
    ap.add_argument("--books", default="", help='stem các cuốn, cách nhau bởi "|"')
    ap.add_argument("--keys", default="", help='bước 4: key thuật ngữ, cách nhau bởi "|"')
    ap.add_argument("--top", type=int, default=0, help="bước 4: N thuật ngữ gặp ở nhiều cuốn nhất của --field")
    ap.add_argument("--random", type=int, default=0, help="bước 4: N thuật ngữ ngẫu nhiên của --books (hoặc --field), bỏ thuật ngữ đã có trang")
    ap.add_argument("--seed", type=int, default=0, help="bước 4: hạt giống cho --random (cùng hạt giống = cùng danh sách)")
    ap.add_argument("--model", default="claude", help="bước 4: claude | codex (giữ hội thoại, như bước dịch) | non-claude | non-codex")
    ap.add_argument("--redo", action="store_true", help="bước 4: viết lại cả trang đã có (giữ mục bạn đã sửa và Ghi chú của tôi)")
    ap.add_argument("--jobs", type=int, default=3, help="bước 4: số thuật ngữ gọi model cùng lúc")
    ap.add_argument("--scope-name", default="", help="bước 4: tên phạm vi ghi vào file thuật ngữ")
    return ap.parse_args(argv)


def say(text: str) -> None:
    print(text, flush=True)


def pickBooks(args: argparse.Namespace) -> list[dict]:
    if args.field is not None and not any(f["id"] == args.field for f in fieldTree(args.library)):
        raise ValueError(f"Không có lĩnh vực id {args.field}")
    every = booksOf(args.library, args.field if not args.books else None)
    if args.books:
        want = [s for s in args.books.split("|") if s.strip()]
        bad = [s for s in want if "/" in s or "\\" in s or s.strip(". ") == ""]
        if bad:
            raise ValueError(f"Tên sách không hợp lệ: {bad[0]!r}")
        known = {b["stem"]: b for b in every}
        return [known.get(s, {"stem": s, "title": s, "files": {}}) for s in want]
    return every


def stepTrich(paths: TermPaths, args: argparse.Namespace) -> int:
    bad = 0
    picked = pickBooks(args)
    say(f"[TRÍCH] {len(picked)} cuốn")
    for b in picked:
        stem = b["stem"]
        txt = paths.index / f"{stem}.txt"
        src = bookFile(args.sources, b["files"])
        if src is None and not txt.is_file():
            say(f"[TRÍCH] {stem}: không thấy file sách")
            continue
        try:
            rep = extractBook(src, txt if txt.is_file() else None, paths.index / f"{stem}.json")
        except Exception as exc:                                 # one bad file never stops the others
            bad += 1
            say(f"[LỖI] {stem}: {exc}")
            continue
        if rep["how"] == "none":
            say(f"[TRÍCH] {stem}: không có mục Index (dán chữ của Index vào index/{stem}.txt nếu muốn)")
            continue
        state = "không đổi" if rep.get("skipped") else f"+{len(rep['added'])} / -{len(rep['removed'])}"
        say(f"[TRÍCH] {stem}: {rep['how']} · {rep['entries']} mục · {state}")
        if rep["added"] or rep["removed"]:
            logChange(paths, "index", stem, f"TRÍCH {rep['entries']} mục ({rep['how']})",
                      f"+{len(rep['added'])} / -{len(rep['removed'])}")
    return bad


def main(argv: Sequence[str] | None = None) -> int:
    setUtf8()
    args = parseArgs(list(sys.argv[1:] if argv is None else argv))
    paths = TermPaths(args.root).make()
    try:
        if args.steps == "4":
            return runStep4(paths, args, say)
        if args.steps == "f":                                    # AI lọc thuật ngữ: chỉ các cuốn --books
            if not args.books:
                raise ValueError("bước f cần --books")
            return runFilters(paths, pickBooks(args), args, say)
        bad = stepTrich(paths, args) if "1" in args.steps else 0
        if "2" in args.steps:
            rep = mergeAll(paths)
            say(f"[GỘP] {rep['terms']} thuật ngữ · {rep['mentions']} lần xuất hiện · {rep['links']} liên kết · "
                f"{rep['books']} cuốn có Index")
        if bad:
            say(f"[LỖI] {bad} cuốn trích lỗi")
            return EXIT_ERR
        say("[XONG] Terminology bước " + args.steps)
        return EXIT_OK
    except KeyboardInterrupt:
        say("[DỪNG]")
        return EXIT_STOP
    except (ValueError, OSError, sqlite3.Error) as exc:
        say(f"[LỖI] {exc}")
        return EXIT_ERR


if __name__ == "__main__":
    sys.exit(main())
