"""Đổi tên một cuốn (services/rename.py): file trong BOOKS, database, file tóm tắt, mục lục, lộ trình, sổ tay / Index /
trang học của Terminology đi theo; quét lại không coi là sách mới; tên trùng hoặc sai thì không đổi gì."""
import json

import pytest

from app.errors import InvalidInput
from management.repositories import books as books_repo
from management.services import rename, scanner, summary, tocedit
from management.services.startup import prepare
from terminology.db import openDb
from terminology.merge import mergeAll
from terminology.paths import TermPaths

OLD, NEW = "Black Hat Bash (2024)", "Bash Hacking (2024)"


def lib(con, settings):
    prepare(con, settings)
    bash = books_repo.find_by_stem(con, OLD)["id"]
    text = summary.renderMd(OLD, {"fields": [], "level": "", "tags": [], "summary": "Về Bash.", "learn": ""}, by="ban")
    summary.mdPath(settings, OLD).parent.mkdir(parents=True, exist_ok=True)
    summary.mdPath(settings, OLD).write_text(text, encoding="utf-8")
    books_repo.update(con, bash, meta_by="ban", meta_hash=summary.textHash(text))
    con.commit()
    tocedit.saveDraft(settings, OLD, [], "")
    folder = settings.data_dir / "paths"
    folder.mkdir(exist_ok=True)
    (folder / "Offensive Security - Penetration Testing.md").write_text(
        f"---\nfield: Offensive Security/Penetration Testing\nby: ban\n---\n\n## Lộ trình\n- {OLD} -> Malware Data Science (2018)\n", encoding="utf-8")
    p = TermPaths(settings.term_dir).make()
    (p.notes / f"{OLD}.md").write_text(f"---\nbook_id: {OLD}\n---\n\n## Chapter 1\n", encoding="utf-8")
    (p.index / f"{OLD}.json").write_text(json.dumps({"version": 1, "src_mtime": 1.0, "how": "pdf", "figures": [],
        "entries": [{"name": "bash", "page_pdf": 1, "page_label": 2, "chapter": "Chapter 1", "parent": None, "see": []}]}), encoding="utf-8")
    mergeAll(p)
    (p.terms / "abc.md").write_text("---\nkey: abc\nname: bash\n---\n\n## Đọc trong sách\n\n- **Black Hat Bash** · tr. 2\n", encoding="utf-8")
    return bash, p


def test_rename_moves_everything_and_a_rescan_finds_nothing_new(con, settings):
    bash, p = lib(con, settings)
    rep = rename.renameBook(con, settings, bash, NEW)
    book = books_repo.get_for_api(con, bash)
    assert book["stem"] == NEW and book["title"] == "Bash Hacking" and book["year"] == 2024
    assert {f["filename"] for f in book["files"]} == {f"{NEW}.pdf", f"{NEW}.epub"}
    assert (settings.sources_dir / f"{NEW}.pdf").is_file() and not (settings.sources_dir / f"{OLD}.pdf").exists()
    md = summary.mdPath(settings, NEW).read_text(encoding="utf-8")
    assert f"stem: {NEW}\n" in md and "by: ban" in md and not summary.mdPath(settings, OLD).exists()
    assert summary.importAll(con, settings)["imported"] == 0
    assert tocedit.tocFile(settings, NEW).is_file() and f"book_id: {NEW}" in tocedit.tocFile(settings, NEW).read_text(encoding="utf-8")
    assert f"- {NEW} -> Malware Data Science (2018)" in (settings.data_dir / "paths" / "Offensive Security - Penetration Testing.md").read_text(encoding="utf-8")
    assert f"book_id: {NEW}" in (p.notes / f"{NEW}.md").read_text(encoding="utf-8") and (p.index / f"{NEW}.json").is_file()
    assert "**Bash Hacking**" in (p.terms / "abc.md").read_text(encoding="utf-8")
    with openDb(p.db_file) as tcon:
        assert {r[0] for r in tcon.execute("SELECT DISTINCT book FROM mentions")} == {NEW}
    sync = scanner.sync(con, settings)
    assert sync.added == 0 and sync.removed == 0
    assert rep["files"] == 2


def test_bad_or_taken_names_change_nothing(con, settings):
    bash, _ = lib(con, settings)
    for bad in ("Malware Data Science (2018)", "a/b (2024)", "  ", "Bash Hacking"):
        with pytest.raises(InvalidInput):
            rename.renameBook(con, settings, bash, bad)
    assert books_repo.get_for_api(con, bash)["stem"] == OLD and (settings.sources_dir / f"{OLD}.pdf").is_file()
