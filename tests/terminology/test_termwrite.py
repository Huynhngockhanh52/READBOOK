"""Terminology giai đoạn B, bước 4: đoạn trích ở trang sách, file thuật ngữ terms/<key>.md (giữ mục `ban`), chọn thuật
ngữ (bỏ mục rác), kiểm JSON của AI, viết file qua một hàm hỏi AI giả."""
import json

import pytest

from terminology.excerpt import sentenceAround
from terminology.keys import termKey
from terminology.merge import mergeAll
from terminology.paths import TermPaths
from terminology.db import openDb
from terminology.termfile import mergeTerm, parseTerm, renderTerm
from terminology.pick import isJunk, pickRandom, pickTop
from terminology.write import writeTerms

def seed(root, *books):
    p = TermPaths(root).make()
    for stem, names in books:
        entries = [{"name": n, "page_pdf": pg - 1, "page_label": pg, "chapter": "Chapter 2", "parent": par, "see": []} for n, pg, par in names]
        (p.index / f"{stem}.json").write_text(json.dumps({"version": 1, "src_mtime": 1.0, "how": "pdf", "entries": entries, "figures": []}), encoding="utf-8")
    mergeAll(p)
    return p


def test_sentence_around_joins_lines_and_keeps_neighbours():
    text = "Intro line.\nAn agent uses a lang-\nuage model to pick its next step. It can call tools.\nUnrelated text here."
    got = sentenceAround(text, "language model")
    assert got.startswith("Intro line.") and "language model to pick" in got and got.endswith("It can call tools.")
    assert sentenceAround(text, "nothing like this") == ""
    assert len(sentenceAround("x. " + "agent " * 300 + ". y.", "agent", limit=400)) <= 400


def test_term_file_roundtrip_and_ban_sections_stay():
    text = renderTerm({"key": "abc", "name": "agent", "category": "Kiến trúc", "scope": "AI Agents", "by": {"definition": "claude"}},
                      {"definition": "Cũ.", "explain": "Giải thích cũ."})
    meta, sec = parseTerm(text)
    assert meta["name"] == "agent" and meta["by"] == {"definition": "claude"} and sec["explain"] == "Giải thích cũ."
    mine = text.replace("by: {definition: claude}", "by: {definition: ban}")
    out = mergeTerm(mine, meta, {"definition": "Mới.", "explain": "Giải thích mới."}, "claude")
    m2, s2 = parseTerm(out)
    assert s2["definition"] == "Cũ." and s2["explain"] == "Giải thích mới."
    assert m2["by"] == {"definition": "ban", "explain": "claude"}


def test_pick_top_skips_junk_and_orders_by_books(tmp_path):
    p = seed(tmp_path / "t", ("A (2026)", [("agents", 3, None), ("example", 4, None), ("|", 5, None), ("memory", 6, "agents")]),
             ("B (2025)", [("agents", 7, None), ("example", 8, None), ("tools", 9, None), ("12", 3, None)]))
    assert isJunk("example") and isJunk("|") and isJunk("12") and isJunk("implementing") and not isJunk("RAG")
    with openDb(p.db_file) as con:
        top = pickTop(con, None, 3)
    assert [t["name"] for t in top][:1] == ["agents"] and {"example", "|", "12"}.isdisjoint(t["name"] for t in top)
    assert len(top) == 3


PAGE = """---
vi: Tác tử
category: Kiến trúc agent
minutes: 5
---
## Định nghĩa
Agent là chương trình dùng LLM để tự chọn bước tiếp theo.

## Sơ đồ
```diagram
{"kind": "flow", "title": "Vòng lặp agent", "nodes": [{"id": "p", "label": "Plan"}, {"id": "a", "label": "Act"}], "edges": [["p", "a"]], "steps": [{"say": "Lập kế hoạch.", "show": ["p"]}, {"say": "Hành động.", "show": ["a"]}]}
```

## Giải thích
Đoạn giải thích.

## Ví dụ minh hoạ
Đặt vé máy bay.

## Hình trong sách
- không có

## Lưu ý
- Không phải chatbot.

## Tự kiểm tra
1. Agent khác chatbot ở đâu?
   > Tự chọn công cụ.
2. Agent lặp lại bao giờ?
   > Đến khi xong việc.
3. Ai chọn bước tiếp theo?
   > LLM.

## Liên quan
- memory
- không có
"""


NOTE = """

## Ghi chú của tôi

Hiểu bằng lời của tôi.
"""


class FakeSession:
    """Answers each term with PAGE (or `bad` first); counts new conversations."""

    def __init__(self, bad=0):
        self.starts, self.sent, self.bad = 0, [], bad

    def start(self):
        self.starts += 1

    def send(self, text):
        self.sent.append(text)
        if self.bad:
            self.bad -= 1
            return "không phải trang"
        return PAGE


def test_write_terms_through_a_session(tmp_path):
    p = seed(tmp_path / "t", ("A (2026)", [("agents", 3, None), ("memory", 6, "agents"), ("memory", 8, None)]))
    key = termKey("agents")
    s = FakeSession(bad=1)
    rep = writeTerms(p, [key], s, books={"A (2026)": {"title": "Book A", "path": None}}, who="claude", scope="AI Agents")
    assert rep == {"written": 1, "skipped": 0, "failed": []}
    assert s.starts == 1 and len(s.sent) == 2 and "sai cấu trúc" in s.sent[1]      # asked again once, with the reason
    assert '"name": "agents"' in s.sent[0] and "memory" in s.sent[0]
    text = (p.terms / f"{key}.md").read_text(encoding="utf-8")
    meta, sec = parseTerm(text)
    assert meta["vi"] == "Tác tử" and meta["category"] == "Kiến trúc agent" and meta["scope"] == "AI Agents" and meta["minutes"] == "5"
    assert sec["definition"].endswith("(AI viết)") and "```diagram" in sec["diagram"] and sec["related"] == "- memory"
    assert "Book A" in sec["read"] and "tr. 3" in sec["read"]
    assert writeTerms(p, [key], FakeSession(), books={})["skipped"] == 1
    mine = text.rstrip() + NOTE
    (p.terms / f"{key}.md").write_text(mine.replace("learn", "x"), encoding="utf-8")
    writeTerms(p, [key], FakeSession(), books={}, redo=True)                 # rewritten, the note stays
    again = parseTerm((p.terms / f"{key}.md").read_text(encoding="utf-8"))
    assert again[1]["mine"] == "Hiểu bằng lời của tôi."
    assert again[0]["scope"] == "AI Agents"                              # no scope given: the old one stays


def test_a_new_conversation_every_six_terms(tmp_path):
    from terminology import write
    names = [(f"term {i}", i + 2, None) for i in range(8)]
    p = seed(tmp_path / "t", ("A (2026)", names))
    s = FakeSession()
    keys = [termKey(n) for n, _, _ in names]
    assert writeTerms(p, keys, s, books={})["written"] == 8
    assert s.starts == 2 and write.SESSION_TERMS == 6


def test_generic_words_vendors_and_near_duplicates_are_left_out(tmp_path):
    for word in ("models", "architecture", "AI", "features", "limitations", "OpenAI", "Anthropic", "data"):
        assert isJunk(word), word
    for word in ("LangGraph", "prompt injection", "context windows", "tools", "fine-tuning"):
        assert not isJunk(word), word
    p = seed(tmp_path / "t", ("A (2026)", [("agents", 3, None), ("agents", 9, None), ("AI agents", 4, None), ("LLMs", 5, None)]),
             ("B (2025)", [("agents", 7, None), ("AI agents", 8, None)]))
    with openDb(p.db_file) as con:
        names = [t["name"] for t in pickTop(con, None, 5)]
    assert names == ["agents", "LLMs"]


def test_page_ranges():
    from terminology.terminput import pageRanges
    assert pageRanges([27, 28, 29, 30, 132, 133, 140]) == "27–30, 132–133, 140"
    assert pageRanges([5, 5, 3]) == "3, 5"
    assert pageRanges([]) == ""


def test_pick_random_of_one_book_is_repeatable_and_skips_pages_and_junk(tmp_path):
    names = [(f"term {i}", i + 2, None) for i in range(30)] + [("example", 40, None), ("|", 41, None)]
    p = seed(tmp_path / "t", ("Mesh (2026)", names), ("Other (2025)", [("only other", 3, None)]))
    with openDb(p.db_file) as con:
        a = pickRandom(con, ["Mesh (2026)"], 10, seed=7, skip=set())
        b = pickRandom(con, ["Mesh (2026)"], 10, seed=7, skip=set())
        assert [t["key"] for t in a] == [t["key"] for t in b] and len(a) == 10
        assert all(t["name"].startswith("term ") for t in a)
        skip = {a[0]["key"]}
        assert a[0]["key"] not in {t["key"] for t in pickRandom(con, ["Mesh (2026)"], 30, seed=7, skip=skip)}
        assert len(pickRandom(con, ["Mesh (2026)"], 99, seed=1, skip=set())) == 30


def test_excerpts_come_from_the_preferred_book_first():
    from terminology.excerpt import byPreference
    rows = [{"book": "AI Agents (2026)", "pdf": 3}, {"book": "Agentic Mesh (2026)", "pdf": 9}, {"book": "Zeta (2024)", "pdf": 1}]
    assert [r["book"] for r in byPreference(rows, ["Agentic Mesh (2026)"])] == ["Agentic Mesh (2026)", "AI Agents (2026)", "Zeta (2024)"]
    assert [r["book"] for r in byPreference(rows, [])] == ["AI Agents (2026)", "Agentic Mesh (2026)", "Zeta (2024)"]


def test_index_fragments_are_not_study_terms(tmp_path):
    for frag in ("origins of", "cost control and", "task planning by", "context engineer‐ ing", "role of, xix"):
        assert isJunk(frag), frag
    assert not isJunk("observer pattern") and not isJunk("Identity Book of Record (IBOR)")
    p = seed(tmp_path / "t", ("Mesh (2026)", [("agents", 3, None), ("autonomy levels", 4, "agents"), ("observer pattern", 5, None)]))
    with openDb(p.db_file) as con:
        names = {t["name"] for t in pickRandom(con, ["Mesh (2026)"], 10, seed=1, skip=set())}
    assert names == {"agents", "observer pattern"}                 # a sub-entry only ever seen under its parent is left out


def test_unicode_line_break_hyphens_are_joined():
    text = "Every agent has a cen‐\ntralized name. Next sentence."
    assert "centralized name" in sentenceAround(text, "centralized")


def test_name_variants_find_index_forms_in_running_text():
    from terminology.excerpt import nameVariants
    assert nameVariants("fully qualified names (FQNs)")[:4] == ["fully qualified names (FQNs)", "fully qualified names", "fully qualified name", "FQNs"]
    assert "aligning leadership" in nameVariants("leadership, aligning")
    assert {"job destruction", "displacement"} <= set(nameVariants("job destruction/displacement"))
    assert "key principles" in nameVariants("key principles (of agents)")
    assert nameVariants("policies")[:2] == ["policies", "policy"]


def test_short_names_match_whole_words_only():
    got = sentenceAround("Intro. Write HTML pages here. Then ML is the topic. End.", "ML")
    assert got.startswith("Write HTML pages here.") and "ML is the topic" in got
    assert sentenceAround("Use HTML here.", "ML") == ""


def test_a_paraphrased_term_falls_back_to_the_sentence_with_its_words():
    from terminology.excerpt import looseSentence
    page = "Intro here. The workspace provides a live feed of activity, including messages. Other text."
    assert "live feed of activity" in looseSentence(page, "activity feed")
    assert "terminating" in looseSentence("A fleet stops. To avoid terminating requests, it waits. End.", "termination")
    assert looseSentence("Nothing related at all here.", "activity feed") == ""
    assert looseSentence("Only the feed is here.", "activity feed") == ""          # every main word must be there
