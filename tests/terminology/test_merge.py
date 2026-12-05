"""Terminology, task 7: step 2 — every index JSON + every notebook + merges.json → terminology.db."""
import json

from terminology.db import openDb
from terminology.keys import termKey
from terminology.merge import mergeAll, readMerges, saveMerge, saveSplit
from terminology.paths import TermPaths


def entry(name, page, parent=None, see=(), chapter="Ch.1"):
    return {"name": name, "page_pdf": None if page is None else page - 1, "page_label": page, "chapter": chapter,
            "parent": parent, "see": list(see)}


def index(p, stem, *entries):
    data = {"version": 1, "src_mtime": 1.0, "how": "pdf", "entries": list(entries), "figures": []}
    (p.index / f"{stem}.json").write_text(json.dumps(data), encoding="utf-8")


def run(p):
    rep = mergeAll(p)
    con = openDb(p.db_file)
    return rep, con


def terms(con):
    return {r["key"]: r["name"] for r in con.execute("SELECT key, name FROM terms")}


def test_plural_and_acronym_join(tmp_path):
    p = TermPaths(tmp_path).make()
    index(p, "A", entry("LLMs", 10))
    index(p, "B", entry("large language models (LLMs)", 20))
    rep, con = run(p)
    key = termKey("large language models")   # paren acronym dropped, words kept as written
    assert terms(con) == {key: "large language models (LLMs)"}
    books = sorted(r[0] for r in con.execute("SELECT book FROM mentions WHERE key = ? AND source = 'index'", (key,)))
    assert books == ["A", "B"] and rep["books"] == 2
    aliases = {r["alias"]: r["key"] for r in con.execute("SELECT alias, key FROM aliases")}
    assert aliases.get("llms") == key and "llm" not in aliases          # derived forms are not stored, only names seen


def test_note_and_index_share_one_term(tmp_path):
    p = TermPaths(tmp_path).make()
    (p.notes / "A.md").write_text("## Ch.3\n### attention mechanism\n- page: 74\n", encoding="utf-8")
    index(p, "A", entry("attention mechanism", 74), entry("attention mechanism", 75))
    _, con = run(p)
    key = termKey("attention mechanism")
    assert list(terms(con)) == [key]
    rows = sorted((r["source"], r["page"], r["pdf"]) for r in con.execute("SELECT source, page, pdf FROM mentions"))
    assert rows == [("index", 74, 73), ("index", 75, 74), ("note", 74, None)]


def test_chi_so_tay_keeps_only_notebook_terms_with_their_index_pages(tmp_path):
    """merges.json "chi_so_tay": the list is the notebooks' terms; the Index only adds where they appear (any book)."""
    p = TermPaths(tmp_path).make()
    (p.notes / "A.md").write_text("## C\n### LLM\n", encoding="utf-8")
    index(p, "B", entry("large language models (LLMs)", 20), entry("copyright page", 2), entry("agents", 9, see=["LLMs"]))
    index(p, "C", entry("LLMs", 41), entry("Index", 300))
    p.merges.write_text(json.dumps({"chi_so_tay": True}), encoding="utf-8")
    rep, con = run(p)
    key = termKey("LLM")
    assert terms(con) == {key: "LLM"} and rep["terms"] == 1
    books = sorted(r[0] for r in con.execute("SELECT book FROM mentions WHERE key = ? AND source = 'index'", (key,)))
    assert books == ["B", "C"]                                              # pages from every book's Index stay
    assert con.execute("SELECT COUNT(*) FROM links").fetchone()[0] == 0     # no links to terms left out
    assert readMerges(p)["chi_so_tay"] is True


def test_note_key_is_canonical_for_the_group(tmp_path):
    p = TermPaths(tmp_path).make()
    (p.notes / "A.md").write_text("## C\n### LLM\n", encoding="utf-8")
    index(p, "B", entry("large language models (LLMs)", 20))
    _, con = run(p)
    assert list(terms(con)) == [termKey("LLM")] and terms(con)[termKey("LLM")] == "LLM"     # the user's name kept


def test_merges_json_gop_and_khong_gop(tmp_path):
    p = TermPaths(tmp_path).make()
    index(p, "A", entry("RAG", 5), entry("evals", 3))
    index(p, "B", entry("retrieval-augmented generation", 6), entry("eval", 4))
    _, con = run(p)
    assert len(terms(con)) == 3                                    # RAG, retrieval-augmented generation, eval(s)
    saveMerge(p, "RAG", "retrieval-augmented generation")
    saveSplit(p, "evals", "eval")
    assert readMerges(p) == {"gop": {"rag": "retrievalaugmentedgeneration"}, "khong_gop": ["evals|eval"], "chi_so_tay": False}
    _, con = run(p)
    got = terms(con)
    assert termKey("retrieval-augmented generation") in got and termKey("RAG") not in got
    assert termKey("evals") in got and termKey("eval") in got


def test_co_needs_two_books(tmp_path):
    p = TermPaths(tmp_path).make()
    index(p, "A", entry("X", 10), entry("Y", 10))
    index(p, "B", entry("X", 30), entry("Y", 30))
    index(p, "C", entry("X", 5), entry("Z", 5))
    _, con = run(p)
    co = [(r["a"], r["b"], r["weight"]) for r in con.execute("SELECT a, b, weight FROM links WHERE type = 'co'")]
    assert co == [tuple(sorted([termKey("X"), termKey("Y")])) + (2,)]


def test_sub_and_see_links(tmp_path):
    p = TermPaths(tmp_path).make()
    index(p, "A", entry("agents", 12), entry("memory", 88, parent="agents"), entry("memory", 90),
          entry("tools", 14, parent="agents"), entry("context", 40, see=["memory"]))
    _, con = run(p)
    links = {(r["a"], r["b"], r["type"]) for r in con.execute("SELECT a, b, type FROM links")}
    assert (termKey("agents"), termKey("memory"), "sub") in links
    assert not any(t == "sub" and b == termKey("tools") for _, b, t in links)
    assert (termKey("context"), termKey("memory"), "see") in links
    parents = {r["parent"] for r in con.execute("SELECT parent FROM mentions WHERE key = ?", (termKey("memory"),))}
    assert parents == {termKey("agents"), None}


def test_rebuild_is_stable(tmp_path):
    p = TermPaths(tmp_path).make()
    (p.notes / "A.md").write_text("## C\n### token\n- page: 3\n", encoding="utf-8")
    index(p, "A", entry("agents", 12), entry("memory", 88, parent="agents"), entry("token", 3))
    index(p, "B", entry("agents", 1), entry("memory", 1))
    first, con = run(p)
    snap = sorted(tuple(r) for r in con.execute("SELECT * FROM mentions"))
    con.close()
    second, con = run(p)
    assert first == second and sorted(tuple(r) for r in con.execute("SELECT * FROM mentions")) == snap
    con.close()
    p.db_file.unlink()
    _, con = run(p)
    assert sorted(tuple(r) for r in con.execute("SELECT * FROM mentions")) == snap


def test_book_without_index_still_has_notes(tmp_path):
    p = TermPaths(tmp_path).make()
    (p.notes / "C.md").write_text("## C\n### planning\n- page: 9\n", encoding="utf-8")
    index(p, "A", entry("agents", 12))
    _, con = run(p)
    assert con.execute("SELECT book FROM mentions WHERE source = 'note'").fetchone()[0] == "C"


def test_bracket_qualifiers_stay_apart(tmp_path):
    p = TermPaths(tmp_path).make()
    index(p, "A", entry("Lambda (AWS)", 5), entry("SageMaker (AWS)", 6), entry("AWS", 7), entry("Lambda", 8))
    _, con = run(p)
    assert len(terms(con)) == 4


def test_gop_between_two_notebook_terms_goes_to_the_target(tmp_path):
    p = TermPaths(tmp_path).make()
    (p.notes / "A.md").write_text("## C\n### RAG\n- page: 5\n", encoding="utf-8")
    (p.notes / "B.md").write_text("## C\n### retrieval-augmented generation\n- page: 6\n", encoding="utf-8")
    index(p, "C", entry("retrieval-augmented generation", 7))
    saveMerge(p, "RAG", "retrieval-augmented generation")
    _, con = run(p)
    target = termKey("retrieval-augmented generation")
    assert terms(con) == {target: "retrieval-augmented generation"}
    assert {r[0] for r in con.execute("SELECT key FROM mentions")} == {target}
    con.close()
    f = p.notes / "A.md"
    f.write_text(f.read_text(encoding="utf-8").replace("- page: 5", "- page: 9"), encoding="utf-8")
    from terminology.sync import syncNotes
    con = openDb(p.db_file)
    syncNotes(p, con)                                   # a later notebook sync keeps the merged key
    assert terms(con) == {target: "retrieval-augmented generation"}
    assert {r[0] for r in con.execute("SELECT key FROM mentions")} == {target}


def test_co_links_capped_at_both_ends(tmp_path):
    p = TermPaths(tmp_path).make()
    for book in ("A", "B"):
        index(p, book, entry("hub", 10), *[entry(f"t{i}", 10) for i in range(10)])
    _, con = run(p)
    hub = termKey("hub")
    n = con.execute("SELECT COUNT(*) FROM links WHERE type = 'co' AND (a = ? OR b = ?)", (hub, hub)).fetchone()[0]
    assert n <= 6
    worst = con.execute("SELECT MAX(c) FROM (SELECT key, COUNT(*) AS c FROM (SELECT a AS key FROM links WHERE type = 'co' "
                        "UNION ALL SELECT b FROM links WHERE type = 'co') GROUP BY key)").fetchone()[0]
    assert worst <= 6


def test_aliases_keep_display_names(tmp_path):
    p = TermPaths(tmp_path).make()
    index(p, "A", entry("LLMs", 10))
    index(p, "B", entry("large language models (LLMs)", 20))
    _, con = run(p)
    names = {r["name"] for r in con.execute("SELECT name FROM aliases")}
    assert names == {"LLMs"}
