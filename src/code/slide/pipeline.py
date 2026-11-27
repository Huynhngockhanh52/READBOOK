#!/usr/bin/env python3
"""Pipeline tạo slide từ DOCX của chương: bản đã duyệt trong trans/done/, chưa duyệt thì bản trong trans/docx/.

    python src/code/slide/pipeline.py -i "data/2025/<sách>" [--step 12345] [-t base_red]

Bước 1 DOCX → Markdown, 2 tóm tắt, 3 nội dung slide, 4 PowerPoint, 5 PDF (PowerPoint trên máy xuất, để xem trên web).
Template (-t) là cặp <tên>.pptx + <tên>.yaml trong src/assets/templates/.
Chương đã xong ở bước nào thì bỏ qua bước đó (trừ khi --overwrite); bước 5 xuất lại PDF cũ hơn PPTX.
--overwrite ở bước 2-4: bản cũ được chép vào slide/_old/<thư mục>/ trước khi ghi đè.
Mỗi bước ghi log vào logs/slide<bước>.log.
Mã thoát: 0 xong, 1 có lỗi, 75 hết quota (chạy lại đúng lệnh khi quota hồi).
"""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Sequence

CODE_DIR = Path(__file__).resolve().parents[1]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from slide import pdf, summary, sum2slide  # noqa: E402
from slide.docx2md import mdBook  # noqa: E402
from slide.layout import Tpl, loadTpl  # noqa: E402
from slide.md2pptx import pptxBook  # noqa: E402
from utils.bookdir import Book, openBook  # noqa: E402
from utils.config import readPrompt  # noqa: E402
from utils.console import setUtf8  # noqa: E402
from utils.llm import LlmOpt  # noqa: E402
from utils.runlog import RunLog  # noqa: E402
from utils.steps import (  # noqa: E402
    ERRORS, EXIT_ERR, EXIT_STOP, Chain, addArgs, checkArgs, checkInputs, makeOpt,
    parseSteps, pickKeys, printTable, report, rerunCmd, runSteps,
)


STEP_NAMES = {1: "DOCX → MD", 2: "tóm tắt", 3: "nội dung slide", 4: "PowerPoint", 5: "PDF"}
NEEDS = {1: "DOCX trong trans/done/ hay trans/docx/", 2: "Markdown", 3: "bản tóm tắt", 4: "nội dung slide", 5: "file PPTX"}
SCRIPT = "python src/code/slide/pipeline.py"


def parseArgs(argv: Sequence[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Tạo slide: 1 DOCX → Markdown, 2 tóm tắt, 3 nội dung slide, 4 PowerPoint, 5 PDF.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    addArgs(ap, "Model ở bước 2 và 3.", steps="12345")
    ap.add_argument("-t", "--template", default="base_red",
                    help="Tên template trong src/assets/templates/ (cần <tên>.pptx và <tên>.yaml).")
    return ap.parse_args(argv)


def chainOf(book: Book) -> Chain:
    return [book.slideDocx, book.mdPath, book.sumPath, book.slidePath, book.pptxPath, book.pdfPath]


def keepOld(book: Book, paths: list[Path]) -> list[Path]:
    """Chép các file sắp bị ghi đè sang slide/_old/<thư mục>/<tên>.<ngày-giờ><đuôi> (không xoá gì).
    Trả về các bản chép; file không có thì bỏ qua."""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = []
    for path in paths:
        if not path.is_file():
            continue
        folder = book.slide_dir / "_old" / path.parent.name
        folder.mkdir(parents=True, exist_ok=True)
        dest, n = folder / f"{path.stem}.{stamp}{path.suffix}", 1
        while dest.exists():
            n += 1
            dest = folder / f"{path.stem}.{stamp}-{n}{path.suffix}"
        shutil.copy2(path, dest)
        out.append(dest)
    return out


def doStep(step: int, book: Book, keys: list[str], args: argparse.Namespace,
           opts: dict[int, LlmOpt], tpl: Tpl | None, log: RunLog) -> list[str]:
    """Chạy một bước cho các chương; trả về các chương lỗi."""
    if args.overwrite and step in (2, 3, 4):           # bản tóm tắt / nội dung / PPTX có thể đã sửa tay
        chain = chainOf(book)
        kept = keepOld(book, [chain[step](k) for k in keys if chain[step - 1](k).is_file()])
        if kept:
            log.line(f"Đã chép {len(kept)} bản cũ vào slide/_old/{kept[0].parent.name}/ trước khi làm lại")
    if step == 1:
        return mdBook(book, keys, args.overwrite, log)
    if step == 2:
        return summary.sumBook(book, keys, opts[2], args.overwrite, log)
    if step == 3:
        return sum2slide.slideBook(book, keys, opts[3], tpl, args.overwrite, log)
    if step == 4:
        return pptxBook(book, keys, tpl, args.overwrite, log)
    return pdf.pdfBook(book, keys, args.overwrite, log)


def main(argv: Sequence[str] | None = None, rerun: str | None = None) -> int:
    setUtf8()
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parseArgs(argv)
    try:
        checkArgs(args)
        steps = parseSteps(args.step, 5)
        book = openBook(args.input)
        keys = pickKeys(book, args.part)
        chain = chainOf(book)
        checkInputs(chain, steps, keys, args.overwrite, NEEDS)
        tpl = loadTpl(args.template) if {3, 4} & set(steps) else None
        opts: dict[int, LlmOpt] = {}
        if 2 in steps:
            opts[2] = makeOpt(args, readPrompt(summary.PROMPT), readPrompt(summary.FOLLOW))
        if 3 in steps:
            opts[3] = makeOpt(args, sum2slide.slidePrompt(tpl), readPrompt(sum2slide.FOLLOW))
        print(f"Sách : {book.name} ({len(keys)}/{len(book.keys)} chương)")
        print(f"Thư mục: {book.slide_dir}")
        print(f"Bước : {' → '.join(f'{s} {STEP_NAMES[s]}' for s in steps)}")
        if tpl:
            print(f"Template: {tpl.name}")
        if args.verbose:
            printTable(chain, keys, STEP_NAMES)
        notes = {2: args.model, 3: args.model, 4: tpl.name if tpl else ""}
        fails, quota = runSteps(steps, book.name, "slide", notes,
                                lambda s, log: doStep(s, book, keys, args, opts, tpl, log))
    except ERRORS as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return EXIT_ERR
    except KeyboardInterrupt:
        print("\n[DỪNG] Đã dừng theo yêu cầu. Chạy lại lệnh để làm tiếp.", file=sys.stderr)
        return EXIT_STOP
    except Exception as exc:
        print(f"[LỖI] {type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_ERR
    return report(chain, keys, steps, fails, quota, args.model, rerun or rerunCmd(SCRIPT, argv))


if __name__ == "__main__":
    raise SystemExit(main())
