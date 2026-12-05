"""Mục lục duyệt được (management/services/tocedit.py): bookmark gốc → cây sửa được, Tự sửa kiểu Packt, file
data/management/toc/<stem>.md (nháp / đã duyệt), hash chống ghi đè, bản đã duyệt cho chỗ khác dùng."""
import pytest

from management.services import tocedit as t

PACKT = [[1, "Cover", 1], [1, "Preface", 5], [1, "What this book covers", 6], [1, "1", 9], [1, "Claude Code as an Agent Framework", 9],
         [1, "From Command-Line assistant", 11], [1, "Summary", 30], [1, "2", 33], [1, "Learning From the Past", 33], [1, "Why AI needs Memory", 35],
         [1, "Afterword", 290], [1, "Other Books You May Enjoy", 300]]


def test_from_bookmarks_keeps_levels_up_to_three():
    items = t.fromBookmarks([[1, "Part I", 1], [2, "Ch 1", 3], [3, "1.1", 4], [4, "deep", 5]])
    assert [(i.level, i.kind, i.title, i.page) for i in items] == [(1, "chuong", "Part I", 1), (2, "muc", "Ch 1", 3), (3, "muc", "1.1", 4), (3, "muc", "deep", 5)]


def test_flat_or_numbered_bookmarks_are_bad():
    assert t.isBad(PACKT)
    assert t.isBad([])
    assert t.isBad([[1, "A", 1], [1, "B", 2], [1, "C", 3], [1, "D", 4]])          # one level only
    assert not t.isBad([[1, "Ch 1", 1], [2, "1.1", 2], [1, "Ch 2", 5]])


def test_autofix_packt_layout():
    got = [(i.level, i.kind, i.title, i.page) for i in t.autofix(t.fromBookmarks(PACKT))]
    assert got == [
        (1, "bo_qua", "Cover", 1), (1, "bo_qua", "Preface", 5), (2, "bo_qua", "What this book covers", 6),
        (1, "chuong", "1. Claude Code as an Agent Framework", 9), (2, "muc", "From Command-Line assistant", 11), (2, "muc", "Summary", 30),
        (1, "chuong", "2. Learning From the Past", 33), (2, "muc", "Why AI needs Memory", 35),
        (1, "phu_luc", "Afterword", 290), (1, "bo_qua", "Other Books You May Enjoy", 300)]


def test_render_parse_round_trip():
    items = [t.Item(1, "chuong", "1. Ten | with bar", 3), t.Item(2, "muc", "No page", None), t.Item(3, "bo_qua", "Deep", 12)]
    text = t.render({"book_id": "X (2026)", "status": "draft", "approved_at": ""}, items)
    meta, back = t.parse(text)
    assert meta["status"] == "draft" and meta["book_id"] == "X (2026)"
    assert back == items


def test_draft_approve_unapprove(settings):
    raw = PACKT
    stem = "The Claude Code Operating Model (2026)"
    first = t.readToc(settings, stem, raw)
    assert first["state"] == "bad" and first["hash"] == "" and len(first["items"]) == len(raw)
    items = t.autofix(t.fromBookmarks(raw))
    saved = t.saveDraft(settings, stem, items, first["hash"])
    assert saved["state"] == "draft" and t.tocFile(settings, stem).is_file()
    with pytest.raises(t.StaleFile):
        t.saveDraft(settings, stem, items, "not-the-hash")
    ok = t.setApproved(settings, stem, saved["hash"], True)
    assert ok["state"] == "approved" and ok["approved_at"]
    assert [i.title for i in t.approvedItems(settings, stem)][:4] == ["Cover", "Preface", "What this book covers", "1. Claude Code as an Agent Framework"]
    assert t.chapters(t.approvedItems(settings, stem)) == ["1. Claude Code as an Agent Framework", "2. Learning From the Past", "Afterword"]
    back = t.setApproved(settings, stem, ok["hash"], False)
    assert back["state"] == "draft" and t.approvedItems(settings, stem) is None


def test_state_without_file(settings):
    assert t.stateOf(settings, "Nice (2024)", [[1, "Ch 1", 1], [2, "1.1", 2]]) == "new"
    assert t.stateOf(settings, "Flat (2024)", PACKT) == "bad"


def test_saving_bad_input_is_refused(settings):
    with pytest.raises(ValueError):
        t.saveDraft(settings, "X (2024)", [t.Item(4, "muc", "too deep", 1)], "")
    with pytest.raises(ValueError):
        t.saveDraft(settings, "X (2024)", [t.Item(1, "weird", "kind", 1)], "")
    with pytest.raises(ValueError):
        t.saveDraft(settings, "../escape", [t.Item(1, "muc", "a", 1)], "")


def test_an_empty_table_of_contents_cannot_be_approved(settings):
    stem = "Empty (2026)"
    saved = t.saveDraft(settings, stem, [], "")
    with pytest.raises(ValueError):
        t.setApproved(settings, stem, saved["hash"], True)
    assert t.approvedItems(settings, stem) is None
