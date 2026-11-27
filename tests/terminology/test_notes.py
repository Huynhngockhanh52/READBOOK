"""Terminology, task 3: one notebook file (notes/<stem>.md) — parse, fill keys without touching anything else, edit."""
from terminology.keys import termKey
from terminology.notes import dropEntry, fillKeys, makeSkeleton, parseNotes, setEntry

BOOK = """---
book_id: Hands-On Large Language Models (2024)
---
## Ch.3 · Looking Inside Large Language Models

### attention mechanism
- key: a3f9c1e2b7
- page: 74
- category: Kiến trúc Transformer
- status: hieu
- definition: Cơ chế để mô hình nhìn sang các từ khác
  rồi quyết định dựa vào từ nào nhiều hơn.

### self-attention
- page: 78
- status:

## Ch.4 · Text Classification

### zero-shot classification
- key:
- definition:
"""


def test_parse_fields_and_chapter():
    nb = parseNotes(BOOK)
    assert nb.book_id == "Hands-On Large Language Models (2024)"
    assert nb.chapters == ["Ch.3 · Looking Inside Large Language Models", "Ch.4 · Text Classification"]
    a, b, c = nb.entries
    assert (a.name, a.key, a.page, a.category, a.status) == ("attention mechanism", "a3f9c1e2b7", 74, "Kiến trúc Transformer", "HIEU")
    assert a.definition == "Cơ chế để mô hình nhìn sang các từ khác\nrồi quyết định dựa vào từ nào nhiều hơn."
    assert a.chapter == "Ch.3 · Looking Inside Large Language Models"
    assert (b.key, b.page, b.status, b.definition) == (termKey("self-attention"), 78, "NON", "")
    assert (c.chapter, c.status, c.page) == ("Ch.4 · Text Classification", "NON", None)


def test_fill_keys_changes_only_key_lines():
    src = "﻿" + BOOK.replace("\n", "\r\n")
    out, added = fillKeys(src)
    assert added == ["self-attention", "zero-shot classification"]
    want = src.replace("### self-attention\r\n", f"### self-attention\r\n- key: {termKey('self-attention')}\r\n")
    want = want.replace("- key:\r\n- definition:", f"- key: {termKey('zero-shot classification')}\r\n- definition:")
    assert out == want
    assert fillKeys(out) == (out, [])


def test_fill_keys_keeps_existing_key():
    out, added = fillKeys("### RAG\n- key: 0000000000\n")
    assert out == "### RAG\n- key: 0000000000\n" and added == []
    assert parseNotes(out).entries[0].key == "0000000000"


def test_duplicate_key_first_wins():
    nb = parseNotes("## C\n### RAG\n- page: 1\n### rag\n- page: 2\n")
    assert [e.page for e in nb.entries] == [1] and nb.dups == [termKey("RAG")]


def test_set_entry_add_to_new_chapter():
    out = setEntry(BOOK, "Ch.9 · New", "tokenizer", {"page": "12", "definition": "tách chữ"})
    nb = parseNotes(out)
    assert nb.chapters[-1] == "Ch.9 · New"
    e = nb.entries[-1]
    assert (e.name, e.page, e.definition, e.chapter, e.key) == ("tokenizer", 12, "tách chữ", "Ch.9 · New", termKey("tokenizer"))
    assert out.startswith(BOOK.rstrip("\n"))                       # nothing before it changed


def test_set_entry_add_to_existing_chapter_and_update_one_field():
    out = setEntry(BOOK, "Ch.3 · Looking Inside Large Language Models", "token", {"page": "80"})
    assert [e.name for e in parseNotes(out).entries] == ["attention mechanism", "self-attention", "token", "zero-shot classification"]
    upd = setEntry(BOOK, "Ch.3 · Looking Inside Large Language Models", "attention mechanism", {"status": "CHUA"},
                   old="attention mechanism")
    assert upd == BOOK.replace("- status: hieu", "- status: CHUA")


def test_set_entry_multiline_definition_replaced():
    upd = setEntry(BOOK, "Ch.3 · Looking Inside Large Language Models", "attention mechanism",
                   {"definition": "một dòng\nhai dòng"}, old="attention mechanism")
    assert parseNotes(upd).entries[0].definition == "một dòng\nhai dòng"
    assert "rồi quyết định" not in upd and "- definition: một dòng\n  hai dòng\n" in upd


def test_rename_empties_key_then_fill():
    out = setEntry(BOOK, "Ch.3 · Looking Inside Large Language Models", "attention", {}, old="attention mechanism")
    assert "### attention\n- key:\n" in out
    out, added = fillKeys(out)
    assert added[0] == "attention" and parseNotes(out).entries[0].key == termKey("attention")   # BOOK has 2 more keyless


def test_move_to_other_chapter():
    out = setEntry(BOOK, "Ch.4 · Text Classification", "self-attention", {}, old="self-attention")
    names = [(e.name, e.chapter[:4]) for e in parseNotes(out).entries]
    assert names == [("attention mechanism", "Ch.3"), ("zero-shot classification", "Ch.4"), ("self-attention", "Ch.4")]


def test_drop_entry():
    out = dropEntry(BOOK, "self-attention")
    assert [e.name for e in parseNotes(out).entries] == ["attention mechanism", "zero-shot classification"]
    assert "## Ch.4" in out


def test_skeleton():
    sk = makeSkeleton("Book", ["Ch.1 · Intro", "Ch.2 · X"])
    nb = parseNotes(sk)
    assert (nb.book_id, nb.chapters, nb.entries) == ("Book", ["Ch.1 · Intro", "Ch.2 · X"], [])
