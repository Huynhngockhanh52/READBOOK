"""Terminology, task 6: step 1, the back-of-book Index → index/<stem>.json (no AI)."""
import json
import os

import pymupdf

from terminology.extract import chapterAt, chapterOf, extractBook, figuresOf, indexRows, pageMap, parseRefs

from .fakebook import column, makeBook


def pairs(entries):
    return sorted({(e["name"], e["parent"]) for e in entries}, key=lambda p: p[0])


def test_refs_forms():
    assert parseRefs("measuring capabilities, importance of, 205-206") == ("measuring capabilities, importance of", [(205, 206)], [])
    assert parseRefs("building with OpenAI Agent  39–46, 82–87")[1] == [(39, 46), (82, 87)]
    assert parseRefs("A* planning  117, 118")[1] == [(117, 117), (118, 118)]
    assert parseRefs("tool use, 12-5")[1] == [(12, 15)]
    assert parseRefs("memory (see also agents; context)") == ("memory", [], ["agents", "context"])
    assert parseRefs("GPT-4, 12")[0] == "GPT-4"
    assert parseRefs("attention, 45f, 50n")[1] == [(45, 45), (50, 50)]
    assert parseRefs("tool execution") == ("tool execution", [], [])


def test_oreilly_two_columns_mirrored(tmp_path):
    p1 = column(72, [(0, "agents, 12-15"), (12, "memory, 88"), (12, "measuring capabilities, importance of,"),
                     (24, "205-206"), (12, "tools, 102"), (0, "AutoGen"), (12, "implementing, 130-132"),
                     (12, "versus CrewAI, 134")]) + \
        column(280, [(0, "zero-shot, 301"), (12, "prompting, 302"), (12, "classification, 303")])
    p2 = column(90, [(0, "vector database, 140"), (12, "indexing, 141"), (12, "search, 142")]) + \
        column(298, [(0, "workflow, 50")])
    book = makeBook(tmp_path / "B.pdf", [p1, p2], body=320, labels=0)
    out = tmp_path / "B.json"
    rep = extractBook(book, None, out)
    assert rep["how"] == "pdf"
    data = json.loads(out.read_text(encoding="utf-8"))
    got = pairs(data["entries"])
    assert ("memory", "agents") in got and ("tools", "agents") in got
    assert ("measuring capabilities, importance of", "agents") in got
    assert ("zero-shot", None) in got and ("prompting", "zero-shot") in got
    assert ("indexing", "vector database") in got and ("workflow", None) in got
    assert ("implementing", "AutoGen") in got and ("AutoGen", None) in got
    assert not any(n.startswith("Index") for n, _ in got)                  # running header dropped
    pages = sorted(e["page_pdf"] for e in data["entries"] if e["name"] == "measuring capabilities, importance of")
    assert pages == [204, 205]                                             # printed 205-206 → index 204-205
    assert {e["page_label"] for e in data["entries"] if e["name"] == "memory"} == {88}


def test_manning_wrap_continuation():
    rows = [(0, 0, 75, "building MCP servers for, converting tools to MCP", None), (0, 0, 96, "servers  84", None),
            (0, 0, 75, "defining  2–10", None), (0, 0, 84, "agent systems  242–249", None),
            (0, 0, 84, "containerizing  243–245", None),
            (0, 0, 84, "orchestrating agentic systems with Docker", None), (0, 0, 96, "Compose  246–248", None),
            (0, 0, 75, "exercises  265–267", None)]
    got = indexRows(rows)
    names = [(e["name"], e["level"], e["parent"]) for e in got]
    assert names == [("building MCP servers for, converting tools to MCP servers", 0, None), ("defining", 0, None),
                     ("agent systems", 1, "defining"), ("containerizing", 1, "defining"),
                     ("orchestrating agentic systems with Docker Compose", 1, "defining"), ("exercises", 0, None)]
    assert got[0]["refs"] == [(84, 84)]


def test_packt_header_with_subs():
    rows = [(0, 0, 73, "AutoGen", None), (0, 0, 81, "implementing  130-132", None), (0, 0, 81, "versus CrewAI  134", None),
            (0, 0, 73, "autonomy  30, 31", None), (0, 0, 81, "functional autonomy  30", None)]
    got = [(e["name"], e["parent"]) for e in indexRows(rows)]
    assert got == [("AutoGen", None), ("implementing", "AutoGen"), ("versus CrewAI", "AutoGen"), ("autonomy", None),
                   ("functional autonomy", "autonomy")]


def test_epub_link_rows():
    rows = [(0, 0, 57, "ambiguity", [209]), (0, 0, 57, "Analyze phase", []), (0, 0, 77, "about", [150, 152]),
            (0, 0, 87, "", [160]), (0, 0, 77, "error analysis", [161]), (0, 0, 77, "end results of", [170])]
    got = indexRows(rows)
    assert [(e["name"], e["parent"], e["pages"]) for e in got] == [
        ("ambiguity", None, [209]), ("Analyze phase", None, []), ("about", "Analyze phase", [150, 152, 160]),
        ("error analysis", "Analyze phase", [161]), ("end results of", "Analyze phase", [170])]


def test_page_labels_and_offset(tmp_path):
    a = makeBook(tmp_path / "a.pdf", body=130, labels=21)
    with pymupdf.open(a) as doc:
        assert pageMap(doc)(90) == 110
    b = makeBook(tmp_path / "b.pdf", body=130, footer=21)
    with pymupdf.open(b) as doc:
        assert pageMap(doc)(90) == 111
        assert pageMap(doc)(5000) is None


def test_chapters():
    toc = [[1, "Part I", 1], [2, "Chapter 1", 3], [2, "Chapter 2", 10], [2, "Chapter 3", 20], [1, "Part II", 30],
           [2, "Chapter 4", 31], [2, "Chapter 5", 40]]
    chaps = chapterOf(toc)
    assert chapterAt(chaps, 12) == "Chapter 2" and chapterAt(chaps, 0) == ""


def test_no_index_no_txt_returns_none(tmp_path):
    book = makeBook(tmp_path / "n.pdf")
    out = tmp_path / "n.json"
    assert extractBook(book, None, out)["how"] == "none" and not out.exists()


def test_txt_pasted_index(tmp_path):
    book = makeBook(tmp_path / "t.pdf", body=130, labels=21)
    txt = tmp_path / "t.txt"
    txt.write_text("agents, 12-13\n  memory, 88\nzero-shot, 101\n", encoding="utf-8")
    out = tmp_path / "t.json"
    assert extractBook(book, txt, out)["how"] == "txt"
    data = json.loads(out.read_text(encoding="utf-8"))
    assert ("memory", "agents") in pairs(data["entries"])
    assert {e["page_pdf"] for e in data["entries"] if e["name"] == "agents"} == {32, 33}
    assert extractBook(None, txt, tmp_path / "t2.json")["how"] == "txt"           # no book file: pages unknown


def test_figures_listed(tmp_path):
    book = makeBook(tmp_path / "f.pdf", extra={5: [(60, 300, "Figure 3-15. A simplified framing of attention"),
                                                   (60, 330, "Figure 3-16 shows these two steps.")]})
    with pymupdf.open(book) as doc:
        figs = figuresOf(doc)
    assert figs == [{"label": "Figure 3-15", "page_pdf": 5, "caption": "A simplified framing of attention"}]


def test_skip_when_unchanged_and_diff_names(tmp_path):
    rows = [column(72, [(0, "agents, 12"), (0, "tools, 14")])]
    book = makeBook(tmp_path / "s.pdf", rows, labels=0)
    out = tmp_path / "s.json"
    first = extractBook(book, None, out)
    assert first["added"] == ["agents", "tools"] and first["removed"] == []
    assert extractBook(book, None, out).get("skipped") is True
    makeBook(book, [column(72, [(0, "agents, 12"), (0, "memory, 20")])], labels=0)
    t = os.path.getmtime(book) + 10
    os.utime(book, (t, t))
    again = extractBook(book, None, out)
    assert again["added"] == ["memory"] and again["removed"] == ["tools"]


def test_wrapped_single_page_number_kept(tmp_path):
    rows = [column(72, [(0, "tool execution"), (12, "chains, 107-111"), (12, "graphs, 109"),
                        (12, "single tool compared to multiple tools,"), (24, "105"), (0, "tracing, 44")])]
    book = makeBook(tmp_path / "w.pdf", rows, body=200, labels=0)
    out = tmp_path / "w.json"
    extractBook(book, None, out)
    data = json.loads(out.read_text(encoding="utf-8"))
    hit = [e for e in data["entries"] if e["name"] == "single tool compared to multiple tools"]
    assert [e["page_label"] for e in hit] == [105] and hit[0]["parent"] == "tool execution"


def test_index_bookmark_with_letter_children(tmp_path):
    pages = [column(72, [(0, "agents, 12"), (0, "attention, 13")]), column(72, [(0, "batch, 14"), (0, "BERT, 15")]),
             column(72, [(0, "context, 16"), (0, "chunking, 17")])]
    book = makeBook(tmp_path / "k.pdf", pages, body=40, labels=0, index_kids=True)
    out = tmp_path / "k.json"
    extractBook(book, None, out)
    names = {e["name"] for e in json.loads(out.read_text(encoding="utf-8"))["entries"]}
    assert names == {"agents", "attention", "batch", "BERT", "context", "chunking"}


def test_removed_txt_drops_its_stale_json(tmp_path):
    book = makeBook(tmp_path / "x.pdf", body=40, labels=0)
    txt = tmp_path / "x.txt"
    txt.write_text("agents, 12\n", encoding="utf-8")
    out = tmp_path / "x.json"
    assert extractBook(book, txt, out)["how"] == "txt"
    txt.unlink()
    rep = extractBook(book, None, out)
    assert rep["how"] == "none" and rep["removed"] == ["agents"] and not out.exists()
