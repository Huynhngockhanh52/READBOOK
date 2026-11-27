"""Bước 5: PowerPoint xuất PPTX -> PDF. PowerPoint giả là một lệnh python thay cho powershell."""
import os
import sys
import time
from pathlib import Path

import pytest

from slide import pdf
from utils.bookdir import Book
from utils.runlog import RunLog

PY = sys.executable


def fakeCommand(body: str):
    """psCommand giả: chạy `body` với tmp (file PDF tạm), pidf (file PID), src (PPTX)."""
    head = "import sys, pathlib, time; tmp, pidf, src = (pathlib.Path(a) for a in sys.argv[1:4])\n"

    def cmd(src, tmp, pid_file):
        return [PY, "-c", head + body, str(tmp), str(pid_file), str(src)]
    return cmd


@pytest.fixture
def ppt(monkeypatch, tmp_path):
    """PowerPoint giả: có cài, không chạy sẵn, không có cửa sổ, process có từ trước (không phải PID dùng lại); ghi lại
    các PID bị tắt. Khoá xuất PDF trong tmp_path."""
    state = {"killed": [], "running": [], "window": False}
    monkeypatch.setattr(pdf, "findPowerPoint", lambda: Path("POWERPNT.EXE"))
    monkeypatch.setattr(pdf, "running", lambda: list(state["running"]))
    monkeypatch.setattr(pdf, "killPid", lambda pid: state["killed"].append(pid))
    monkeypatch.setattr(pdf, "hasWindow", lambda pid: state["window"])
    monkeypatch.setattr(pdf, "startedAt", lambda pid: 0.0)
    monkeypatch.setattr(pdf, "EXIT_WAIT", 0.5)
    monkeypatch.setattr(pdf, "LOCK", tmp_path / "powerpoint.lock")
    return state


def deck(tmp_path: Path) -> tuple[Path, Path]:
    src = tmp_path / "slide" / "pptx" / "Bk_01.pptx"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"pptx")
    return src, tmp_path / "slide" / "pdf" / "Bk_01.pdf"


def test_convert_writes_tmp_then_renames(tmp_path, monkeypatch, ppt):
    src, out = deck(tmp_path)
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("pidf.write_text('4321'); tmp.write_bytes(b'%PDF-fake')"))
    assert pdf.convert(src, out).startswith("xong")
    assert out.read_bytes() == b"%PDF-fake"
    assert list(out.parent.glob("*.tmp.pdf")) == [] and not (out.parent / pdf.PID_NAME).exists()


def test_busy_powerpoint_is_not_touched(tmp_path, monkeypatch, ppt):
    src, out = deck(tmp_path)
    marker = tmp_path / "ran"
    monkeypatch.setattr(pdf, "psCommand", fakeCommand(f"pathlib.Path(r'{marker}').touch()"))
    ppt["running"] = [4242]
    ppt["window"] = True                                 # the user's PowerPoint, on screen
    with pytest.raises(pdf.PdfError, match="PowerPoint đang mở"):
        pdf.convert(src, out)
    assert not marker.exists() and ppt["killed"] == [] and not out.exists()


def test_timeout_kills_only_own_pid(tmp_path, monkeypatch, ppt):
    src, out = deck(tmp_path)
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("pidf.write_text('777'); time.sleep(30)"))
    with pytest.raises(pdf.PdfError, match="giây"):
        pdf.convert(src, out, timeout=2)
    assert ppt["killed"] == [777] and not out.exists()


def test_normal_finish_never_kills(tmp_path, monkeypatch, ppt):
    """Xong bình thường mà PowerPoint của mình chưa tắt (người dùng vừa mở file trong đó): chờ, không tắt."""
    src, out = deck(tmp_path)
    calls = {"n": 0}

    def running():
        calls["n"] += 1
        return [] if calls["n"] == 1 else [778]
    monkeypatch.setattr(pdf, "running", running)
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("pidf.write_text('778'); tmp.write_bytes(b'%PDF')"))
    pdf.convert(src, out)
    assert ppt["killed"] == [] and out.is_file()


def test_pid_file_gone_before_waiting(tmp_path, monkeypatch, ppt):
    """After a normal finish the PID is forgotten first, then we wait: a Stop during the wait must find nothing to kill."""
    src, out = deck(tmp_path)
    seen = []

    def running():
        if not seen and not (out.parent / pdf.PID_NAME).exists() and not out.exists():
            seen.append("busy-check")
            return []
        seen.append((out.parent / pdf.PID_NAME).exists())
        return [778]
    monkeypatch.setattr(pdf, "running", running)
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("pidf.write_text('778'); tmp.write_bytes(b'%PDF')"))
    pdf.convert(src, out)
    assert seen[0] == "busy-check" and len(seen) > 1 and not any(seen[1:])


def test_timeout_spares_a_powerpoint_with_a_window(tmp_path, monkeypatch, ppt):
    """The user opened a file inside our PowerPoint (single instance): it now has a window, so it is never killed."""
    src, out = deck(tmp_path)
    ppt["window"] = True
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("pidf.write_text('779'); time.sleep(30)"))
    with pytest.raises(pdf.PdfError, match="cửa sổ"):
        pdf.convert(src, out, timeout=2)
    assert ppt["killed"] == []


def test_script_busy_code_means_powerpoint_open(tmp_path, monkeypatch, ppt):
    """Exit code 3 from the script: PowerPoint turned out to be the user's (visible) — reported as BUSY."""
    src, out = deck(tmp_path)
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("sys.exit(3)"))
    with pytest.raises(pdf.PdfError, match="PowerPoint đang mở"):
        pdf.convert(src, out)


def test_two_exports_never_overlap(tmp_path, monkeypatch, ppt):
    """Both queue lanes (or the command line) may reach step 5 at once; PowerPoint is one instance: one at a time."""
    import threading

    log = tmp_path / "times.txt"
    body = (f"import time as t; f = open(r'{log}', 'a'); f.write(f'S {{t.time()}}\\n'); f.flush(); t.sleep(1); "
            f"f.write(f'E {{t.time()}}\\n'); f.close(); tmp.write_bytes(b'%PDF')")
    monkeypatch.setattr(pdf, "psCommand", fakeCommand(body))
    src, _ = deck(tmp_path)
    outs = [tmp_path / "a" / "A_01.pdf", tmp_path / "b" / "B_01.pdf"]
    errors = []

    def go(out):
        try:
            pdf.convert(src, out)
        except Exception as exc:          # noqa: BLE001 - reported below
            errors.append(exc)
    threads = [threading.Thread(target=go, args=(o,)) for o in outs]
    for th in threads:
        th.start()
    for th in threads:
        th.join(30)
    assert errors == [] and all(o.is_file() for o in outs)
    marks = [line.split() for line in log.read_text().splitlines()]
    assert [m[0] for m in marks] == ["S", "E", "S", "E"]                # never two exports at the same time
    assert not pdf.LOCK.exists()


def test_stale_lock_is_taken_over(tmp_path, monkeypatch, ppt):
    src, out = deck(tmp_path)
    pdf.LOCK.write_text("99999999")                                     # owner long gone (server killed mid-export)
    monkeypatch.setattr(pdf, "LOCK_WAIT", 1)
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("tmp.write_bytes(b'%PDF')"))
    assert pdf.convert(src, out).startswith("xong")


def test_failure_message(tmp_path, monkeypatch, ppt):
    src, out = deck(tmp_path)
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("sys.stderr.buffer.write('Không mở được file'.encode('utf-8')); sys.exit(1)"))
    with pytest.raises(pdf.PdfError, match="Không mở được file"):
        pdf.convert(src, out)
    assert not out.exists()


def book(tmp_path: Path) -> Book:
    return Book("Bk", "pdf", tmp_path / "Bk.pdf", tmp_path, {"01": [1, 2]})


def test_pdf_book_skips_fresh_redoes_stale(tmp_path, monkeypatch, ppt):
    bk = book(tmp_path)
    src, out = deck(tmp_path)
    out.parent.mkdir(parents=True)
    out.write_bytes(b"%PDF-old")
    os.utime(src, (time.time() - 100, time.time() - 100))
    calls = []
    monkeypatch.setattr(pdf, "convert", lambda s, o: calls.append(o.name) or "xong")
    with RunLog(5, "Bk", echo=False, log_dir=tmp_path / "logs", kind="slide") as log:
        assert pdf.pdfBook(bk, ["01"], False, log) == []
        assert calls == []                                   # PDF mới hơn PPTX: bỏ qua
        os.utime(src, None)
        os.utime(out, (time.time() - 100, time.time() - 100))
        assert pdf.pdfBook(bk, ["01"], False, log) == []
        assert calls == ["Bk_01.pdf"]                        # PPTX được dựng lại sau PDF: xuất lại


def test_no_powerpoint(tmp_path, monkeypatch, ppt):
    bk = book(tmp_path)
    deck(tmp_path)
    monkeypatch.setattr(pdf, "findPowerPoint", lambda: None)
    with RunLog(5, "Bk", echo=False, log_dir=tmp_path / "logs", kind="slide") as log:
        assert pdf.pdfBook(bk, ["01"], False, log) == ["01"]
    assert "chưa có PowerPoint" in (tmp_path / "logs" / "slide5.log").read_text(encoding="utf-8")
    bk.pdfPath("01").parent.mkdir(parents=True, exist_ok=True)
    bk.pdfPath("01").write_bytes(b"%PDF")                    # PDF đã có và mới: không cần PowerPoint
    with RunLog(5, "Bk", echo=False, log_dir=tmp_path / "logs", kind="slide") as log:
        assert pdf.pdfBook(bk, ["01"], False, log) == []


def test_kill_owned_spares_a_powerpoint_with_a_window(tmp_path, ppt):
    pid_file = tmp_path / pdf.PID_NAME
    pid_file.write_text("560")
    ppt["window"] = True
    assert pdf.killOwned(pid_file) is False and ppt["killed"] == []


def test_kill_owned_ignores_old_pid_file(tmp_path, ppt):
    pid_file = tmp_path / pdf.PID_NAME
    pid_file.write_text("555")
    os.utime(pid_file, (time.time() - 3600, time.time() - 3600))
    assert pdf.killOwned(pid_file, since=time.time() - 60) is False     # của lần chạy trước: không tắt
    assert ppt["killed"] == []
    pid_file.write_text("556")
    assert pdf.killOwned(pid_file, since=time.time() - 60) is True
    assert ppt["killed"] == [556] and not pid_file.exists()
    assert pdf.killOwned(pid_file) is False                              # không có file: không làm gì


def test_script_never_quits_a_powerpoint_in_use():
    text = pdf.SCRIPT.read_text(encoding="ascii")                         # PowerShell 5.1 đọc .ps1 không BOM theo ANSI
    guard = text.index("Presentations.Count -eq 0")
    assert guard < text.index("$app.Quit()")
    assert "SaveAs($Out, 32)" in text and "$PidFile" in text
    visible = text.index("$app.Visible")
    assert visible < text.index("WriteAllText($PidFile") and "$code = 3" in text   # a visible PowerPoint is the user's


@pytest.mark.skipif(os.environ.get("READBOOK_REAL_PPT") != "1", reason="chạy PowerPoint thật: đặt READBOOK_REAL_PPT=1")
def test_real_powerpoint_export(tmp_path):
    import pymupdf
    from pptx import Presentation

    if pdf.findPowerPoint() is None or pdf.running():
        pytest.skip("không có PowerPoint, hoặc PowerPoint đang mở")
    prs = Presentation()
    for text in ("Một", "Hai"):
        prs.slides.add_slide(prs.slide_layouts[0]).shapes.title.text = text
    src = tmp_path / "pptx" / "Bk_01.pptx"
    src.parent.mkdir()
    prs.save(src)
    out = tmp_path / "pdf" / "Bk_01.pdf"
    assert pdf.convert(src, out).startswith("xong")
    assert out.read_bytes()[:4] == b"%PDF"
    with pymupdf.open(out) as doc:
        assert doc.page_count == 2
    assert not pdf.running()                                             # PowerPoint của mình đã tắt


def test_hidden_powerpoint_says_how_to_clear_it(tmp_path, monkeypatch, ppt):
    """A PowerPoint without any window (left by an export cut short) is not "open": the message says so and how to
    end it, instead of asking to close a PowerPoint nobody can see. It is still never killed."""
    src, out = deck(tmp_path)
    monkeypatch.setattr(pdf, "psCommand", fakeCommand("tmp.write_bytes(b'%PDF')"))
    ppt["running"] = [4242]
    with pytest.raises(pdf.PdfError, match="chạy ngầm") as err:
        pdf.convert(src, out)
    assert "Task Manager" in str(err.value) and ppt["killed"] == []
    ppt["window"] = True                                 # a PowerPoint the user can see: the usual message
    with pytest.raises(pdf.PdfError, match="PowerPoint đang mở"):
        pdf.convert(src, out)


def test_leftover_pid_file_ends_our_own_orphan(tmp_path, monkeypatch, ppt):
    """The server was closed in the middle of an export: its PowerPoint (PID still in the pid file, no window) is
    ended at the next step-5 run instead of blocking it."""
    bk = book(tmp_path)
    src, out = deck(tmp_path)
    (out.parent).mkdir(parents=True, exist_ok=True)
    (out.parent / pdf.PID_NAME).write_text("5151", encoding="ascii")
    ppt["running"] = [5151]
    monkeypatch.setattr(pdf, "convert", lambda s, o: "xong")
    with RunLog(5, "Bk", echo=False, log_dir=tmp_path / "logs", kind="slide") as log:
        pdf.pdfBook(bk, ["01"], False, log)
    assert ppt["killed"] == [5151] and not (out.parent / pdf.PID_NAME).exists()
    ppt["killed"].clear()
    (out.parent / pdf.PID_NAME).write_text("5151", encoding="ascii")
    ppt["window"] = True                                 # someone works in it now: left alone
    with RunLog(5, "Bk", echo=False, log_dir=tmp_path / "logs", kind="slide") as log:
        pdf.pdfBook(bk, ["01"], False, log)
    assert ppt["killed"] == []


def test_pid_reused_by_a_later_powerpoint_is_spared(tmp_path, monkeypatch, ppt):
    """The PID in an old pid file may now belong to a PowerPoint the user started later (PID reuse): a process that
    started after the pid file was written is not ours and is never ended."""
    pid_file = tmp_path / pdf.PID_NAME
    pid_file.write_text("6161", encoding="ascii")
    ppt["running"] = [6161]
    written = pid_file.stat().st_mtime
    monkeypatch.setattr(pdf, "startedAt", lambda pid: written + 3600)                    # started an hour later
    assert pdf.killOwned(pid_file) is False and ppt["killed"] == []


def test_leftover_cleanup_waits_for_the_export_lock(tmp_path, monkeypatch, ppt):
    """Another export (another lane, or the command line) holds the PowerPoint lock: the start-of-run cleanup does not
    touch any PowerPoint — the windowless one may be that export's own."""
    import os
    bk = book(tmp_path)
    src, out = deck(tmp_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    (out.parent / pdf.PID_NAME).write_text("5252", encoding="ascii")
    ppt["running"] = [5252]
    pdf.LOCK.write_text(str(os.getpid()), encoding="ascii")            # held by a live process
    monkeypatch.setattr(pdf, "LOCK_WAIT", 0.5)
    monkeypatch.setattr(pdf, "convert", lambda s, o: "xong")
    with RunLog(5, "Bk", echo=False, log_dir=tmp_path / "logs", kind="slide") as log:
        pdf.pdfBook(bk, ["01"], False, log)
    assert ppt["killed"] == []
