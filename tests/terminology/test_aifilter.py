"""Bước f — AI lọc thuật ngữ của một cuốn (terminology/aifilter.py): mục Index gom theo tên gửi cho model; câu trả lời
JSON được kiểm, trùng thì bỏ, sai thì hỏi lại một lần; đề xuất ghi vào filter/<stem>.json, không đụng sổ tay."""
import json

import pytest

from terminology.aifilter import entryLines, parseProposal, readProposal, runFilter
from terminology.paths import TermPaths


def entry(name, page=None, parent=None):
    return {"name": name, "page_label": page, "page_pdf": None if page is None else page - 1, "parent": parent, "chapter": "C", "see": []}


class FakeSession:
    def __init__(self, *answers):
        self.answers, self.sent, self.starts = list(answers), [], 0

    def start(self):
        self.starts += 1

    def send(self, content):
        self.sent.append(content)
        return self.answers.pop(0)


def test_entries_are_grouped_by_name_with_their_pages_and_parent():
    lines = entryLines([entry("attention", 74), entry("attention", 12), entry("attention", 74), entry("heads", 80, parent="attention"), entry("", 3)])
    assert lines == ["attention | tr. 12, 74", "heads | tr. 80 | ⊂ attention"]


def test_proposal_is_read_from_a_fenced_answer_and_duplicates_dropped():
    text = 'Đây:\n```json\n[{"name": "RAG", "page": 5, "category": "Truy xuất", "why": "x"}, {"name": "rag", "page": 9}, {"name": "LLMs", "page": "x"}]\n```'
    got = parseProposal(text)
    assert [t["name"] for t in got] == ["RAG", "LLMs"]
    assert got[1]["page"] is None and got[0]["category"] == "Truy xuất"


@pytest.mark.parametrize("text, why", [("không có gì", "mảng JSON"), ("[]", "rỗng"), ('[{"name": ""}]', "tên"), ("[1, 2]", "object")])
def test_bad_answers_say_why(text, why):
    with pytest.raises(ValueError, match=why):
        parseProposal(text)


def test_run_writes_the_proposal_and_asks_again_once_when_the_answer_is_bad(tmp_path):
    p = TermPaths(tmp_path).make()
    (p.index / "B.json").write_text(json.dumps({"entries": [entry("attention", 74), entry("copyright", 2)]}), encoding="utf-8")
    s = FakeSession("xin lỗi, đây là danh sách", '[{"name": "attention mechanism", "page": 74, "category": "Kiến trúc LLM", "why": "cốt lõi"}]')
    out = runFilter(p, "B", "Sách B", s, "claude", say=lambda *_: None)
    assert s.starts == 1 and len(s.sent) == 2 and "sai" in s.sent[1]
    assert '"book": "Sách B"' in s.sent[0] and "attention | tr. 74" in s.sent[0]
    assert out["terms"][0]["name"] == "attention mechanism" and out["entries"] == 2
    assert readProposal(p, "B")["terms"] == out["terms"]
    assert not (p.notes / "B.md").exists()                                   # nothing written to the notebook


def test_a_book_without_index_entries_is_refused(tmp_path):
    p = TermPaths(tmp_path).make()
    with pytest.raises(ValueError, match="Index"):
        runFilter(p, "Z", "Z", FakeSession(), "claude", say=lambda *_: None)
