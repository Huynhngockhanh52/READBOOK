#!/usr/bin/env python3
"""Chạy cả cuốn sách: dịch → bạn duyệt DOCX → tạo slide.

    python src/code/book_task.py -i "data/2025/<sách>" [-m codex] [--non-check]

1. trans/done/ đã có DOCX: chạy slide cho các chương đó (nếu chưa đủ PPTX) rồi kết thúc.
2. Chưa có: chạy translate/pipeline.py --step 1234 (phần đã xong tự bỏ qua).
   Hết quota thì in thông báo, thoát mã 75; chạy lại đúng lệnh khi quota hồi.
3. Đủ DOCX:
   - mặc định: dừng để bạn duyệt/sửa DOCX, đặt bản hoàn chỉnh vào done/,
     rồi chạy lại lệnh;
   - --non-check: tự chép docx/ sang done/ và chạy slide luôn.
Mã thoát: 0 xong hoặc đang chờ duyệt, 1 lỗi, 75 hết quota.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Sequence

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from slide import pipeline as slides  # noqa: E402
from translate import pipeline  # noqa: E402
from utils.bookdir import Book, listDocx, openBook  # noqa: E402
from utils.config import ConfigError  # noqa: E402
from utils.console import setUtf8  # noqa: E402
from utils.llm import MODELS  # noqa: E402
from utils.steps import EXIT_ERR, EXIT_OK, EXIT_STOP, rerunCmd  # noqa: E402


SCRIPT = "python src/code/book_task.py"


class TaskError(RuntimeError):
    """Không thể tiếp tục quy trình cả cuốn."""


def parseArgs(argv: Sequence[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Dịch cả cuốn sang DOCX, chờ duyệt, rồi tạo slide.",
    )
    ap.add_argument("-i", "--input", required=True, type=Path,
                    help="Thư mục sách data/<năm>/<sách>, file book.toml, hoặc file sách .pdf/.epub.")
    ap.add_argument("-m", "--model", choices=MODELS, default="codex",
                    help="Model dùng cho bước dịch và bước slide.")
    ap.add_argument("--non-check", action="store_true",
                    help="Không dừng chờ duyệt: tự chép docx/ sang done/ rồi làm slide.")
    return ap.parse_args(argv)


def doneKeys(book: Book) -> list[str]:
    """Các chương đã có DOCX duyệt trong done/."""
    keys = [k for k in book.keys if book.donePath(k).is_file()]
    if not keys:
        sample = book.donePath(book.keys[0]).name
        raise TaskError(f"DOCX trong done/ không khớp tên chương nào (cần dạng {sample}).")
    return keys


def hasSlides(book: Book) -> bool:
    """Mỗi chương có DOCX trong done/ đã có PPTX."""
    return all(book.pptxPath(k).exists() for k in doneKeys(book))


def copyDone(book: Book) -> int:
    """Chép docx/ sang done/ (qua thư mục tạm để không có done/ dở dang); trả về số file."""
    files = listDocx(book.docx_dir)
    if not files:
        raise TaskError(f"Không có DOCX trong {book.docx_dir}")
    if book.done_dir.exists():
        if any(book.done_dir.iterdir()):
            raise TaskError(f"done/ đã có file nhưng không có DOCX: {book.done_dir}")
        book.done_dir.rmdir()
    tmp = Path(tempfile.mkdtemp(prefix=".done_", dir=book.trans_dir))
    try:
        for f in files:
            shutil.copy2(f, tmp / f.name)
        tmp.replace(book.done_dir)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return len(files)


def runSlides(book: Book, model: str, rerun: str) -> int:
    """Chạy pipeline slide cho các chương đã có trong done/."""
    print(f"\n=== SLIDE: {book.done_dir} ===", flush=True)
    keys = ",".join(doneKeys(book))
    return slides.main(["-i", str(book.work), "-m", model, "-p", keys], rerun=rerun)


def main(argv: Sequence[str] | None = None) -> int:
    setUtf8()
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parseArgs(argv)
    rerun = rerunCmd(SCRIPT, argv)
    try:
        book = openBook(args.input)
        print(f"Sách   : {book.name} ({book.kind})")
        print(f"Model  : {args.model}")
        print(f"Thư mục: {book.work}")
        if listDocx(book.done_dir):
            if hasSlides(book):
                print("\n[XONG] done/ và slide đã đầy đủ.")
                return EXIT_OK
            return runSlides(book, args.model, rerun)
        if book.done_dir.exists() and any(book.done_dir.iterdir()):
            raise TaskError(f"done/ có file nhưng không có DOCX: {book.done_dir}")

        code = pipeline.main(["-i", str(book.work), "-m", args.model], rerun=rerun)
        if code != 0:
            return code
        if not args.non_check:
            print("\n[CHỜ DUYỆT] DOCX đã sẵn sàng để kiểm tra và chỉnh sửa.")
            print(f"  DOCX: {book.docx_dir}")
            print(f"  Duyệt xong, đặt các file hoàn chỉnh vào: {book.done_dir}")
            print(f"  Rồi chạy lại: {rerun}")
            return EXIT_OK
        made = copyDone(book)
        print(f"\n[TỰ ĐỘNG] Đã chép {made} DOCX vào {book.done_dir}")
        return runSlides(book, args.model, rerun)
    except (TaskError, ConfigError) as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return EXIT_ERR
    except KeyboardInterrupt:
        print("\n[DỪNG] Đã dừng theo yêu cầu.", file=sys.stderr)
        return EXIT_STOP


if __name__ == "__main__":
    raise SystemExit(main())
