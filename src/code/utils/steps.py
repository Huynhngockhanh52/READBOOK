"""Phần dùng chung của hai pipeline (dịch, slide): tham số, chọn bước, chọn chương,
kiểm tra đầu vào, chạy các bước có log, báo kết quả.

Mỗi pipeline có các bước nối tiếp (dịch 4, slide 5), mô tả bằng một chuỗi đường dẫn `chain`:
chain[0] là đầu vào bước 1, chain[s] là đầu ra bước s (cũng là đầu vào bước s+1).
Mỗi phần tử là hàm: khóa chương -> Path.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
from typing import Callable

from utils.bookdir import Book
from utils.config import ConfigError, loadEnv
from utils.llm import MODELS, LlmError, LlmOpt
from utils.runlog import RunLog


EXIT_OK = 0
EXIT_ERR = 1
EXIT_QUOTA = 75
EXIT_STOP = 130  # Ctrl+C

Chain = list[Callable[[str], Path]]


class PipeError(RuntimeError):
    """Tham số hoặc đầu vào không hợp lệ; dừng trước khi chạy."""


ERRORS = (PipeError, ConfigError, LlmError)  # dừng pipeline, in "[LỖI] <thông báo>"


def addArgs(ap: argparse.ArgumentParser, model_help: str, steps: str = "1234") -> argparse._ArgumentGroup:
    """Tham số chung (steps: các bước mặc định); trả về nhóm 'tùy chọn thêm' để pipeline thêm tham số riêng."""
    ap.add_argument("-i", "--input", required=True, type=Path,
                    help="Thư mục sách data/<năm>/<sách>, file book.toml, hoặc file sách .pdf/.epub.")
    ap.add_argument("-s", "--step", default=steps,
                    help="Các bước cần chạy, ví dụ 12, 34, 4.")
    ap.add_argument("-p", "--part",
                    help="Chỉ chạy các chương này, cách nhau dấu phẩy: 01,03.")
    ap.add_argument("-m", "--model", choices=MODELS, default="codex", help=model_help)
    ap.add_argument("--overwrite", action="store_true",
                    help="Làm lại chương đã xong, chỉ ở các bước trong --step.")
    ap.add_argument("-v", "--verbose", action="store_true",
                    help="In bảng trạng thái từng chương và tiến độ từng phiên gửi model.")
    adv = ap.add_argument_group("tùy chọn thêm")
    adv.add_argument("--limit", type=int, default=120_000,
                     help="Số ký tự tối đa của một phần gửi model.")
    adv.add_argument("--timeout", type=int, default=1800,
                     help="Số giây tối đa cho một lần gọi model.")
    adv.add_argument("--max-requests", type=int, default=5,
                     help="Gemini: mở chat mới sau số lần gửi này.")
    adv.add_argument("--delay", type=float, default=0.0,
                     help="Gemini: số giây chờ trước mỗi lần gửi.")
    return adv


def checkArgs(args: argparse.Namespace, names: tuple[str, ...] = ()) -> None:
    for name in ("limit", "timeout", "max_requests", *names):
        if getattr(args, name) < 1:
            raise PipeError(f"--{name.replace('_', '-')} phải > 0")
    if args.delay < 0:
        raise PipeError("--delay phải >= 0")


def parseSteps(raw: str, last: int = 4) -> list[int]:
    """'431' -> [1, 3, 4]; last: bước cuối của pipeline (dịch 4, slide 5)."""
    allowed = "".join(str(n) for n in range(1, last + 1))
    if not raw or any(c not in allowed for c in raw):
        raise PipeError(f"--step chỉ gồm các số 1-{last}, ví dụ {allowed} hoặc 34: {raw!r}")
    return sorted({int(c) for c in raw})


def pickKeys(book: Book, raw: str | None) -> list[str]:
    if not raw:
        return book.keys
    wanted = [s.strip() for s in raw.split(",") if s.strip()]
    bad = [k for k in wanted if k not in book.plan]
    if bad:
        raise PipeError(
            f"Không có chương {', '.join(bad)} trong config. Các chương: {', '.join(book.keys)}"
        )
    return [k for k in book.keys if k in wanted]


def checkInputs(chain: Chain, steps: list[int], keys: list[str], overwrite: bool,
                needs: dict[int, str]) -> None:
    """Chương nào bước đầu tiên còn phải làm thì phải có sẵn đầu vào.
    needs[s]: tên đầu vào của bước s; bước không có trong needs thì không kiểm tra."""
    first = steps[0]
    if first not in needs:
        return
    missing = [
        k for k in keys
        if not chain[first - 1](k).is_file() and (overwrite or not chain[first](k).exists())
    ]
    if missing:
        hint = f"Chạy --step {first - 1} trước, hoặc giới hạn" if first > 1 else "Giới hạn"
        raise PipeError(
            f"Chương {', '.join(missing)} chưa có {needs[first]} (đầu vào bước {first}). "
            f"{hint} bằng --part."
        )


def printTable(chain: Chain, keys: list[str], names: dict[int, str]) -> None:
    width = max(len("Chương"), *(len(k) for k in keys)) + 2
    col = max(len(f"{s} {n}") for s, n in names.items()) + 2
    print("\n" + "Chương".ljust(width) + "".join(f"{s} {names[s]}".ljust(col) for s in names))
    for k in keys:
        marks = ("xong" if chain[s](k).exists() else "chưa" for s in names)
        print(k.ljust(width) + "".join(m.ljust(col) for m in marks))


def makeOpt(args: argparse.Namespace, prompt: str, follow: str) -> LlmOpt:
    return LlmOpt(
        model=args.model, prompt=prompt, follow=follow, limit=args.limit,
        timeout=args.timeout, env=loadEnv() if args.model == "gemini" else None,
        max_reqs=args.max_requests, delay=args.delay, verbose=args.verbose,
    )


def runSteps(steps: list[int], book: str, kind: str, notes: dict[int, str],
             work: Callable[[int, RunLog], list[str]]) -> tuple[list[str], str | None]:
    """Chạy lần lượt các bước, mỗi bước một log (notes[s]: ghi chú ở dòng đầu log).
    Trả về (các chương lỗi, thông báo hết quota nếu có)."""
    fails: list[str] = []
    quota = None
    for s in steps:
        with RunLog(s, book, notes.get(s, ""), kind=kind) as log:
            bad = work(s, log)
            if log.quota:
                log.line(f"Hết quota: {log.quota}")
            log.close(EXIT_QUOTA if log.quota else EXIT_ERR if bad else EXIT_OK)
        fails += bad
        quota = quota or log.quota
    return fails, quota


def rerunCmd(script: str, argv: list[str]) -> str:
    """Lệnh chạy lại đúng như người dùng đã gõ."""
    return f"{script} {subprocess.list2cmdline(argv)}"


def report(chain: Chain, keys: list[str], steps: list[int], fails: list[str],
           quota: str | None, model: str, rerun: str) -> int:
    """In kết quả cuối và trả về mã thoát."""
    if quota:
        last = chain[steps[-1]]
        done = [k for k in keys if last(k).exists()]
        rest = [k for k in keys if k not in done]
        print(f'\n[HẾT QUOTA] {model}: "{quota}"')
        print(f"  Đã xong  : {', '.join(done) or '-'}")
        print(f"  Chưa xong: {', '.join(rest) or '-'}")
        print("  Chạy lại khi quota hồi:")
        print(f"  {rerun}")
        return EXIT_QUOTA
    if fails:
        print(f"\n[CÓ LỖI] Chương lỗi: {', '.join(sorted(set(fails)))}. Xem thư mục logs/.")
        return EXIT_ERR
    print("\n[XONG]")
    return EXIT_OK
