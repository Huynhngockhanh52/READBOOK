"""Terminology, task 1: the key of a term, its alias forms, the folders under data/terminology/."""
import hashlib

from app.config import ROOT_DIR, Settings
from terminology.keys import aliasForms, normKey, termKey
from terminology.paths import TermPaths, writeAtomic


def test_key_ignores_case_space_and_dash():
    assert normKey("Multi-Head  Attention") == "multiheadattention"
    assert termKey("Attention Mechanism") == termKey("attention mechanism") == hashlib.sha1(b"attentionmechanism").hexdigest()[:10]
    assert len(termKey("x")) == 10


def test_key_nfc():
    assert termKey("cách") == termKey("cách")


def test_alias_forms():
    assert "llm" in aliasForms("LLMs")
    assert "agent" in aliasForms("agents") and "process" in aliasForms("process")
    forms = aliasForms("large language models (LLMs)")
    assert "largelanguagemodel" in forms and "llm" in forms
    assert aliasForms("analysis") == ["analysis"]
    assert aliasForms("policies") == ["policies", "policy"]


def test_paths(tmp_path):
    p = TermPaths(tmp_path)
    p.make()
    assert p.db_file == tmp_path / "db" / "terminology.db"
    assert p.notes.is_dir() and p.logs.is_dir() and p.index.is_dir() and p.terms.is_dir()
    assert p.merges == tmp_path / "merges.json"


def test_write_atomic(tmp_path):
    f = tmp_path / "a" / "x.md"
    writeAtomic(f, "xin chào\n")
    assert f.read_bytes() == "xin chào\n".encode("utf-8")
    assert [x.name for x in f.parent.iterdir()] == ["x.md"]          # no temp file left behind


def test_settings_term_dir(tmp_path):
    s = Settings(sources_dir=tmp_path, logs_dir=tmp_path, data_dir=tmp_path, web_dir=tmp_path, translate_dir=tmp_path / "d")
    assert s.term_dir == tmp_path / "d" / "terminology"
    s2 = Settings(sources_dir=tmp_path, logs_dir=tmp_path, data_dir=tmp_path, web_dir=tmp_path)
    assert s2.term_dir == ROOT_DIR / "data" / "terminology"


def test_bracket_qualifier_is_not_an_acronym_alias():
    assert "aws" not in aliasForms("Lambda (AWS)")
    assert "rag" in aliasForms("retrieval-augmented generation (RAG)")
    forms = aliasForms("MCP (Model Context Protocol)")
    assert "mcp" in forms and "modelcontextprotocol" in forms
