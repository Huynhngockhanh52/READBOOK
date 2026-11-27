"""pipeline/run.py: dịch → duyệt (chờ hay không) → slide, trong một lượt; mã thoát theo luật của hàng đợi."""
import pytest

from pipeline import run
from translate.workspace import BookCfg, Chapter, writeBook
from utils.bookdir import openBook


@pytest.fixture
def folder(tmp_path):
    path = tmp_path / "2024" / "X"
    writeBook(path, BookCfg("X", "X (2024)", str(tmp_path / "X (2024).pdf"), "pdf", {},
                            [Chapter("01", "Một", pages=[1, 2]), Chapter("02", "Hai", pages=[3, 4])]))
    return path


@pytest.fixture
def calls(monkeypatch):
    """Dịch và slide giả: ghi lại argv, trả mã theo kịch bản."""
    log = {"translate": [], "slide": [], "codes": {"translate": 0, "slide": 0}}

    def fake(name):
        def main(argv, rerun=None):
            log[name].append(list(argv))
            return log["codes"][name]
        return main
    monkeypatch.setattr(run, "translate_main", fake("translate"))
    monkeypatch.setattr(run, "slide_main", fake("slide"))
    return log


def approve(folder, key):
    path = openBook(folder).donePath(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"docx")


def test_three_stages_in_order(folder, calls, capsys):
    assert run.main(["-i", str(folder), "-m", "claude", "--slide-model", "codex", "-t", "base_red"]) == 0
    assert calls["translate"] == [["-i", str(folder), "-s", "1234", "-m", "claude"]]
    assert calls["slide"] == [["-i", str(folder), "-s", "12345", "-m", "codex", "-t", "base_red"]]
    out = capsys.readouterr().out
    assert out.index("1/3 Dịch") < out.index("2/3 Duyệt") < out.index("3/3 Slide")


def test_wait_stops_with_missing_chapters(folder, calls, capsys):
    approve(folder, "01")
    assert run.main(["-i", str(folder), "-m", "codex", "--review", "wait"]) == 0
    assert calls["slide"] == []
    out = capsys.readouterr().out
    assert "[CHỜ DUYỆT]" in out and "02" in out.split("[CHỜ DUYỆT]")[1]


def test_wait_all_reviewed_goes_on(folder, calls):
    approve(folder, "01")
    approve(folder, "02")
    assert run.main(["-i", str(folder), "-m", "codex", "--review", "wait"]) == 0
    assert len(calls["slide"]) == 1


def test_wait_counts_only_the_picked_chapters(folder, calls):
    approve(folder, "01")
    assert run.main(["-i", str(folder), "-m", "codex", "-p", "01", "--review", "wait"]) == 0
    assert calls["slide"] == [["-i", str(folder), "-s", "12345", "-m", "codex", "-p", "01"]]


def test_skip_goes_on_without_done(folder, calls):
    assert run.main(["-i", str(folder), "-m", "codex", "--review", "skip"]) == 0
    assert len(calls["slide"]) == 1
    assert not openBook(folder).done_dir.exists() or not any(openBook(folder).done_dir.iterdir())   # never copies


def test_quota_and_error_stop(folder, calls):
    calls["codes"]["translate"] = 75
    assert run.main(["-i", str(folder), "-m", "codex"]) == 75
    assert calls["slide"] == []
    calls["codes"]["translate"] = 1
    assert run.main(["-i", str(folder), "-m", "codex"]) == 1
    assert calls["slide"] == []
    calls["codes"].update(translate=0, slide=75)
    assert run.main(["-i", str(folder), "-m", "codex"]) == 75


def test_no_pdf_and_keys_and_options_passed(folder, calls):
    assert run.main(["-i", str(folder), "-m", "claude", "-p", "01,02", "-c", "2", "--ocr", "--no-pdf",
                     "--slide-model", "gemini"]) == 0
    assert calls["translate"] == [["-i", str(folder), "-s", "1234", "-m", "claude", "-p", "01,02", "-c", "2", "--ocr"]]
    assert calls["slide"] == [["-i", str(folder), "-s", "1234", "-m", "gemini", "-p", "01,02"]]
    assert not any("--overwrite" in a for a in calls["translate"][0] + calls["slide"][0])


def test_bad_folder_is_an_error(tmp_path, calls, capsys):
    assert run.main(["-i", str(tmp_path / "nope"), "-m", "codex"]) == 1
    assert "[LỖI]" in capsys.readouterr().err


def test_parts_already_cut_skip_step_1(folder, calls):
    """Step 1 needs the book file; when every picked chapter is already cut it is left out (the file may have moved)."""
    for key in ("01", "02"):
        path = openBook(folder).partPath(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"%PDF part")
    assert run.main(["-i", str(folder), "-m", "codex"]) == 0
    assert calls["translate"][0][2:4] == ["-s", "234"]


def test_bad_template_fails_before_any_work(folder, calls, capsys):
    assert run.main(["-i", str(folder), "-m", "codex", "-t", "nope"]) == 1
    assert calls["translate"] == [] and "nope" in capsys.readouterr().err


def test_part_keys_with_spaces(folder, calls):
    approve(folder, "01")
    assert run.main(["-i", str(folder), "-m", "codex", "-p", "01, 02", "--review", "wait"]) == 0
    assert calls["translate"][0][-2:] == ["-p", "01,02"] and calls["slide"] == []
