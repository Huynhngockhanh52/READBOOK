"""HTTP API của Terminology (/api/terms/*): chỉ admin; sổ tay đọc / ghi (409 khi file vừa bị sửa nơi khác), tra cứu,
bản đồ, gộp / không gộp, nhật ký, mở PDF đúng trang."""
import json

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.repositories import books
from management.services.startup import prepare
from terminology.keys import termKey
from terminology.merge import mergeAll
from terminology.paths import TermPaths

from ..terminology.fakebook import makeBook

STEM = "Agent Memory (2026)_non"


@pytest.fixture
def client(settings, con):
    makeBook(settings.sources_dir / f"{STEM}.pdf", body=40, labels=0)          # 3 chapters in its TOC
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    fid = con.execute("SELECT id FROM fields WHERE name = 'Agent Memory & Skills'").fetchone()[0]
    bid = con.execute("SELECT id FROM books WHERE stem = ?", (STEM,)).fetchone()[0]
    books.set_fields(con, bid, [fid], auto=False)
    con.commit()
    c = TestClient(create_app(settings))
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"}).status_code == 200
    return c


def notes(client):
    res = client.get(f"/api/terms/notes/{STEM}")
    assert res.status_code == 200, res.text
    return res.json()


def put(client, hash_, name, fields=None, chapter="Chapter 1", old=None):
    return client.put(f"/api/terms/notes/{STEM}", json={"hash": hash_, "chapter": chapter, "name": name,
                                                        "old": old, "fields": fields or {}})


def test_viewer_forbidden(client):
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    for method, path in (("GET", "/api/terms/fields"), ("GET", "/api/terms/books"), ("GET", f"/api/terms/notes/{STEM}"),
                         ("PUT", f"/api/terms/notes/{STEM}"), ("GET", "/api/terms/list"), ("GET", "/api/terms/graph"),
                         ("GET", "/api/terms/item/abc"), ("POST", "/api/terms/merge"), ("POST", "/api/terms/khonggop"),
                         ("GET", "/api/terms/log"), ("GET", f"/api/terms/open?book={STEM}&page=1")):
        assert client.request(method, path, json={}).status_code == 403, path


def test_notes_created_from_toc(client, settings):
    nb = notes(client)
    assert nb["chapters"] == ["Chapter 1", "Chapter 2", "Chapter 3"] and nb["entries"] == []
    assert (settings.term_dir / "notes" / f"{STEM}.md").is_file() and len(nb["hash"]) == 40


def test_put_entry_then_get(client, settings):
    nb = notes(client)
    res = put(client, nb["hash"], "attention mechanism", {"page": "74", "status": "chua", "definition": "nhìn sang"})
    assert res.status_code == 200, res.text
    e = res.json()["entries"][0]
    assert (e["name"], e["key"], e["page"], e["status"], e["chapter"]) == (
        "attention mechanism", termKey("attention mechanism"), 74, "CHUA", "Chapter 1")
    assert notes(client)["entries"] == res.json()["entries"]
    assert any("THÊM MỤC" in x for x in client.get("/api/terms/log").json())


def test_ai_filter_proposal_then_only_the_picked_terms_go_to_the_notebook(client, settings):
    """Đề xuất AI lọc (filter/<stem>.json) chỉ hiện để duyệt; "Thêm vào Sổ tay" ghi đúng các mục được chọn, một lần."""
    assert client.get(f"/api/terms/filter/{STEM}").json()["terms"] == []                 # nothing proposed yet
    nb = notes(client)
    assert put(client, nb["hash"], "attention mechanism", {"page": "74"}).status_code == 200
    prop = {"book": STEM, "title": STEM, "model": "claude", "at": "2026-11-28 10:00", "entries": 3, "terms": [
        {"name": "Attention Mechanism", "page": 74, "category": "Kiến trúc LLM", "why": "cốt lõi"},
        {"name": "memory consolidation", "page": 12, "category": "Bộ nhớ agent", "why": "x"},
        {"name": "episodic memory", "page": None, "category": "", "why": "y"}]}
    (settings.term_dir / "filter").mkdir(parents=True, exist_ok=True)
    (settings.term_dir / "filter" / f"{STEM}.json").write_text(json.dumps(prop), encoding="utf-8")
    got = client.get(f"/api/terms/filter/{STEM}").json()
    assert [t["in_notes"] for t in got["terms"]] == [True, False, False]
    res = client.post(f"/api/terms/filter/{STEM}/accept", json={"names": ["memory consolidation", "Attention Mechanism"]})
    assert res.status_code == 200, res.text
    assert res.json()["added"] == ["memory consolidation"]                               # already there: not twice
    e = next(x for x in res.json()["entries"] if x["name"] == "memory consolidation")
    assert (e["page"], e["category"], e["chapter"], e["status"]) == (12, "Bộ nhớ agent", "AI đề xuất", "NON")
    assert [x["name"] for x in notes(client)["entries"]].count("episodic memory") == 0       # not picked: not written
    assert client.post("/api/terms/filter/Nope (2020)/accept", json={"names": ["x"]}).status_code == 404


def test_ai_filter_knows_a_term_written_the_other_way_round(client, settings):
    """"Model Context Protocol (MCP)" trong đề xuất là "MCP (Model Context Protocol)" đã có trong sổ: đánh dấu đã có, không ghi lại."""
    nb = notes(client)
    assert put(client, nb["hash"], "MCP (Model Context Protocol)").status_code == 200
    (settings.term_dir / "filter").mkdir(parents=True, exist_ok=True)
    (settings.term_dir / "filter" / f"{STEM}.json").write_text(json.dumps({"terms": [{"name": "Model Context Protocol (MCP)", "page": 1}]}), encoding="utf-8")
    assert client.get(f"/api/terms/filter/{STEM}").json()["terms"][0]["in_notes"] is True
    assert client.post(f"/api/terms/filter/{STEM}/accept", json={"names": ["Model Context Protocol (MCP)"]}).json()["added"] == []


def test_put_with_stale_hash_409_file_untouched(client, settings):
    nb = notes(client)
    f = settings.term_dir / "notes" / f"{STEM}.md"
    f.write_text(f.read_text(encoding="utf-8") + "\n### edited elsewhere\n", encoding="utf-8")
    before = f.read_bytes()
    res = put(client, nb["hash"], "x")
    assert res.status_code == 409 and "sửa ở nơi khác" in res.json()["detail"]
    assert f.read_bytes() == before


def test_rename_moves_key_and_delete(client):
    nb = put(client, notes(client)["hash"], "attention", {"page": "74"}).json()
    nb = put(client, nb["hash"], "attention mechanism", {}, old="attention").json()
    assert [(e["name"], e["key"]) for e in nb["entries"]] == [("attention mechanism", termKey("attention mechanism"))]
    assert any("ĐỔI TÊN" in x for x in client.get("/api/terms/log").json())
    res = client.delete(f"/api/terms/notes/{STEM}", params={"name": "attention mechanism", "hash": nb["hash"]})
    assert res.status_code == 200 and res.json()["entries"] == []


def test_bad_stem_and_bad_fields(client):
    assert client.get("/api/terms/notes/..%2F..%2Fx").status_code in (404, 422)
    assert client.get("/api/terms/notes/Nope (2020)").status_code == 404
    assert put(client, notes(client)["hash"], "x", {"color": "red"}).status_code == 422
    assert put(client, notes(client)["hash"], "  ").status_code == 422


def seedIndex(settings, stem, *names):
    p = TermPaths(settings.term_dir).make()
    entries = [{"name": n, "page_pdf": pg - 1, "page_label": pg, "chapter": "Chapter 1", "parent": par, "see": []}
               for n, pg, par in names]
    (p.index / f"{stem}.json").write_text(json.dumps({"version": 1, "src_mtime": 1.0, "how": "pdf", "entries": entries,
                                                      "figures": []}), encoding="utf-8")
    return p


def test_list_filters_and_accentless_search(client, settings):
    put(client, notes(client)["hash"], "Kiến trúc agent", {"page": "5", "status": "HIEU"})
    p = seedIndex(settings, STEM, ("agents", 12, None), ("memory", 20, "agents"), ("memory", 21, None))
    mergeAll(p)
    rows = client.get("/api/terms/list").json()
    assert {r["name"] for r in rows} == {"Kiến trúc agent", "agents", "memory"}
    assert [r["name"] for r in client.get("/api/terms/list", params={"q": "kien truc"}).json()] == ["Kiến trúc agent"]
    assert [r["name"] for r in client.get("/api/terms/list", params={"source": "note"}).json()] == ["Kiến trúc agent"]
    assert [r["status"] for r in client.get("/api/terms/list", params={"status": "HIEU"}).json()] == ["HIEU"]
    field = client.get("/api/terms/fields").json()
    other = next(f["id"] for f in field if f["name"] == "Malware Analysis")
    assert client.get("/api/terms/list", params={"field": other}).json() == []
    item = client.get(f"/api/terms/item/{termKey('memory')}").json()
    assert item["name"] == "memory" and item["path"] == ["agents"]
    assert {m["page"] for m in item["mentions"]} == {20, 21} and item["mentions"][0]["title"]
    assert client.get("/api/terms/item/nope").status_code == 404


def test_graph_shape(client, settings):
    p = seedIndex(settings, STEM, ("agents", 12, None), ("memory", 12, "agents"), ("memory", 30, None))
    mergeAll(p)
    fields = client.get("/api/terms/fields").json()
    ai = next(f["id"] for f in fields if f["name"] == "AI Agents")
    g = client.get("/api/terms/graph", params={"field": ai}).json()
    assert {n["name"] for n in g["nodes"]} == {"agents", "memory"}
    assert {"a": termKey("agents"), "b": termKey("memory"), "type": "sub", "weight": 1} in g["links"]
    node = next(n for n in g["nodes"] if n["name"] == "memory")
    assert node["cluster"] == g["clusters"][0]["id"] and node["level"] in (1, 2, 3)
    assert g["clusters"][0]["name"] == "Agent Platforms & Infrastructure"


def test_merge_then_khong_gop(client, settings):
    p = seedIndex(settings, STEM, ("RAG", 5, None), ("retrieval-augmented generation", 6, None))
    mergeAll(p)
    assert len(client.get("/api/terms/list").json()) == 2
    assert client.post("/api/terms/merge", json={"alias": "RAG", "target": "retrieval-augmented generation"}).status_code == 200
    assert [r["name"] for r in client.get("/api/terms/list").json()] == ["retrieval-augmented generation"]
    assert client.post("/api/terms/khonggop", json={"a": "RAG", "b": "retrieval-augmented generation"}).status_code == 200
    assert len(client.get("/api/terms/list").json()) == 2


def test_open_pdf_inline(client):
    res = client.get("/api/terms/open", params={"book": STEM, "page": 3})
    assert res.status_code == 200 and res.headers["content-type"] == "application/pdf"
    assert res.headers["content-disposition"].startswith("inline")
    assert client.get("/api/terms/open", params={"book": "Nope", "page": 1}).status_code == 404


def test_books_list_shows_index_state(client, settings):
    seedIndex(settings, STEM, ("agents", 12, None))
    fields = client.get("/api/terms/fields").json()
    ai = next(f["id"] for f in fields if f["name"] == "AI Agents")
    rows = client.get("/api/terms/books", params={"field": ai}).json()
    assert [(r["stem"], r["index"], r["entries"]) for r in rows] == [(STEM, "pdf", 1)]


def test_where_maps_printed_page_to_pdf_index(client):
    assert client.get("/api/terms/where", params={"book": STEM, "label": 5}).json() == {"pdf": 4}     # labels from 1
    assert client.get("/api/terms/where", params={"book": STEM, "label": 999}).json() == {"pdf": None}
    assert client.get("/api/terms/where", params={"book": "Nope", "label": 1}).status_code == 404


def test_notes_skeleton_leaves_out_the_index_chapter(client, settings):
    from ..terminology.fakebook import column
    makeBook(settings.sources_dir / f"{STEM}.pdf", [column(72, [(0, "agents, 3")])], body=40, labels=0)
    nb = notes(client)
    assert nb["chapters"] == ["Chapter 1", "Chapter 2", "Chapter 3"]


def test_delete_name_with_slash(client):
    nb = put(client, notes(client)["hash"], "CI/CD", {"page": "3"}).json()
    res = client.delete(f"/api/terms/notes/{STEM}", params={"name": "CI/CD", "hash": nb["hash"]})
    assert res.status_code == 200, res.text
    assert res.json()["entries"] == []


def test_edit_entry_outside_any_chapter(client, settings):
    notes(client)
    f = settings.term_dir / "notes" / f"{STEM}.md"
    f.write_text("---\nbook_id: x\n---\n### loose\n- page: 2\n\n## Chapter 1\n", encoding="utf-8")
    nb = notes(client)
    res = put(client, nb["hash"], "loose", {"status": "HIEU"}, chapter="", old="loose")
    assert res.status_code == 200, res.text
    assert res.json()["entries"][0]["status"] == "HIEU"
    assert put(client, res.json()["hash"], "new one", {}, chapter="").status_code == 422     # adding needs a chapter


def test_add_or_rename_onto_an_existing_name_is_refused(client):
    nb = put(client, notes(client)["hash"], "agents", {"page": "3"}).json()
    nb = put(client, nb["hash"], "tools", {"page": "4"}).json()
    res = put(client, nb["hash"], "Agents", {"page": "9"})
    assert res.status_code == 422 and "Đã có" in res.json()["detail"]
    assert put(client, nb["hash"], "agents", {}, old="tools").status_code == 422


def test_put_after_notebook_deleted_is_409_without_recreating(client, settings):
    nb = notes(client)
    f = settings.term_dir / "notes" / f"{STEM}.md"
    f.unlink()
    assert put(client, nb["hash"], "x").status_code == 409
    assert not f.exists()


def test_item_aliases_show_names(client, settings):
    p = seedIndex(settings, STEM, ("LLMs", 10, None), ("large language models (LLMs)", 20, None))
    mergeAll(p)
    key = client.get("/api/terms/list").json()[0]["key"]
    assert client.get(f"/api/terms/item/{key}").json()["aliases"] == ["LLMs"]


def test_stats_counts_terms_mentions_books(client, settings):
    put(client, notes(client)["hash"], "Kiến trúc agent", {"page": "5", "status": "HIEU"})
    p = seedIndex(settings, STEM, ("agents", 12, None), ("memory", 20, "agents"), ("memory", 21, None))
    mergeAll(p)
    s = client.get("/api/terms/stats").json()
    assert s["terms"] == 3 and s["mentions"] >= 4
    assert s["books"] == 1 and s["notes"] == 1 and s["links"] >= 1


def test_study_page_of_a_term(client, settings):
    from terminology.termfile import renderTerm
    p = seedIndex(settings, STEM, ("agents", 12, None), ("memory", 20, None))
    mergeAll(p)
    key = termKey("agents")
    assert client.get(f"/api/terms/page/{key}").json()["exists"] is False
    (p.terms / f"{key}.md").write_text(renderTerm({"key": key, "name": "agents", "category": "Kiến trúc agent", "scope": "AI Agents",
                                                   "by": {"definition": "claude"}}, {"definition": "Là chương trình. (AI viết)", "quiz": "1. Hỏi?\n   > Đáp."}), encoding="utf-8")
    page = client.get(f"/api/terms/page/{key}").json()
    assert page["exists"] and page["meta"]["category"] == "Kiến trúc agent"
    assert [s["title"] for s in page["sections"]] == ["Định nghĩa", "Tự kiểm tra"]
    rows = {r["name"]: r for r in client.get("/api/terms/list").json()}
    assert rows["agents"]["page"] is True and rows["memory"]["page"] is False
    assert client.get(f"/api/terms/item/{key}").json()["page"] is True
    assert client.get("/api/terms/stats").json()["pages"] == 1
    assert client.get("/api/terms/page/..%2Fx").status_code in (404, 422)


def test_study_pages_list_with_their_scope(client, settings):
    from terminology.termfile import renderTerm
    p = TermPaths(settings.term_dir).make()
    for key, name, scope in (("a" * 10, "agents", "AI Agents"), ("b" * 10, "agent fleet", "Agentic Mesh")):
        (p.terms / f"{key}.md").write_text(renderTerm({"key": key, "name": name, "category": "Cụm", "scope": scope, "by": {}},
                                                      {"definition": "x"}), encoding="utf-8")
    rows = client.get("/api/terms/pages").json()
    assert sorted((r["name"], r["scope"]) for r in rows) == [("agent fleet", "Agentic Mesh"), ("agents", "AI Agents")]


def test_my_note_and_learn_status_are_kept_apart_from_ai_text(client, settings):
    from terminology.termfile import parseTerm, renderTerm
    p = TermPaths(settings.term_dir).make()
    key = "c" * 10
    (p.terms / f"{key}.md").write_text(renderTerm({"key": key, "name": "agents", "by": {"definition": "claude"}},
                                                  {"definition": "Là chương trình. (AI viết)"}), encoding="utf-8")
    res = client.put(f"/api/terms/page/{key}/mine", json={"note": "Hiểu bằng lời của tôi.", "learn": "HIEU"})
    assert res.status_code == 200, res.text
    meta, sec = parseTerm((p.terms / f"{key}.md").read_text(encoding="utf-8"))
    assert sec["mine"] == "Hiểu bằng lời của tôi." and sec["definition"] == "Là chương trình. (AI viết)"
    assert meta["learn"] == "HIEU" and meta["by"]["mine"] == "ban"
    assert client.put(f"/api/terms/page/{key}/mine", json={"learn": "XYZ"}).status_code == 422
    assert client.put(f"/api/terms/page/{'d' * 10}/mine", json={"note": "x"}).status_code == 404


def test_figure_png_is_cut_from_the_book(client, settings):
    import pymupdf
    p = TermPaths(settings.term_dir).make()
    figs = [{"label": "Figure 1-1", "page_pdf": 1, "caption": "Agents"}]
    (p.index / f"{STEM}.json").write_text(json.dumps({"version": 1, "entries": [], "figures": figs}), encoding="utf-8")
    pdf = settings.sources_dir / f"{STEM}.pdf"
    doc = pymupdf.open(pdf)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 20), False)
    pix.set_rect(pix.irect, (40, 120, 200))
    doc[1].insert_image(pymupdf.Rect(72, 360, 400, 480), pixmap=pix)     # a caption sits right under its picture
    doc[1].insert_text((72, 500), "Figure 1-1. Agents")
    doc.saveIncr()
    doc.close()
    res = client.get("/api/terms/figure", params={"book": STEM, "label": "Figure 1-1"})
    assert res.status_code == 200 and res.headers["content-type"] == "image/png"
    assert client.get("/api/terms/figure", params={"book": STEM, "label": "Figure 9-9"}).status_code == 404
    assert client.get("/api/terms/figure", params={"book": "../x", "label": "Figure 1-1"}).status_code in (404, 422)
