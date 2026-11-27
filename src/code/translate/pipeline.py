#!/usr/bin/env python3
"""Pipeline dịch sách PDF/EPUB tiếng Anh sang DOCX tiếng Việt.

    python src/code/translate/pipeline.py -i "BOOKS/<sách> (2025).pdf" --init      tạo data/2025/<sách>/book.toml
    python src/code/translate/pipeline.py -i "data/2025/<sách>" [--step 1234]

Bước 1 tách chương, 2 trích text, 3 dịch, 4 tạo DOCX.
Chương đã xong ở bước nào thì bỏ qua bước đó (trừ khi --overwrite).
Mỗi bước ghi log vào logs/s<bước>.log.
Mã thoát: 0 xong, 1 có lỗi, 75 hết quota (chạy lại đúng lệnh khi quota hồi).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

CODE_DIR = Path(__file__).resolve().parents[1]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from translate.core.en2vi import transBook  # noqa: E402
from translate.core.md2docx import TEMPLATE, docxBook  # noqa: E402
from translate.epub.extract import extractEpub  # noqa: E402
from translate.epub.split import splitEpub  # noqa: E402
from translate.ocr import OcrError, checkOcr  # noqa: E402
from translate.pdf.extract import extractPdf  # noqa: E402
from translate.pdf.split import splitPdf  # noqa: E402
from translate.suggest import suggest  # noqa: E402
from translate.workspace import TOML, bookFolder, createBook, readBook  # noqa: E402
from utils.bookdir import Book, bookKind, openBook, sourcePath  # noqa: E402
from utils.config import INSTR_DIR, readPrompt  # noqa: E402
from utils.console import setUtf8  # noqa: E402
from utils.llm import LlmOpt  # noqa: E402
from utils.runlog import RunLog  # noqa: E402
from utils.steps import (  # noqa: E402
    ERRORS, EXIT_ERR, EXIT_OK, EXIT_STOP, Chain, PipeError, addArgs, checkArgs,
    checkInputs, makeOpt, parseSteps, pickKeys, printTable, report, rerunCmd, runSteps,
)


STEP_NAMES = {1: "tách chương", 2: "trích text", 3: "dịch", 4: "tạo DOCX"}
NEEDS = {2: "file part", 3: "text", 4: "bản dịch"}
PROMPT = INSTR_DIR / "en2vi_prompt.md"
PROMPT_NEXT = PROMPT.with_name("en2vi_next.md")
SCRIPT = "python src/code/translate/pipeline.py"


def parseArgs(argv: Sequence[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Dịch sách: 1 tách chương, 2 trích text, 3 dịch, 4 tạo DOCX.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    adv = addArgs(ap, "Model dịch ở bước 3.")
    ap.add_argument("--init", action="store_true",
                    help="Tạo data/<năm>/<sách>/book.toml với bảng chương gợi ý từ mục lục "
                         "(đã có thì chỉ in gợi ý), không chạy pipeline.")
    adv.add_argument("-c", "--columns", type=int, default=1,
                     help="Số cột chữ trong trang PDF (bước 2).")
    adv.add_argument("--ocr", action="store_true",
                     help="PDF toàn ảnh: trích chữ bằng OCR ở bước 2 "
                          "(cài thêm: pip install -r requirements-ocr.txt).")
    adv.add_argument("--prompt", type=Path, default=PROMPT, help="Prompt dịch.")
    adv.add_argument("--template", type=Path, default=TEMPLATE, help="Template Word.")
    return ap.parse_args(argv)


def chainOf(book: Book) -> Chain:
    """File part, text, bản dịch, DOCX; đầu vào bước 1 là chính file sách."""
    return [lambda k: book.src, book.partPath, book.textPath, book.tranPath, book.docxPath]


def doStep(step: int, book: Book, keys: list[str], args: argparse.Namespace,
           opt: LlmOpt | None, log: RunLog) -> list[str]:
    """Chạy một bước cho các chương; trả về các chương lỗi."""
    if step == 1:
        split = splitPdf if book.kind == "pdf" else splitEpub
        return split(book, keys, args.overwrite, log)
    if step == 2:
        if book.kind == "pdf":
            return extractPdf(book, keys, args.overwrite, log, args.limit,
                              args.columns, args.ocr, args.verbose)
        return extractEpub(book, keys, args.overwrite, log, args.limit)
    if step == 3:
        return transBook(book, keys, opt, args.overwrite, log)
    return docxBook(book, keys, args.overwrite, log, args.template.resolve())


def initBook(src: Path) -> int:
    """--init: file sách chưa có book.toml thì tạo; các trường hợp khác chỉ in gợi ý."""
    if src.is_dir() or src.name == TOML:
        cfg = readBook(src if src.is_dir() else src.parent)
        book_file, kind = sourcePath(cfg.source), cfg.kind
    else:
        book_file, kind = src, bookKind(src)
        if not (bookFolder(src.stem) / TOML).exists():
            if not src.is_file():
                raise PipeError(f"Không tìm thấy file sách: {src}")
            folder = createBook(src)
            chapters = readBook(folder).chapters
            print(f"Đã tạo {folder / TOML} ({len(chapters)} chương)")
            for ch in chapters:
                rng = ch.pages if ch.pages is not None else ch.spine
                print(f"  {ch.key:<14} {str(rng):<12} {ch.title[:60]}")
            if not chapters:
                print("  Không tìm được mục lục: hãy tự điền [[chapters]] vào book.toml.")
            print("Xem lại bảng chương (xoá mục không cần dịch) rồi chạy:")
            print(f'  {SCRIPT} -i "{folder}" --step 1234')
            return EXIT_OK
    if not book_file.is_file():
        raise PipeError(f"Không tìm thấy file sách: {book_file}")
    print(f"# Đã có book.toml, không ghi đè. Gợi ý từ mục lục của {book_file.name}:")
    print(suggest(book_file, kind))
    return EXIT_OK


def main(argv: Sequence[str] | None = None, rerun: str | None = None) -> int:
    setUtf8()
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parseArgs(argv)
    try:
        src = args.input.expanduser().resolve()
        if args.init:
            return initBook(src)
        checkArgs(args, ("columns",))
        steps = parseSteps(args.step)
        book = openBook(src)
        if 1 in steps and not book.src.is_file():
            raise PipeError(f"Không tìm thấy file sách: {book.src} (sửa source trong {book.work / 'book.toml'})")
        keys = pickKeys(book, args.part)
        chain = chainOf(book)
        checkInputs(chain, steps, keys, args.overwrite, NEEDS)
        if args.ocr:
            if book.kind != "pdf":
                raise PipeError("--ocr chỉ dùng cho sách PDF.")
            checkOcr()
        opt = makeOpt(args, readPrompt(args.prompt), readPrompt(PROMPT_NEXT)) if 3 in steps else None
        print(f"Sách : {book.name} ({book.kind}, {len(keys)}/{len(book.keys)} chương)")
        print(f"Thư mục: {book.work}")
        print(f"Bước : {' → '.join(f'{s} {STEP_NAMES[s]}' for s in steps)}")
        if args.verbose:
            printTable(chain, keys, STEP_NAMES)
        fails, quota = runSteps(steps, book.name, "s", {3: args.model},
                                lambda s, log: doStep(s, book, keys, args, opt, log))
    except (*ERRORS, OcrError) as exc:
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
