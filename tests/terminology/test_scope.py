"""Terminology, task 5: fields and books of a field, read-only from library.db."""
from management.repositories import books
from management.services import taxonomy
from terminology.scope import bookFile, booksOf, fieldTree


def fid(con, name):
    return con.execute("SELECT id FROM fields WHERE name = ?", (name,)).fetchone()[0]


def library(settings, con):
    taxonomy.seed(con, settings.taxonomy_file)
    a = books.create(con, "Agent Memory (2026)_non", "Agent Memory", 2026, None, None)
    books.add_file(con, a, "Agent Memory (2026)_non.pdf", "pdf", 10, 2, True)
    books.set_fields(con, a, [fid(con, "Agent Memory & Skills")], auto=False)       # grandchild of AI Agents
    b = books.create(con, "Black Hat Bash (2024)", "Black Hat Bash", 2024, None, None)
    books.add_file(con, b, "Black Hat Bash (2024).pdf", "pdf", 10, 2, True)
    books.add_file(con, b, "Black Hat Bash (2024).epub", "epub", 10, None, None)
    books.set_fields(con, b, [fid(con, "Offensive Scripting"), fid(con, "Agent Foundations")], auto=False)
    con.commit()


def test_books_of_field_include_descendants(settings, con):
    library(settings, con)
    got = booksOf(settings.db_path, fid(con, "AI Agents"))
    assert [b["stem"] for b in got] == ["Agent Memory (2026)_non", "Black Hat Bash (2024)"]
    assert got[1]["files"] == {"pdf": "Black Hat Bash (2024).pdf", "epub": "Black Hat Bash (2024).epub"}
    assert [b["stem"] for b in booksOf(settings.db_path, fid(con, "Offensive Security"))] == ["Black Hat Bash (2024)"]
    assert len(booksOf(settings.db_path, None)) == 2


def test_field_tree_counts_distinct_books(settings, con):
    library(settings, con)
    tree = {f["name"]: f for f in fieldTree(settings.db_path)}
    assert tree["AI Agents"]["books"] == 2 and tree["AI Agents"]["depth"] == 1
    assert tree["Agent Platforms & Infrastructure"]["books"] == 1
    assert tree["Agent Memory & Skills"]["parent"] == tree["Agent Platforms & Infrastructure"]["id"]
    assert tree["Large Language Models"]["books"] == 0


def test_book_file_prefers_pdf_and_searches_subfolders(settings, tmp_path):
    sub = settings.sources_dir / "deep"
    sub.mkdir()
    (sub / "X.epub").write_bytes(b"x")
    assert bookFile(settings.sources_dir, {"pdf": "Black Hat Bash (2024).pdf", "epub": "Black Hat Bash (2024).epub"}).suffix == ".pdf"
    assert bookFile(settings.sources_dir, {"epub": "X.epub"}) == sub / "X.epub"
    assert bookFile(settings.sources_dir, {"pdf": "missing.pdf"}) is None
