"""Terminology, task 8: the CLI that the queue runs (steps 1-2)."""
from management.repositories import books
from management.services import taxonomy
from terminology import run as term_run
from terminology.db import openDb
from terminology.paths import TermPaths

from .fakebook import column, makeBook


def fid(con, name):
    return con.execute("SELECT id FROM fields WHERE name = ?", (name,)).fetchone()[0]


def addBook(settings, con, stem, field, index_rows=None):
    makeBook(settings.sources_dir / f"{stem}.pdf", [column(72, index_rows)] if index_rows else None, body=60, labels=0)
    b = books.create(con, stem, stem, 2026, None, None)
    books.add_file(con, b, f"{stem}.pdf", "pdf", 1, 2, True)
    books.set_fields(con, b, [fid(con, field)], auto=False)
    con.commit()


def args(settings, *more):
    return ["-s", "12", "--root", str(settings.term_dir), "--library", str(settings.db_path),
            "--sources", str(settings.sources_dir), *more]


def test_run_steps_12_on_fake_books(settings, con, capsys):
    taxonomy.seed(con, settings.taxonomy_file)
    addBook(settings, con, "Alpha (2026)", "Agent Foundations", [(0, "agents, 12"), (12, "memory, 20"), (0, "tools, 30")])
    addBook(settings, con, "Beta (2025)", "Agent Memory & Skills", [(0, "agents, 3"), (0, "memory, 3")])
    addBook(settings, con, "Gamma (2024)", "Offensive Scripting", [(0, "nmap, 4")])
    code = term_run.main(args(settings, "--field", str(fid(con, "AI Agents"))))
    out = capsys.readouterr().out
    assert code == 0, out
    p = TermPaths(settings.term_dir)
    assert sorted(f.stem for f in p.index.glob("*.json")) == ["Alpha (2026)", "Beta (2025)"]
    tc = openDb(p.db_file)
    names = {r[0] for r in tc.execute("SELECT name FROM terms")}
    tc.close()
    assert {"agents", "memory", "tools"} <= names and "nmap" not in names
    assert "[TRÍCH] Alpha (2026): pdf" in out and "[GỘP]" in out


def test_run_named_books_and_book_without_index(settings, con, capsys):
    taxonomy.seed(con, settings.taxonomy_file)
    addBook(settings, con, "Plain (2026)", "Agent Foundations")
    addBook(settings, con, "Alpha, Vol. 2 (2026)", "Agent Foundations", [(0, "agents, 12")])
    code = term_run.main(args(settings, "--books", "Plain (2026)|Alpha, Vol. 2 (2026)"))
    out = capsys.readouterr().out
    assert code == 0, out
    assert "[TRÍCH] Plain (2026): không có mục Index" in out
    assert (TermPaths(settings.term_dir).index / "Alpha, Vol. 2 (2026).json").is_file()


def test_run_bad_field_exits_1(settings, con, capsys):
    taxonomy.seed(con, settings.taxonomy_file)
    con.commit()
    assert term_run.main(args(settings, "--field", "99999")) == 1
    assert "[LỖI]" in capsys.readouterr().out


def test_step_2_only_merges_notes(settings, con, capsys):
    taxonomy.seed(con, settings.taxonomy_file)
    p = TermPaths(settings.term_dir).make()
    (p.notes / "X.md").write_text("## C\n### planning\n- page: 3\n", encoding="utf-8")
    code = term_run.main(["-s", "2", "--root", str(settings.term_dir), "--library", str(settings.db_path),
                          "--sources", str(settings.sources_dir)])
    assert code == 0
    tc = openDb(p.db_file)
    assert tc.execute("SELECT name FROM terms").fetchone()[0] == "planning"
    tc.close()


def test_run_rejects_path_like_stems(settings, con, capsys):
    taxonomy.seed(con, settings.taxonomy_file)
    con.commit()
    assert term_run.main(args(settings, "--books", "..\\..\\evil")) == 1
    assert "[LỖI]" in capsys.readouterr().out
