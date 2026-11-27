"""Lệnh chạy translate/pipeline.py cho một lượt dịch của hàng đợi."""
from pathlib import Path

import pytest

from translate.command import buildCommand
from translate.workspace import BookCfg, Chapter, writeBook
from utils.config import ConfigError


def test_build_command(tmp_path):
    folder = tmp_path / "2024" / "X"
    writeBook(folder, BookCfg("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf", {},
                              [Chapter("01", pages=[1, 2]), Chapter("02", pages=[3, 4])]))
    cmd = buildCommand(folder, "21", ["02"], "claude", {"columns": 2, "ocr": True, "overwrite": True, "timeout": 60},
                       python="py")
    assert cmd[0] == "py" and cmd[1].endswith(str(Path("src/code/translate/pipeline.py")))
    assert cmd[2:] == ["-i", str(folder), "-s", "12", "-m", "claude", "-p", "02", "-c", "2", "--ocr", "--overwrite",
                       "--timeout", "60"]
    for steps, keys, model, opts in (("5", [], "codex", {}), ("", [], "codex", {}), ("1", [], "gpt", {}),
                                     ("1", ["99"], "codex", {}), ("1", [], "codex", {"columns": 9}),
                                     ("1", [], "codex", {"limit": 0}), ("1", [], "codex", {"rm": True})):
        with pytest.raises(ConfigError):
            buildCommand(folder, steps, keys, model, opts)
