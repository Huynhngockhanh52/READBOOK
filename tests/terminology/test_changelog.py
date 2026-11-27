"""Terminology, task 2: the change log (one line per change, one file per month, newest first when read)."""
from datetime import datetime

from terminology.changelog import logChange, readLog
from terminology.paths import TermPaths


def test_append_and_read_newest_first(tmp_path):
    p = TermPaths(tmp_path).make()
    line = logChange(p, "notes", "Book A", "Ch.3", "x [abc]", "status: NON → CHUA", when=datetime(2026, 11, 27, 21, 4, 12))
    assert line == "2026-11-27 21:04:12  notes  Book A  Ch.3  x [abc]  status: NON → CHUA"
    logChange(p, "merge", "rag → retrievalaugmentedgeneration", "GỘP", when=datetime(2026, 12, 1, 8, 0, 0))
    assert (p.logs / "changes-2026-11.log").read_text(encoding="utf-8") == line + "\n"
    rows = readLog(p)
    assert rows[0].startswith("2026-12-01") and len(rows) == 2


def test_search_ignores_accents_and_case(tmp_path):
    p = TermPaths(tmp_path).make()
    logChange(p, "notes", "Sách Đầu", "THÊM MỤC", when=datetime(2026, 11, 2, 9, 0, 0))
    logChange(p, "merge", "a → b", "GỘP", when=datetime(2026, 11, 3, 9, 0, 0))
    assert readLog(p, q="gop") == ["2026-11-03 09:00:00  merge  a → b  GỘP"]
    assert len(readLog(p, q="sach dau")) == 1


def test_limit_and_empty(tmp_path):
    p = TermPaths(tmp_path).make()
    assert readLog(p) == []
    for i in range(5):
        logChange(p, "notes", f"n{i}", when=datetime(2026, 11, 1, 9, 0, i))
    assert [r[-2:] for r in readLog(p, limit=2)] == ["n4", "n3"]
