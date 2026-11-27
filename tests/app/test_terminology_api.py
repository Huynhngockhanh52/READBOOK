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
