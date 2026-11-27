"""Bước 5: PowerPoint trên máy chạy server xuất PPTX -> PDF (để xem slide trên web).

slide/pptx/<Tên sách>_01.pptx -> slide/pdf/<Tên sách>_01.pdf

Gọi PowerPoint qua COM bằng powershell.exe (pptx2pdf.ps1), không cần thêm thư viện Python.
Không bao giờ đụng vào PowerPoint người dùng đang mở:
- PowerPoint chỉ chạy một bản và COM gắn vào bản đang mở, nên khi đã có POWERPNT.EXE chạy thì chương đó báo lỗi
  BUSY, không làm gì.
- Bản PowerPoint do bước này mở được ghi PID vào slide/pdf/.powerpoint.pid; quá TIMEOUT giây (hoặc người dùng bấm
  Dừng trên web: hàng đợi gọi killOwned) thì chỉ tắt đúng PID đó, và chỉ khi nó không có cửa sổ nào hiện lên (có cửa
  sổ = người dùng đã mở file trong chính bản này, hoặc PowerPoint đang hỏi gì đó: để nguyên). Xong bình thường thì quên
  PID ngay rồi mới chờ PowerPoint tự tắt: script chỉ Quit khi không còn bài nào mở.
- Mỗi lúc chỉ một lần xuất trên cả máy (khoá LOCK, chung cho hai làn của hàng đợi và dòng lệnh): PowerPoint chỉ có
  một bản, lần xuất thứ hai sẽ gắn vào bản của lần thứ nhất.
PDF được ghi vào file tạm rồi mới đổi tên, nên web không bao giờ đọc phải PDF dở.
Chương có PDF mới hơn PPTX thì bỏ qua; PPTX được dựng lại sau PDF thì xuất lại.
"""

from __future__ import annotations

import csv
import os
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from utils.bookdir import Book
from utils.fileio import isNewer
from utils.runlog import RunLog, eachPart


EXE = "POWERPNT.EXE"
SCRIPT = Path(__file__).with_name("pptx2pdf.ps1")
TIMEOUT = 120                     # giây tối đa cho một chương
EXIT_WAIT = 15                    # giây chờ PowerPoint của mình tự tắt sau khi xong
PID_NAME = ".powerpoint.pid"      # trong slide/pdf/
LOCK = Path(tempfile.gettempdir()) / "readbook-powerpoint.lock"
LOCK_WAIT = TIMEOUT + EXIT_WAIT + 60     # giây chờ một lần xuất khác (một chương của nó) rồi mới báo lỗi
LOCK_STALE = TIMEOUT + EXIT_WAIT + 60    # khoá cũ hơn thế là của một lần chạy đã bị tắt ngang
EXIT_BUSY = 3                            # pptx2pdf.ps1: PowerPoint vừa gắn vào là bản người dùng đang mở
BUSY = "PowerPoint đang mở — đóng PowerPoint rồi xuất PDF lại"
HIDDEN = ("Có PowerPoint đang chạy ngầm (không có cửa sổ, có thể còn sót từ một lần xuất PDF bị ngắt) — mở Task "
          "Manager, tắt POWERPNT.EXE rồi xuất PDF lại")
NO_PPT = "Máy chạy server chưa có PowerPoint"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class PdfError(RuntimeError):
    """Một chương không xuất được PDF (thông báo cho người dùng)."""


def findPowerPoint() -> Path | None:
    """POWERPNT.EXE theo đăng ký của Office; None nếu máy không có PowerPoint (hoặc không phải Windows)."""
    if sys.platform != "win32":
        return None
    import winreg

    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{EXE}") as key:
                path = Path(winreg.QueryValue(key, None).strip('"'))
        except OSError:
            continue
        if path.is_file():
            return path
    return None


def running() -> list[int]:
    """PID các POWERPNT.EXE đang chạy."""
    if sys.platform != "win32":
        return []
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {EXE}", "/FO", "CSV", "/NH"], capture_output=True,
                         text=True, errors="replace", creationflags=NO_WINDOW).stdout
    return [int(row[1]) for row in csv.reader(out.splitlines())
            if len(row) > 1 and row[0].upper() == EXE and row[1].isdigit()]


def pidAlive(pid: int) -> bool:
    if sys.platform != "win32":
        return False
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                         errors="replace", creationflags=NO_WINDOW).stdout
    return any(len(row) > 1 and row[1] == str(pid) for row in csv.reader(out.splitlines()))


def hasWindow(pid: int) -> bool:
    """Process có cửa sổ nào đang hiện không (PowerPoint người dùng đang làm việc, hay đang hỏi gì đó)."""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    found = False

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def check(hwnd, _param):
        nonlocal found
        if user32.IsWindowVisible(hwnd):
            owner = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid:
                found = True
                return False
        return True

    user32.EnumWindows(check, 0)
    return found


def killPid(pid: int) -> None:
    """Tắt một PowerPoint theo PID (chỉ khi PID đó đúng là POWERPNT.EXE)."""
    if pid in running():
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, creationflags=NO_WINDOW)


def readPid(pid_file: Path) -> int | None:
    try:
        return int(pid_file.read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None


def startedAt(pid: int) -> float | None:
    """Giờ process được tạo (giây kể từ 1970); None nếu không xem được (không phải Windows, process đã tắt…)."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = k32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not k32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            return None
        made = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime          # 100 ns since 1601
        return made / 1e7 - 11_644_473_600
    finally:
        k32.CloseHandle(handle)


def killOwned(pid_file: Path, since: float = 0.0) -> bool:
    """Tắt PowerPoint do bước 5 mở (PID trong pid_file). since: giờ bắt đầu lượt chạy; file cũ hơn là của lần chạy
    trước thì bỏ qua. Chỉ tắt khi process đó (1) đã có từ trước lúc ghi pid_file — một PowerPoint mở sau có thể đã
    nhận lại đúng PID đó (PID dùng lại), là của người dùng — và (2) không có cửa sổ nào hiện. Trả về True nếu đã tắt."""
    try:
        written = pid_file.stat().st_mtime
    except OSError:
        return False
    if written < since:
        return False
    pid = readPid(pid_file)
    pid_file.unlink(missing_ok=True)
    if pid is None or hasWindow(pid):        # có cửa sổ: người dùng đang dùng chính bản này, không tắt
        return False
    made = startedAt(pid)
    if made is None or made > written + 5:   # không rõ, hoặc mở sau khi ghi pid_file: không phải bản của mình
        return False
    killPid(pid)
    return True


def waitExit(pid: int) -> None:
    """Chờ PowerPoint của mình tự tắt (để chương sau không tưởng PowerPoint đang mở). Không tắt hộ."""
    end = time.monotonic() + EXIT_WAIT
    while pid in running() and time.monotonic() < end:
        time.sleep(0.3)


def lockStale() -> bool:
    try:
        age = time.time() - LOCK.stat().st_mtime
        owner = int(LOCK.read_text(encoding="ascii").strip())
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return True
    return age > LOCK_STALE or not pidAlive(owner)


@contextmanager
def exportLock():
    """Mỗi lúc một lần xuất PDF trên cả máy; chờ tối đa LOCK_WAIT giây, khoá bỏ lại bởi lần chạy đã chết thì lấy lại."""
    end = time.monotonic() + LOCK_WAIT
    mine = str(os.getpid())
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except OSError:                       # đã có khoá (hoặc đang bị xoá)
            if lockStale():
                LOCK.unlink(missing_ok=True)
                continue
            if time.monotonic() > end:
                raise PdfError("Một lượt khác đang xuất PDF bằng PowerPoint; thử lại sau") from None
            time.sleep(0.5)
            continue
        with os.fdopen(fd, "w", encoding="ascii") as fh:
            fh.write(mine)
        break
    try:
        yield
    finally:
        try:
            if LOCK.read_text(encoding="ascii").strip() == mine:
                LOCK.unlink()
        except OSError:
            pass


def psCommand(src: Path, tmp: Path, pid_file: Path) -> list[str]:
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT),
            "-Src", str(src.resolve()), "-Out", str(tmp.resolve()), "-PidFile", str(pid_file.resolve())]


def lastLine(*texts: str) -> str:
    lines = [ln.strip() for t in texts for ln in (t or "").splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def sizeText(n: int) -> str:
    return f"{n / 1_048_576:.1f} MB" if n >= 1_048_576 else f"{max(1, round(n / 1024))} KB"


def convert(src: Path, out: Path, timeout: int = TIMEOUT) -> str:
    """Xuất một PPTX ra PDF bằng PowerPoint (mỗi lúc một lần trên cả máy); lỗi thì PdfError."""
    with exportLock():
        return convertNow(src, out, timeout)


def convertNow(src: Path, out: Path, timeout: int) -> str:
    pids = running()
    if pids:                                   # never touched; the message says what kind of PowerPoint is in the way
        raise PdfError(BUSY if any(hasWindow(p) for p in pids) else HIDDEN)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f"{out.stem}.tmp.pdf")
    pid_file = out.parent / PID_NAME
    tmp.unlink(missing_ok=True)
    finished = False
    try:
        try:
            res = subprocess.run(psCommand(src, tmp, pid_file), capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", timeout=timeout, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
        except subprocess.TimeoutExpired:
            what = ("đã tắt bản PowerPoint do bước này mở" if killOwned(pid_file) else
                    "PowerPoint đang hiện cửa sổ nên không tắt: xem nó đang hỏi gì, đóng lại rồi xuất lại")
            raise PdfError(f"PowerPoint không xong sau {timeout} giây ({what})") from None
        finished = True
        if res.returncode == EXIT_BUSY:
            raise PdfError(BUSY)
        if res.returncode != 0 or not tmp.is_file():
            raise PdfError(lastLine(res.stderr, res.stdout) or f"PowerPoint không xuất được PDF (mã {res.returncode})")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
        pid = readPid(pid_file)
        pid_file.unlink(missing_ok=True)       # trước khi chờ: từ giờ nút Dừng không còn tắt bản này
        if finished and pid is not None:
            waitExit(pid)
    return f"xong | {sizeText(out.stat().st_size)}"


def pdfBook(book: Book, keys: list[str], overwrite: bool, log: RunLog) -> list[str]:
    # pid file left by an export cut short (server closed meanwhile): end that PowerPoint if it still runs with no
    # window and is the same process (killOwned), so it does not block this run; wait for that one only
    left = book.slide_dir / "pdf" / PID_NAME
    if left.is_file():
        try:
            with exportLock():                        # another export now may own that windowless PowerPoint
                pid = readPid(left)
                if killOwned(left):
                    log.line("Đã tắt PowerPoint chạy ngầm còn sót từ lần xuất PDF bị ngắt trước")
                    waitExit(pid)
        except PdfError:                              # the lock stays busy: leave every PowerPoint alone
            pass

    def work(key: str, src: Path, out: Path) -> str:
        if findPowerPoint() is None:
            raise PdfError(NO_PPT)
        return convert(src, out)

    return eachPart(log, keys, lambda k: (book.pptxPath(k), book.pdfPath(k)), work, overwrite,
                    "chưa có file PPTX (bước 4)", "xuất", stale=isNewer)
