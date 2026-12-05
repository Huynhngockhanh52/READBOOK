"""Khối ```diagram``` của file thuật ngữ (terminology/diagram.py): 7 kiểu, mỗi bước hiện thêm các phần có id; JSON sai
hay id lạ thì báo lỗi rõ để hỏi lại model."""
import pytest

from terminology.diagram import KINDS, checkDiagram, idsOf

STEPS = [{"say": "Bước một.", "show": ["a"]}, {"say": "Bước hai.", "show": ["b"], "focus": "b"}]
GOOD = {
    "flow": {"nodes": [{"id": "a", "label": "Query"}, {"id": "b", "label": "Retriever"}], "edges": [["a", "b", "gửi"]]},
    "layers": {"layers": [{"id": "a", "label": "Model"}, {"id": "b", "label": "Harness"}]},
    "compare": {"a": {"title": "Chatbot", "items": [{"id": "a", "text": "trả lời"}]}, "b": {"title": "Agent", "items": [{"id": "b", "text": "hành động"}]}},
    "bars": {"items": [{"id": "a", "label": "Con mèo", "value": 0.62}, {"id": "b", "label": "thảm", "value": 0.17}], "unit": "%"},
    "matrix": {"rows": ["Q1", "Q2"], "cols": ["K1"], "cells": [["0.9"], ["0.1"]]},
    "timeline": {"events": [{"id": "a", "when": "2017", "label": "Transformer"}, {"id": "b", "when": "2020", "label": "GPT-3"}]},
    "tree": {"root": {"id": "a", "label": "Agent", "children": [{"id": "b", "label": "Tools"}]}},
    "weigh": {"query": "nó", "items": [{"id": "a", "label": "Con mèo", "score": 0.62}, {"id": "b", "label": "thảm", "score": 0.17}],
              "top": 2, "merge": "“nó” sau attention"},
    "predict": {"context": ["Con", "mèo"], "rounds": [{"options": [{"label": "a", "p": 0.6}, {"label": "b", "p": 0.4}], "pick": "a"}]},
    "budget": {"capacity": 128, "parts": [{"id": "a", "label": "Tài liệu", "size": 120}, {"id": "b", "label": "Câu hỏi", "size": 1}],
               "stages": [{"id": "c", "label": "Chọn lọc", "sizes": {"a": 18}}]},
    "narrow": {"task": "Viết mô tả.", "answer": "Chung chung.", "parts": [{"id": "a", "label": "Vai trò", "text": "copywriter", "answer": "Hay hơn."},
                                                                          {"id": "b", "label": "Định dạng", "text": "≤ 40 từ", "answer": "Gọn."}]},
    "space": {"query": "Hoàn tiền?", "top": 2, "answer": "30 ngày [1].",
              "groups": [{"name": "hoàn tiền", "items": [{"label": "30 ngày", "score": 0.86}, {"label": "Điều kiện", "score": 0.79}]},
                         {"name": "giao hàng", "items": [{"label": "Phí", "score": 0.41}, {"label": "Thời gian", "score": 0.2}]}]},
    "hub": {"left": ["Claude Code", "Cursor"], "right": ["GitHub", "Slack"], "hub": "MCP",
            "call": {"from": "Claude Code", "to": "GitHub", "request": "tools/call", "response": "ok"}},
    "loop": {"stations": [{"id": "a", "label": "Ghép context"}, {"id": "b", "label": "Gọi model"}, {"id": "c", "label": "Chạy tool"}],
             "log": [{"id": "l0", "text": "Nhiệm vụ"}]},
    "tokens": {"rows": [{"id": "a", "label": "Tiếng Anh", "text": "Hello world", "tokens": [{"t": "Hello", "id": 9906}, {"t": " world", "id": 1917}]},
                        {"id": "b", "label": "Tiếng Việt", "text": "Xin chào", "tokens": [{"t": "Xin"}, {"t": " ch"}, {"t": "ào"}]}]},
}
SCENE_STEPS = {"space": [{"say": "x", "show": ["points"]}, {"say": "y", "show": ["nearest"]}],
               "hub": [{"say": "x", "show": ["direct"]}, {"say": "y", "show": ["hub"]}]}


def test_every_kind_is_accepted():
    assert set(KINDS) == set(GOOD)
    for kind, data in GOOD.items():
        steps = {"matrix": [{"say": "x", "show": ["r0c0"]}, {"say": "y", "show": ["r1c0"]}],
                 "predict": [{"say": "x", "show": ["dist1"]}, {"say": "y", "show": ["pick1"]}], **SCENE_STEPS}.get(kind, STEPS)
        d = checkDiagram({"kind": kind, "title": "T", **data, "steps": steps})
        assert d["kind"] == kind


def test_ids_of_each_kind():
    assert idsOf({"kind": "matrix", **GOOD["matrix"]}) == {"r0c0", "r1c0", "row0", "row1", "col0"}
    assert idsOf({"kind": "tree", **GOOD["tree"]}) == {"a", "b"}


@pytest.mark.parametrize("bad, why", [
    ({"kind": "pie", "steps": STEPS}, "kind"),
    ({"kind": "flow", "nodes": [], "edges": [], "steps": STEPS}, "nodes"),
    ({"kind": "flow", **GOOD["flow"], "steps": []}, "steps"),
    ({"kind": "flow", **GOOD["flow"], "steps": [{"say": "x", "show": ["zzz"]}]}, "zzz"),
    ({"kind": "flow", **GOOD["flow"], "steps": [{"say": "", "show": ["a"]}]}, "say"),
    ({"kind": "bars", "items": [{"id": "a", "label": "x", "value": "nhiều"}], "steps": STEPS[:1]}, "value"),
    ({"kind": "flow", "nodes": [{"id": "a", "label": "x"}], "edges": [["a", "q"]], "steps": STEPS[:1]}, "q"),
])
def test_bad_diagrams_say_why(bad, why):
    with pytest.raises(ValueError, match=why):
        checkDiagram({"title": "T", **bad})


RAG = {"kind": "weigh", "title": "Chọn chunk cho câu hỏi", "query": "Được hoàn tiền trong bao lâu?",
       "items": [{"id": "c1", "label": "Hoàn tiền trong 30 ngày", "score": 0.86}, {"id": "c2", "label": "Điều kiện hoàn tiền", "score": 0.79},
                 {"id": "c3", "label": "Giờ làm việc", "score": 0.12}],
       "chips": "embedding", "top": 2, "merge": "Prompt gửi LLM", "merge_query": True, "result": "Hoàn tiền trong 30 ngày.",
       "steps": [{"say": "Các chunk.", "show": ["c1", "c2", "c3"]}, {"say": "Embedding.", "show": ["chips"]},
                 {"say": "Câu hỏi.", "show": ["query"]}, {"say": "Chấm điểm.", "show": ["scores"]},
                 {"say": "Ghép prompt.", "show": ["merge"]}, {"say": "Trả lời.", "show": ["result"], "focus": "result"}]}


def test_weigh_names_its_parts_query_chips_scores_merge_result():
    assert checkDiagram(RAG)["kind"] == "weigh"
    assert idsOf(RAG) == {"c1", "c2", "c3", "query", "chips", "scores", "merge", "result"}
    bare = {k: v for k, v in RAG.items() if k not in ("chips", "result")}
    assert idsOf(bare) == {"c1", "c2", "c3", "query", "scores", "merge"}


@pytest.mark.parametrize("change, why", [
    ({"items": [{"id": "c1", "label": "Một", "score": "cao"}, {"id": "c2", "label": "Hai", "score": 0.2}]}, "score"),
    ({"items": [{"id": "c1", "label": "Một", "score": 0.9}]}, "2"),
    ({"top": 5}, "top"),
    ({"query": ""}, "query"),
])
def test_weigh_rejects_bad_data(change, why):
    with pytest.raises(ValueError, match=why):
        checkDiagram({**RAG, **change, "steps": [{"say": "x", "show": ["scores"]}]})


def _round(pick, *opts):
    return {"options": [{"label": l, "p": p} for l, p in opts], "pick": pick}


LLM = {"kind": "predict", "title": "LLM viết từng token", "context": ["Con", "mèo", "nằm", "trên", "tấm"], "model": "LLM",
       "rounds": [_round("thảm", ("thảm", 0.62), ("ghế", 0.14), ("sàn", 0.11)), _round(".", (".", 0.48), ("và", 0.21))],
       "steps": [{"say": "Chuỗi token.", "show": []}, {"say": "Model đọc.", "show": ["model"]}, {"say": "Phân phối.", "show": ["dist1"]},
                 {"say": "Chọn thảm.", "show": ["pick1"]}, {"say": "Vòng hai.", "show": ["dist2", "pick2"]}]}


def test_predict_names_the_model_and_each_round():
    assert checkDiagram(LLM)["kind"] == "predict"
    assert idsOf(LLM) == {"context", "model", "dist1", "pick1", "dist2", "pick2"}


@pytest.mark.parametrize("change, why", [
    ({"context": []}, "context"),
    ({"rounds": [_round("ghế", ("thảm", 0.6), ("sàn", 0.4))]}, "pick"),
    ({"rounds": [_round("a", ("a", 1.0))]}, "2–6"),
    ({"rounds": [_round("a", ("a", "cao"), ("b", 0.2))]}, "p"),
    ({"rounds": [_round("a", ("a", 0.5), ("b", 0.5))] * 4}, "1–3"),
])
def test_predict_rejects_bad_data(change, why):
    with pytest.raises(ValueError, match=why):
        checkDiagram({**LLM, **change, "steps": [{"say": "x", "show": ["model"]}]})


CTX = {"kind": "budget", "title": "Context window", "capacity": 128, "unit": "K", "key": "q",
       "parts": [{"id": "sys", "label": "System prompt", "size": 2}, {"id": "docs", "label": "Tài liệu tìm được", "short": "Tài liệu", "size": 120},
                 {"id": "hist", "label": "Lịch sử hội thoại", "size": 48}, {"id": "q", "label": "Câu hỏi", "size": 1}],
       "stages": [{"id": "select", "label": "Chọn lọc", "sizes": {"docs": 18}}, {"id": "compress", "label": "Nén", "sizes": {"hist": 6}}],
       "steps": [{"say": "Ngân sách.", "show": []}, {"say": "Nhồi hết.", "show": ["fill"]}, {"say": "Chọn lọc.", "show": ["select"]},
                 {"say": "Nén.", "show": ["compress"], "focus": "hist"}]}


def test_budget_names_the_fill_each_stage_and_each_part():
    assert checkDiagram(CTX)["kind"] == "budget"
    assert idsOf(CTX) == {"fill", "select", "compress", "sys", "docs", "hist", "q"}


@pytest.mark.parametrize("change, why", [
    ({"capacity": 0}, "capacity"),
    ({"parts": [{"id": "a", "label": "A", "size": "lớn"}, {"id": "b", "label": "B", "size": 1}]}, "size"),
    ({"parts": [{"id": "q", "label": "Câu hỏi", "size": 1}]}, "2–8"),
    ({"key": "zz"}, "key"),
    ({"stages": [{"id": "s", "sizes": {"zz": 3}}]}, "sizes"),
    ({"stages": [{"id": "fill", "sizes": {}}]}, "id"),
])
def test_budget_rejects_bad_data(change, why):
    with pytest.raises(ValueError, match=why):
        checkDiagram({**CTX, **change, "steps": [{"say": "x", "show": ["fill"]}]})


@pytest.mark.parametrize("kind, change, why", [
    ("narrow", {"parts": []}, "parts"),
    ("narrow", {"task": ""}, "task"),
    ("space", {"top": 4}, "top"),
    ("space", {"groups": [GOOD["space"]["groups"][0]]}, "2–4"),
    ("hub", {"call": {"from": "Codex", "to": "GitHub"}}, "call"),
    ("hub", {"left": ["một"]}, "left"),
    ("loop", {"stations": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}]}, "3–6"),
    ("loop", {"log": [{"id": "a", "text": "trùng id trạm"}]}, "khác nhau"),
    ("tokens", {"rows": [{"id": "a", "text": "x", "tokens": []}]}, "1–40"),
    ("tokens", {"rows": [{"id": "split", "text": "x", "tokens": [{"t": "x"}]}]}, "khác nhau"),
    ("tokens", {"rows": [{"id": "a", "text": "x", "tokens": [{"t": "x", "id": "chín"}]}]}, "nguyên"),
])
def test_scene_kinds_reject_bad_data(kind, change, why):
    with pytest.raises(ValueError, match=why):
        checkDiagram({"kind": kind, "title": "T", **GOOD[kind], **change, "steps": [{"say": "x", "show": []}]})


def test_scene_kinds_name_their_parts():
    assert idsOf({"kind": "narrow", **GOOD["narrow"]}) == {"a", "b"}
    assert idsOf({"kind": "space", **GOOD["space"]}) == {"points", "query", "nearest", "prompt", "answer"}
    assert idsOf({"kind": "loop", **GOOD["loop"]}) == {"a", "b", "c", "l0", "center", "done"}

