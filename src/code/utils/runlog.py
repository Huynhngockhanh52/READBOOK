"""Log từng lần chạy: logs/s<bước>.log (dịch), logs/slide<bước>.log (slide).
Mỗi chương một dòng.

================================================================
Step3. <sách> | 2026-11-12 14:05 | codex
  [01] xong | 2 phiên | VI/EN 1.06 | 6m12s
  [02] dừng ở phiên 2/3: hết quota, lần sau dịch lại cả chương
  Tổng: 1 xong, 1 dừng | 9m40s | mã thoát 75

Dòng của chương cũng được in ra màn hình.
"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Callable

from utils.config import getRoot
from utils.console import fmtTime
from utils.fileio import isNewer
from utils.llm import Backend, LlmOpt, QuotaError, SetupError, openBackend


DONE = "xong"
SKIP = "bỏ qua"
STOP = "dừng"
FAIL = "lỗi"
WAIT = "chưa"
ORDER = (DONE, SKIP, STOP, FAIL, WAIT)
BAR = "=" * 64


class RunLog:
    def __init__(
        self,
        step: int,
        book: str,
        note: str = "",
        echo: bool = True,
        log_dir: Path | None = None,
        kind: str = "s",
    ) -> None:
        """kind: "s" -> logs/s3.log, dòng đầu "Step3."; "slide" -> logs/slide3.log, "Slide3."."""
        self.path = (log_dir or getRoot() / "logs") / f"{kind}{step}.log"
        self.echo = echo
        self.begin = time.monotonic()
        self.counts: dict[str, int] = {}
        self.closed = False
        self.quota: str | None = None  # thông báo hết quota gốc, nếu có
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        label = "Step" if kind == "s" else kind.capitalize()
        head = f"{label}{step}. {book} | {stamp}"
        if note:
            head += f" | {note}"
        self.write(BAR)
        self.write(head)
        if echo:
            print(f"\n{head}", flush=True)

    def write(self, line: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")

    def part(self, key: str, status: str, text: str) -> None:
        self.counts[status] = self.counts.get(status, 0) + 1
        self.line(f"[{key}] {text}")

    def line(self, text: str) -> None:
        self.write(f"  {text}")
        if self.echo:
            try:
                print(f"  {text}", flush=True)
            except OSError:
                self.echo = False  # màn hình/ống dẫn đã đóng; log vẫn ghi tiếp

    def close(self, code: int) -> None:
        if self.closed:
            return
        self.closed = True
        parts = [f"{self.counts[s]} {s}" for s in ORDER if self.counts.get(s)]
        took = fmtTime(time.monotonic() - self.begin)
        self.line(f"Tổng: {', '.join(parts) or 'không có chương'} | {took} | mã thoát {code}")

    def __enter__(self) -> RunLog:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        exc: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        if kind is KeyboardInterrupt:
            self.line("Dừng bởi người dùng (Ctrl+C).")
            self.close(130)
        elif exc is not None:
            self.line(f"Lỗi: {exc}")
            self.close(1)


def skipNote(src: Path, out: Path) -> str:
    """'đã có', kèm cảnh báo nếu file đầu vào được sửa sau file kết quả."""
    return f"đã có ({src.name} mới hơn)" if isNewer(src, out) else "đã có"


def eachPart(
    log: RunLog,
    keys: list[str],
    paths: Callable[[str], tuple[Path, Path]],
    work: Callable[[str, Path, Path], str],
    overwrite: bool,
    need: str,
    verb: str = "làm",
    verbose: bool = False,
    stale: Callable[[Path, Path], bool] | None = None,
) -> list[str]:
    """Vòng lặp chung của các bước, cho từng chương:
    đã có kết quả -> bỏ qua (trừ khi stale(src, out): kết quả đã cũ, làm lại); thiếu đầu vào -> 'chưa' (need);
    còn lại chạy work(key, src, out) và ghi mô tả nó trả về vào log.

    Hết quota: chương đó 'dừng', các chương sau 'chưa', log.quota giữ thông báo.
    Lỗi cài đặt (SetupError) dừng cả bước. Trả về các chương bị lỗi.
    """
    fails: list[str] = []
    for key in keys:
        src, out = paths(key)
        if out.exists() and not overwrite and not (stale and src.is_file() and stale(src, out)):
            log.part(key, SKIP, skipNote(src, out))
        elif log.quota:
            log.part(key, WAIT, f"chưa {verb} (hết quota)")
        elif not src.is_file():
            log.part(key, WAIT, need)
        else:
            try:
                log.part(key, DONE, work(key, src, out))
            except SetupError:
                raise
            except QuotaError as exc:
                log.quota = str(exc)
                where = getattr(exc, "where", "phiên đầu")
                log.part(key, STOP, f"dừng ở {where}: hết quota, lần sau {verb} lại cả chương")
            except Exception as exc:
                fails.append(key)
                where = f" ở {exc.where}" if hasattr(exc, "where") else ""
                log.part(key, FAIL, f"lỗi{where}: {exc}")
                if verbose and getattr(exc, "detail", ""):
                    print(exc.detail[-2000:])
    return fails


def llmParts(
    log: RunLog,
    keys: list[str],
    paths: Callable[[str], tuple[Path, Path]],
    part: Callable[[Path, Path, Backend, LlmOpt], str],
    opt: LlmOpt,
    overwrite: bool,
    need: str,
    verb: str,
) -> list[str]:
    """eachPart cho bước gọi model: part(src, out, backend, opt) làm một chương.

    Backend mở khi gặp chương đầu tiên cần làm (thiếu CLI, API key thì dừng cả bước)
    và dùng lại cho các chương sau; mỗi chương vẫn là một hội thoại mới.
    """
    backend: Backend | None = None

    def work(key: str, src: Path, out: Path) -> str:
        nonlocal backend
        backend = backend or openBackend(opt)
        return part(src, out, backend, opt)

    return eachPart(log, keys, paths, work, overwrite, need, verb, opt.verbose)
