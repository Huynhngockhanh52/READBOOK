#!/usr/bin/env python3
"""Ghép các PDF chương thành một file theo thứ tự chương.

    python src/code/translate/tools/merge_pdf.py <thư mục pdf_vi> [-o out.pdf]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

import pymupdf

CODE_DIR = Path(__file__).resolve().parents[2]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from translate.tools.chapter import ChapterError, chapterToken, listChapters  # noqa: E402
from utils.console import setUtf8  # noqa: E402
from utils.fileio import writeAtomic  # noqa: E402


class MergeError(RuntimeError):
    """Không ghép được các PDF."""


def parseArgs(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ghép các PDF theo hậu tố <chapter> ở cuối tên file.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("input_dir", nargs="?", type=Path,
                        help="Thư mục chứa các file <tên>_<chương>.pdf (thay cho -i).")
    parser.add_argument("-i", "--input", dest="input_path", type=Path,
                        help="Thư mục PDF đầu vào; bỏ trống thì dùng ./pdf_vi.")
    parser.add_argument("-o", "--output", dest="output_path", type=Path,
                        help="File kết quả; mặc định <tên thư mục cha>_vi.pdf cạnh thư mục input.")
    parser.add_argument("--front-matter", action="store_true",
                        help="Cho phép hậu tố cover, foreword, preface, intro trước chương số.")
    parser.add_argument("--overwrite", action="store_true",
                        help="Ghi đè file kết quả nếu đã có.")
    return parser.parse_args(argv)


def collectFiles(
    input_arg: Path, output_arg: Path | None, overwrite: bool, front_ok: bool = False
) -> tuple[list[Path], Path]:
    input_dir = input_arg.expanduser().resolve()
    if not input_dir.is_dir():
        raise MergeError(f"Không tìm thấy thư mục PDF: {input_dir}")
    if output_arg is not None:
        output_path = output_arg.expanduser().resolve()
    else:
        output_path = input_dir.parent / f"{input_dir.parent.name or 'merged'}_vi.pdf"
    if output_path.suffix.casefold() != ".pdf":
        raise MergeError(f"Output phải có đuôi .pdf: {output_path}")
    if output_path.is_dir():
        raise MergeError(f"Output đang là một thư mục: {output_path}")
    if output_path.exists() and not overwrite:
        raise MergeError(f"Output đã tồn tại: {output_path}. Dùng --overwrite để ghi đè.")
    files = listChapters(input_dir, ".pdf", front_ok, skip=output_path)
    if not files:
        raise MergeError(f"Không có file .pdf trong: {input_dir}")
    return files, output_path


def mergeFiles(files: list[Path], output_path: Path) -> int:
    """Ghép rồi ghi một lần; trả về tổng số trang."""
    expect = 0
    with pymupdf.open() as merged:
        for path in files:
            try:
                with pymupdf.open(path) as doc:
                    if doc.needs_pass and not doc.authenticate(""):
                        raise MergeError(f"PDF có mật khẩu: {path.name}")
                    expect += doc.page_count
                    merged.insert_pdf(doc)
            except MergeError:
                raise
            except Exception as exc:
                raise MergeError(f"Không đọc được PDF {path.name}: {exc}") from exc
        if merged.page_count != expect:
            raise MergeError(f"Cần {expect} trang nhưng file ghép có {merged.page_count}.")
        writeAtomic(output_path, merged.tobytes(garbage=3, deflate=True))
    return expect


def run(args: argparse.Namespace) -> tuple[Path, int, int]:
    if args.input_dir is not None and args.input_path is not None:
        raise MergeError("Chỉ truyền input một lần: dùng -i hoặc positional.")
    input_dir = args.input_path or args.input_dir or Path("pdf_vi")
    files, output_path = collectFiles(
        input_dir, args.output_path, args.overwrite, args.front_matter
    )
    print(f"Input:  {files[0].parent}")
    print(f"Output: {output_path}")
    for i, path in enumerate(files, start=1):
        print(f"[{i}/{len(files)}] chương {chapterToken(path)} | {path.name}")
    return output_path, len(files), mergeFiles(files, output_path)


def main(argv: Sequence[str] | None = None) -> int:
    setUtf8()
    try:
        output_path, file_count, page_total = run(parseArgs(argv))
    except (MergeError, ChapterError, OSError) as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Đã hủy.", file=sys.stderr)
        return 130
    print(f"Hoàn tất: {file_count} file, {page_total} trang -> {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
