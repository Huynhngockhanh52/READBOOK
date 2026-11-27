"""Chạy test JavaScript của bộ hiển thị markdown (tests/web/*.test.mjs) bằng Node, nếu máy có Node."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(shutil.which("node") is None, reason="máy không có Node.js")
def test_markdown_renderer():
    res = subprocess.run(["node", "--test", "tests/web/*.test.mjs"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", cwd=ROOT, timeout=120)
    assert res.returncode == 0, res.stdout[-3000:] + res.stderr[-2000:]
