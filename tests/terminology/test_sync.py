"""Terminology, task 4: terminology.db and notebook sync (fill keys, mentions source='note', change log, snapshot)."""
import shutil

from terminology.changelog import readLog
from terminology.db import openDb
from terminology.keys import termKey
from terminology.paths import TermPaths
from terminology.sync import syncNotes

NOTE = """---
book_id: Book A (2024)
---
## Ch.3 · Attention

### attention
- page: 74
- status: NON
- definition: nhìn sang từ khác

### token
- page: 80
- definition: abc

## Ch.4 · Classification

### zero-shot
- page: 90
"""


def setup(tmp_path, text=NOTE):
    p = TermPaths(tmp_path).make()
    (p.notes / "Book A (2024).md").write_text(text, encoding="utf-8")
    return p, openDb(p.db_file)


def rows(con):
    return [tuple(r) for r in con.execute("select key, book, chapter, page, source, parent, status from mentions order by key")]


def test_sync_inserts_mentions_and_fills_keys(tmp_path):
    p, con = setup(tmp_path)
    rep = syncNotes(p, con)
    assert rep == {"changed": ["Book A (2024)"], "errors": []}
    text = (p.notes / "Book A (2024).md").read_text(encoding="utf-8")
    assert f"- key: {termKey('attention')}" in text and f"- key: {termKey('zero-shot')}" in text
    got = {r[0]: r for r in rows(con)}
    assert got[termKey("attention")] == (termKey("attention"), "Book A (2024)", "Ch.3 · Attention", 74, "note", None, "NON")
    assert got[termKey("zero-shot")][2] == "Ch.4 · Classification"
    assert con.execute("select name from terms where key=?", (termKey("token"),)).fetchone()[0] == "token"
    assert sum("THÊM MỤC" in line for line in readLog(p)) == 3


def test_sync_skips_unchanged_file(tmp_path):
    p, con = setup(tmp_path)
    syncNotes(p, con)
    assert syncNotes(p, con)["changed"] == []
    assert syncNotes(p, con, only=["Book A (2024)"])["changed"] == ["Book A (2024)"]   # forced


def test_sync_logs_field_change_and_delete_with_old_definition(tmp_path):
    p, con = setup(tmp_path)
    syncNotes(p, con)
    f = p.notes / "Book A (2024).md"
    text = f.read_text(encoding="utf-8").replace("- status: NON", "- status: chua")
    start = text.index("### token")
    text = text[:start] + text[text.index("## Ch.4"):]
    f.write_text(text, encoding="utf-8")
    syncNotes(p, con)
    log = readLog(p)
    assert any("attention" in x and "status: NON → CHUA" in x for x in log)
    assert any("token" in x and 'XOÁ MỤC (definition cũ: "abc")' in x for x in log)
    assert termKey("token") not in [r[0] for r in rows(con)]


def test_sync_rename_hint(tmp_path):
    p, con = setup(tmp_path)
    syncNotes(p, con)
    f = p.notes / "Book A (2024).md"
    text = f.read_text(encoding="utf-8").replace("### attention\n", "### attention mechanism\n")
    text = text.replace(f"- key: {termKey('attention')}", "- key:")
    f.write_text(text, encoding="utf-8")
    syncNotes(p, con)
    hint = [x for x in readLog(p) if "ĐỔI TÊN?" in x]
    assert len(hint) == 1 and "attention" in hint[0] and "attention mechanism" in hint[0]
    assert not any("XOÁ MỤC" in x for x in readLog(p))


def test_duplicate_key_logged(tmp_path):
    p, con = setup(tmp_path, NOTE + "\n### Attention\n- page: 99\n")
    syncNotes(p, con)
    assert any("TRÙNG KEY" in x for x in readLog(p))
    assert len([r for r in rows(con) if r[0] == termKey("attention")]) == 1


def test_db_rebuild_from_files(tmp_path):
    p, con = setup(tmp_path)
    syncNotes(p, con)
    before = rows(con)
    con.close()
    p.db_file.unlink()
    shutil.rmtree(p.snaps)
    con = openDb(p.db_file)
    syncNotes(p, con)
    assert rows(con) == before


def test_deleted_notebook_drops_its_rows(tmp_path):
    p, con = setup(tmp_path)
    syncNotes(p, con)
    (p.notes / "Book A (2024).md").unlink()
    syncNotes(p, con)
    assert rows(con) == []
    assert any("XOÁ SỔ" in x for x in readLog(p))


def test_crlf_and_bom_survive_key_fill(tmp_path):
    p = TermPaths(tmp_path).make()
    f = p.notes / "W.md"
    src = "\ufeff## C\r\n\r\n### token\r\n- page: 3\r\n- definition: a\r\n  b\r\n"
    f.write_bytes(src.encode("utf-8"))
    syncNotes(p, openDb(p.db_file))
    want = src.replace("### token\r\n", f"### token\r\n- key: {termKey('token')}\r\n")
    assert f.read_bytes() == want.encode("utf-8")


def test_deleted_notebook_logs_old_definitions(tmp_path):
    p, con = setup(tmp_path)
    syncNotes(p, con)
    (p.notes / "Book A (2024).md").unlink()
    syncNotes(p, con)
    assert any('XOÁ MỤC (definition cũ: "abc")' in x for x in readLog(p))


def test_cleared_category_clears_the_term(tmp_path):
    p, con = setup(tmp_path, NOTE.replace("- status: NON\n", "- status: NON\n- category: Nhóm X\n"))
    syncNotes(p, con)
    assert con.execute("SELECT category FROM terms WHERE key = ?", (termKey("attention"),)).fetchone()[0] == "Nhóm X"
    f = p.notes / "Book A (2024).md"
    f.write_text(f.read_text(encoding="utf-8").replace("- category: Nhóm X", "- category:"), encoding="utf-8")
    syncNotes(p, con)
    assert con.execute("SELECT category FROM terms WHERE key = ?", (termKey("attention"),)).fetchone()[0] is None
