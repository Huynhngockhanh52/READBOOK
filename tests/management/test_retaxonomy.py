"""Moving the library to a new field tree (services/retaxonomy.py) and the "[Group]" lines of taxonomy.txt."""
import pytest

from app.errors import InvalidInput
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.services import retaxonomy, summary, taxonomy
from management.services.startup import prepare

OLD = "Cũ/Pentest"
NEW_TREE = """\
# comment
[Cybersecurity]
Offensive Security
  Penetration Testing
    Offensive Scripting
Malware & Reverse Engineering
  Malware Analysis

[Artificial Intelligence]
AI Agents
  Agent Foundations
  Agent Platforms & Infrastructure
    Agent Memory & Skills

[Other]
Uncategorized
"""
MAP = """\
Cũ -> Uncategorized
Cũ/Pentest -> Offensive Security/Penetration Testing
Cũ/Mã độc -> Malware & Reverse Engineering/Malware Analysis
@Black Hat Bash (2024) -> Offensive Security/Penetration Testing/Offensive Scripting
"""


def test_group_lines():
    tree = taxonomy.parseTree(NEW_TREE)
    assert tree[0] == (1, "Offensive Security", "Cybersecurity")
    assert (1, "AI Agents", "Artificial Intelligence") in tree
    assert taxonomy.parse(NEW_TREE)[1] == (2, "Penetration Testing")
    assert "AI Agents/Agent Platforms & Infrastructure/Agent Memory & Skills" in taxonomy.treePaths(NEW_TREE)


def test_seed_sets_group_of_top_fields(con, settings):
    settings.taxonomy_file.write_text(NEW_TREE, encoding="utf-8")
    taxonomy.seed(con, settings.taxonomy_file)
    rows = {r["name"]: r for r in fields_repo.list_all(con)}
    assert rows["AI Agents"]["grp"] == "Artificial Intelligence"
    assert rows["Agent Foundations"]["grp"] is None


def old_library(con, settings):
    """Old tree, Black Hat Bash hand-edited (ban), Malware Data Science summarized, Agent Memory guessed;
    one learning path by the LLM and one by hand."""
    settings.taxonomy_file.write_text("Cũ\n  Pentest\n  Mã độc\n", encoding="utf-8")
    prepare(con, settings)
    ids = fields_repo.id_by_path(con)
    bash = books_repo.find_by_stem(con, "Black Hat Bash (2024)")["id"]
    mal = books_repo.find_by_stem(con, "Malware Data Science (2018)")["id"]
    agent = books_repo.find_by_stem(con, "Agent Memory (2026)_non")["id"]
    data = {"fields": [OLD], "level": "trung_cap", "tags": ["Bash"], "summary": "Về Bash.", "learn": "- a\n- b"}
    for book_id, stem, by, field in ((bash, "Black Hat Bash (2024)", "ban", OLD),
                                     (mal, "Malware Data Science (2018)", "claude", "Cũ/Mã độc")):
        text = summary.renderMd(stem, {**data, "fields": [field]}, by=by)
        summary.mdPath(settings, stem).parent.mkdir(parents=True, exist_ok=True)
        summary.mdPath(settings, stem).write_text(text, encoding="utf-8")
        books_repo.set_fields(con, book_id, [ids[field.lower()]], auto=False)
        books_repo.update(con, book_id, meta_by=by, meta_hash=summary.textHash(text))
    books_repo.set_fields(con, agent, [ids["cũ"]], auto=True)
    branch = ids[OLD.lower()]
    con.execute("INSERT INTO book_links (field_id, from_id, to_id) VALUES (?, ?, ?)", (branch, bash, mal))
    con.execute("INSERT INTO path_branches (field_id, by) VALUES (?, 'ban')", (branch,))
    con.commit()
    folder = settings.data_dir / "paths"
    folder.mkdir(exist_ok=True)
    (folder / "Cũ - Pentest.md").write_text(f"---\nfield: {OLD}\nby: ban\n---\n", encoding="utf-8")
    (folder / "Cũ - Mã độc.md").write_text("---\nfield: Cũ/Mã độc\nby: claude\n---\n", encoding="utf-8")
    settings.taxonomy_file.write_text(NEW_TREE, encoding="utf-8")
    (settings.data_dir / retaxonomy.MAP_FILE).write_text(MAP, encoding="utf-8")
    return bash, mal, agent


def test_plan_changes_nothing(con, settings):
    old_library(con, settings)
    before = fields_repo.paths(con)
    plan = retaxonomy.planMove(con, settings)
    assert plan["errors"] == []
    assert {b["stem"]: b["after"] for b in plan["moved"]} == {
        "Black Hat Bash (2024)": ["Offensive Security/Penetration Testing/Offensive Scripting"],
        "Malware Data Science (2018)": ["Malware & Reverse Engineering/Malware Analysis"]}
    assert [b["title"] for b in plan["reguess"]] == ["Agent Memory"]
    assert plan["paths_keep"] == ["Cũ - Pentest.md"] and plan["paths_drop"] == ["Cũ - Mã độc.md"]
    assert fields_repo.paths(con) == before


def test_apply_moves_books_files_and_paths(con, settings):
    bash, mal, agent = old_library(con, settings)
    report = retaxonomy.applyMove(con, settings)

    backup = settings.data_dir / "backup"
    folder = next(backup.iterdir())
    assert (folder / settings.db_path.name).exists() and (folder / "summaries" / "Black Hat Bash (2024).md").exists()

    names = fields_repo.paths(con)
    assert not any(p.startswith("Cũ") for p in names.values())
    assert [names[f] for f in books_repo.get_for_api(con, bash)["field_ids"]] == \
        ["Offensive Security/Penetration Testing/Offensive Scripting"]
    assert names[books_repo.get_for_api(con, agent)["field_ids"][0]].startswith("AI Agents/")

    text = summary.mdPath(settings, "Black Hat Bash (2024)").read_text(encoding="utf-8")
    meta, parts = summary.parseMd(text)
    assert meta["by"] == "ban" and parts["Sách nói về"] == "Về Bash."
    assert summary.readData(parts)["fields"] == ["Offensive Security/Penetration Testing/Offensive Scripting"]
    assert books_repo.get(con, bash)["meta_hash"] == summary.textHash(text)       # not imported again
    assert summary.importAll(con, settings)["imported"] == 0

    assert con.execute("SELECT COUNT(*) FROM book_links").fetchone()[0] == 0
    assert (settings.data_dir / "paths" / "_legacy" / "Cũ - Pentest.md").exists()
    assert not (settings.data_dir / "paths" / "Cũ - Mã độc.md").exists()
    assert report["rewritten"] == 2 and report["guessed"] == 1

    assert retaxonomy.planMove(con, settings)["errors"] == []        # a second run finds nothing to do
    assert retaxonomy.planMove(con, settings)["drop"] == []


def test_missing_map_entry_stops_apply(con, settings):
    old_library(con, settings)
    (settings.data_dir / retaxonomy.MAP_FILE).write_text("Cũ -> Uncategorized\n", encoding="utf-8")
    plan = retaxonomy.planMove(con, settings)
    assert any("Cũ/Mã độc" in e for e in plan["errors"])
    with pytest.raises(InvalidInput):
        retaxonomy.applyMove(con, settings)
    assert any(p.startswith("Cũ") for p in fields_repo.paths(con).values())   # untouched
    assert not (settings.data_dir / "backup").exists()
