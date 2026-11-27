"""Lệnh của một lượt Pipeline (chạy trọn một cuốn): kiểm tra tham số lúc xếp hàng, không bao giờ làm lại."""
import pytest

from pipeline.command import buildCommand
from translate.workspace import BookCfg, Chapter, writeBook
from utils.config import ConfigError


@pytest.fixture
def folder(tmp_path):
    path = tmp_path / "2024" / "X"
    writeBook(path, BookCfg("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf", {},
                            [Chapter("01", "Một", pages=[1, 2]), Chapter("02", "Hai", pages=[3, 4])]))
    return path


def test_command_shape(folder):
    cmd = buildCommand(folder, ["01"], "claude", {"columns": 2, "ocr": True, "review": "wait", "slide_model": "codex",
                                                  "template": "base_red", "pdf": False}, python="py")
    assert cmd[0] == "py" and cmd[1].replace("\\", "/").endswith("src/code/pipeline/run.py")
    assert cmd[2:] == ["-i", str(folder), "-m", "claude", "-p", "01", "-c", "2", "--ocr", "--review", "wait",
                       "--slide-model", "codex", "-t", "base_red", "--no-pdf"]
    assert "--overwrite" not in cmd


def test_command_defaults(folder):
    cmd = buildCommand(folder, [], "codex", {}, python="py")
    assert cmd[2:] == ["-i", str(folder), "-m", "codex", "--review", "skip", "--slide-model", "codex"]


@pytest.mark.parametrize("keys, model, options", [
    ([], "codex", {"review": "maybe"}),
    ([], "codex", {"slide_model": "gpt"}),
    ([], "codex", {"template": "nope"}),
    ([], "codex", {"columns": 5}),
    ([], "codex", {"ocr": "yes"}),
    ([], "codex", {"pdf": 1}),
    ([], "codex", {"overwrite": True}),
    (["09"], "codex", {}),
    ([], "gpt", {}),
])
def test_command_rejects(folder, keys, model, options):
    with pytest.raises(ConfigError):
        buildCommand(folder, keys, model, options)


def test_epub_rejects_ocr_and_columns(tmp_path):
    path = tmp_path / "2024" / "E"
    writeBook(path, BookCfg("E", "E (2024)", "BOOKS/E (2024).epub", "epub", {}, [Chapter("01", "Một", spine=3)]))
    for options in ({"ocr": True}, {"columns": 2}):
        with pytest.raises(ConfigError):
            buildCommand(path, [], "codex", options)
    assert buildCommand(path, [], "codex", {"ocr": False}, python="py")[2:6] == ["-i", str(path), "-m", "codex"]
