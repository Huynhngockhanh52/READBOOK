"""Sửa cây lĩnh vực trong app (services/fieldedit.py): thêm, đổi tên, chuyển, xoá (chuyển sách), sắp xếp, nhóm/mã/màu
của lĩnh vực gốc. Kiểm hết rồi mới làm; sao lưu; taxonomy.txt; DB; file tóm tắt; file lộ trình; field_style.json."""
import json

import pytest

from app.errors import InvalidInput
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.services import fieldedit, summary
from management.services.startup import prepare

SCRIPTING = "Offensive Security/Penetration Testing/Offensive Scripting"
PENTEST = "Offensive Security/Penetration Testing"
MALWARE = "Malware & Reverse Engineering/Malware Analysis"


def lib(con, settings):
    """The test tree; Black Hat Bash hand-edited (ban) in Offensive Scripting, Malware Data Science (claude) in
    Malware Analysis; a learning path written by hand for the Penetration Testing branch."""
    prepare(con, settings)
    ids = fields_repo.id_by_path(con)
    bash = books_repo.find_by_stem(con, "Black Hat Bash (2024)")["id"]
    mal = books_repo.find_by_stem(con, "Malware Data Science (2018)")["id"]
    for book_id, stem, by, field in ((bash, "Black Hat Bash (2024)", "ban", SCRIPTING), (mal, "Malware Data Science (2018)", "claude", MALWARE)):
        text = summary.renderMd(stem, {"fields": [field], "level": "trung_cap", "tags": ["x"], "summary": "Về sách.", "learn": "- a"}, by=by)
        summary.mdPath(settings, stem).parent.mkdir(parents=True, exist_ok=True)
        summary.mdPath(settings, stem).write_text(text, encoding="utf-8")
        books_repo.set_fields(con, book_id, [ids[field.lower()]], auto=False)
        books_repo.update(con, book_id, meta_by=by, meta_hash=summary.textHash(text))
    con.execute("INSERT INTO path_branches (field_id, by) VALUES (?, 'ban')", (ids[PENTEST.lower()],))
    con.commit()
    folder = settings.data_dir / "paths"
    folder.mkdir(exist_ok=True)
    (folder / "Offensive Security - Penetration Testing.md").write_text(
        f"---\nfield: {PENTEST}\nby: ban\n---\n\n# {PENTEST}\n\n## Lộ trình\n", encoding="utf-8")
    return ids, bash, mal


def paths_of(con, book_id):
    names = fields_repo.paths(con)
    return [names[f] for f in books_repo.get_for_api(con, book_id)["field_ids"]]


def test_rename_rewrites_tree_summaries_and_path_file(con, settings):
    ids, bash, _ = lib(con, settings)
    report = fieldedit.apply(con, settings, [{"op": "rename", "id": ids[PENTEST.lower()], "name": "Pentest"}])
    assert paths_of(con, bash) == ["Offensive Security/Pentest/Offensive Scripting"]
    text = summary.mdPath(settings, "Black Hat Bash (2024)").read_text(encoding="utf-8")
    meta, parts = summary.parseMd(text)
    assert meta["by"] == "ban" and summary.readData(parts)["fields"] == ["Offensive Security/Pentest/Offensive Scripting"]
    assert summary.importAll(con, settings)["imported"] == 0                       # meta_hash follows the file
    folder = settings.data_dir / "paths"
    assert not (folder / "Offensive Security - Penetration Testing.md").exists()
    moved = (folder / "Offensive Security - Pentest.md").read_text(encoding="utf-8")
    assert "field: Offensive Security/Pentest\n" in moved and "# Offensive Security/Pentest\n" in moved
    assert "\n  Pentest\n" in settings.taxonomy_file.read_text(encoding="utf-8")
    assert report["rewritten"] == 1 and report["paths"] == 1
    assert (settings.data_dir / "backup").is_dir() and any(settings.logs_dir.glob("fields-*.log"))


def test_too_deep_or_bad_names_write_nothing(con, settings):
    ids, _, _ = lib(con, settings)
    before = settings.taxonomy_file.read_text(encoding="utf-8")
    web = ids["offensive security/web application security"]
    with pytest.raises(InvalidInput) as err:                    # Penetration Testing has children: 2 + 2 > 3 levels
        fieldedit.apply(con, settings, [{"op": "move", "id": ids[PENTEST.lower()], "parent": web}])
    assert "3 cấp" in str(err.value)
    for bad in ({"op": "rename", "id": web, "name": "A/B"}, {"op": "rename", "id": web, "name": "  "},
                {"op": "rename", "id": web, "name": "penetration testing"}, {"op": "move", "id": web, "parent": web}):
        with pytest.raises(InvalidInput):
            fieldedit.apply(con, settings, [bad])
    assert settings.taxonomy_file.read_text(encoding="utf-8") == before
    assert not (settings.data_dir / "backup").exists()


def test_delete_moves_books_and_needs_a_target(con, settings):
    ids, bash, mal = lib(con, settings)
    with pytest.raises(InvalidInput):                           # Malware Analysis has a book: say where it goes
        fieldedit.apply(con, settings, [{"op": "delete", "id": ids[MALWARE.lower()]}])
    fieldedit.apply(con, settings, [{"op": "delete", "id": ids["malware & reverse engineering"], "to": ids[SCRIPTING.lower()]}])
    assert paths_of(con, mal) == [SCRIPTING]
    assert "Malware" not in settings.taxonomy_file.read_text(encoding="utf-8")
    assert "malware & reverse engineering" not in fields_repo.id_by_path(con)
    assert summary.readData(summary.parseMd(summary.mdPath(settings, "Malware Data Science (2018)").read_text(encoding="utf-8"))[1])["fields"] == [SCRIPTING]


def test_add_move_reorder_and_swap_names(con, settings):
    ids, bash, _ = lib(con, settings)
    agents = ids["ai agents"]
    fieldedit.apply(con, settings, [
        {"op": "add", "ref": "n1", "parent": agents, "name": "Agent Evaluation", "index": 0},
        {"op": "add", "ref": "n2", "parent": "n1", "name": "Benchmarks"},
        {"op": "move", "id": ids["large language models"], "parent": None, "index": 0},
        {"op": "rename", "id": ids["offensive security/penetration testing"], "name": "Web Application Security"},
        {"op": "rename", "id": ids["offensive security/web application security"], "name": "Penetration Testing"},
    ])
    tree = settings.taxonomy_file.read_text(encoding="utf-8")
    assert "AI Agents\n  Agent Evaluation\n    Benchmarks\n  Agent Foundations" in tree
    assert tree.index("Large Language Models") < tree.index("Offensive Security")
    assert paths_of(con, bash) == ["Offensive Security/Web Application Security/Offensive Scripting"]


def test_style_of_top_fields(con, settings):
    ids, _, _ = lib(con, settings)
    fieldedit.apply(con, settings, [{"op": "style", "id": ids["ai agents"], "group": "Agents", "code": "AGT", "color": "#123456"}])
    style = json.loads((settings.data_dir / "field_style.json").read_text(encoding="utf-8"))
    assert style["AI Agents"] == {"code": "AGT", "color": "#123456"}
    assert "[Agents]\nAI Agents\n" in settings.taxonomy_file.read_text(encoding="utf-8")
    assert {r["name"]: r["grp"] for r in fields_repo.list_all(con)}["AI Agents"] == "Agents"
    fieldedit.apply(con, settings, [{"op": "rename", "id": ids["ai agents"], "name": "Agentic AI"}])
    assert "Agentic AI" in json.loads((settings.data_dir / "field_style.json").read_text(encoding="utf-8"))
    for bad in ({"op": "style", "id": ids["ai agents/agent foundations"], "code": "X"}, {"op": "style", "id": ids["ai agents"], "color": "red"}):
        with pytest.raises(InvalidInput):
            fieldedit.apply(con, settings, [bad])


WEB = "Offensive Security/Web Application Security"


def test_swapping_two_branch_names_keeps_both_path_files(con, settings):
    ids, _, _ = lib(con, settings)
    folder = settings.data_dir / "paths"
    (folder / "Offensive Security - Web Application Security.md").write_text(
        f"---\nfield: {WEB}\nby: ban\n---\n\n# {WEB}\n\n## Lộ trình\n- web-only\n", encoding="utf-8")
    fieldedit.apply(con, settings, [{"op": "rename", "id": ids[PENTEST.lower()], "name": "Tmp"},
                                    {"op": "rename", "id": ids[WEB.lower()], "name": "Penetration Testing"},
                                    {"op": "rename", "id": ids[PENTEST.lower()], "name": "Web Application Security"}])
    a = (folder / "Offensive Security - Web Application Security.md").read_text(encoding="utf-8")
    b = (folder / "Offensive Security - Penetration Testing.md").read_text(encoding="utf-8")
    assert f"field: {WEB}\n" in a and "web-only" not in a          # the old Penetration Testing path, renamed
    assert f"field: {PENTEST}\n" in b and "web-only" in b          # the old Web Application Security path, renamed


def test_moving_a_field_into_one_added_in_the_same_batch(con, settings):
    ids, _, _ = lib(con, settings)
    fieldedit.apply(con, settings, [{"op": "add", "ref": "n1", "parent": ids["offensive security"], "name": "Web"},
                                    {"op": "move", "id": ids[WEB.lower()], "parent": "n1"}])
    assert "offensive security/web/web application security" in fields_repo.id_by_path(con)


def test_a_book_in_two_deleted_fields_gets_both_targets(con, settings):
    ids, bash, _ = lib(con, settings)
    books_repo.set_fields(con, bash, [ids[SCRIPTING.lower()], ids[MALWARE.lower()]], auto=False)
    con.commit()
    fieldedit.apply(con, settings, [{"op": "delete", "id": ids[SCRIPTING.lower()], "to": ids["ai agents/agent foundations"]},
                                    {"op": "delete", "id": ids[MALWARE.lower()], "to": ids["large language models"]}])
    assert sorted(paths_of(con, bash)) == ["AI Agents/Agent Foundations", "Large Language Models"]


def test_a_failure_before_commit_leaves_everything_as_it_was(con, settings, monkeypatch):
    ids, bash, _ = lib(con, settings)
    tree_before = settings.taxonomy_file.read_text(encoding="utf-8")
    md = summary.mdPath(settings, "Black Hat Bash (2024)")
    md_before = md.read_text(encoding="utf-8")
    real = fieldedit.stageFile

    def boom(path, text):
        if path == md:
            raise OSError("file is locked")
        return real(path, text)

    monkeypatch.setattr(fieldedit, "stageFile", boom)
    with pytest.raises(OSError):
        fieldedit.apply(con, settings, [{"op": "rename", "id": ids[PENTEST.lower()], "name": "Pentest"}])
    assert paths_of(con, bash) == [SCRIPTING]
    assert settings.taxonomy_file.read_text(encoding="utf-8") == tree_before and md.read_text(encoding="utf-8") == md_before
    folder = settings.data_dir / "paths"
    assert (folder / "Offensive Security - Penetration Testing.md").exists() and not (folder / "Offensive Security - Pentest.md").exists()
    assert not [f for f in settings.data_dir.rglob(".tmp-*")]


def test_names_read_as_comment_or_group_are_refused(con, settings):
    ids, _, _ = lib(con, settings)
    for bad in ("# note", "[Group]"):
        with pytest.raises(InvalidInput):
            fieldedit.apply(con, settings, [{"op": "rename", "id": ids[WEB.lower()], "name": bad}])
    with pytest.raises(InvalidInput):
        fieldedit.apply(con, settings, [{"op": "need", "id": ids[WEB.lower()]}])
