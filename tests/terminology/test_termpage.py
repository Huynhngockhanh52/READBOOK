"""Trang model trả về (terminology/termpage.py): đúng front matter và 8 mục, khối diagram hợp lệ, hình chỉ trong danh
sách ứng viên, ≥ 3 câu tự kiểm tra; sai thì ValueError nói rõ để hỏi lại."""
import pytest

from terminology.termpage import parsePage

DIAGRAM = ('{"kind": "flow", "title": "RAG", "nodes": [{"id": "q", "label": "Câu hỏi"}, {"id": "llm", "label": "LLM"}], '
           '"edges": [["q", "llm"]], "steps": [{"say": "Hỏi.", "show": ["q"]}, {"say": "Trả lời.", "show": ["llm"]}]}')
PAGE = f"""---
vi: Sinh tăng cường truy xuất
category: Truy xuất tri thức
minutes: 6
---
## Định nghĩa
RAG là cách cho LLM đọc tài liệu trước khi trả lời.

## Sơ đồ
```diagram
{DIAGRAM}
```

## Giải thích
Đoạn một.

## Ví dụ minh hoạ
Hỏi về chính sách nghỉ phép.
```diagram
{{"kind": "bars", "items": [{{"id": "a", "label": "đoạn 1", "value": 0.7}}], "steps": [{{"say": "Điểm.", "show": ["a"]}}]}}
```

## Hình trong sách
- F2 | Retriever lấy đoạn liên quan rồi đưa cho LLM.
- F9 | Hình không có trong danh sách.

## Lưu ý
- Không thay được fine-tuning.

## Tự kiểm tra
1. RAG đọc gì trước khi trả lời?
   > Các đoạn tài liệu tìm được.
2. Vì sao RAG ít bịa hơn?
   > Vì trả lời dựa trên tài liệu.
3. Retriever làm gì?
   > Tìm đoạn gần nghĩa.

## Liên quan
- embeddings
- không có trong danh sách
"""
FIGS = {"F1", "F2"}
CANDS = ["embeddings", "vector database"]


def test_a_good_page():
    p = parsePage(PAGE, FIGS, CANDS)
    assert p["meta"] == {"vi": "Sinh tăng cường truy xuất", "category": "Truy xuất tri thức", "minutes": 6}
    assert p["diagram"]["kind"] == "flow" and "```diagram" in p["sections"]["diagram"]
    assert p["figures"] == [{"id": "F2", "caption": "Retriever lấy đoạn liên quan rồi đưa cho LLM."}]
    assert p["related"] == ["embeddings"] and len(p["quiz"]) == 3
    assert p["sections"]["definition"].startswith("RAG là")
    assert parsePage("```markdown\n" + PAGE + "\n```", FIGS, CANDS)["meta"]["vi"] == "Sinh tăng cường truy xuất"


@pytest.mark.parametrize("change, why", [
    (lambda t: t.replace("## Sơ đồ", "## Sơ đồ khác"), "Sơ đồ"),
    (lambda t: t.replace('"kind": "flow"', '"kind": "pie"'), "kind"),
    (lambda t: t.replace(DIAGRAM, DIAGRAM[:-5]), "JSON"),
    (lambda t: t.replace("## Lưu ý", "## Mục lạ\nx\n\n## Lưu ý"), "Mục lạ"),
    (lambda t: t.split("3. Retriever")[0] + "\n## Liên quan\n- embeddings\n", "Tự kiểm tra"),
    (lambda t: t.replace("vi: Sinh tăng cường truy xuất\n", ""), "vi"),
    (lambda t: t.replace('"value": 0.7', '"value": "cao"'), "value"),
])
def test_bad_pages_say_why(change, why):
    with pytest.raises(ValueError, match=why):
        parsePage(change(PAGE), FIGS, CANDS)


def test_no_figure():
    p = parsePage(PAGE.replace("- F2 | Retriever lấy đoạn liên quan rồi đưa cho LLM.\n- F9 | Hình không có trong danh sách.", "- không có"), FIGS, CANDS)
    assert p["figures"] == []
