"""Chuyển dữ liệu dịch cũ (datas/<NHÓM>/<Tên_cũ>/) sang data/<năm>/<tên>/: chỉ chép, không sửa datas/."""
import hashlib
import json
from pathlib import Path

import pytest

from translate.migrate import applyMigration, mapFile, matchStem, planMigration, readReport, writeReport
from translate.workspace import readBook
from utils.config import SplitCfg

OLD = "Hands-On_RAG_for_Production"
STEM = "Hands-On RAG for Production (2026)"


def write(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def setup(tmp_path: Path):
    datas, books, root = tmp_path / "datas", tmp_path / "BOOKS", tmp_path / "data"
    old = datas / "LLM" / "RAG" / OLD
    write(old / "tran" / f"{OLD}_01_vi.md", "# Chương 1")
    write(old / "part" / f"{OLD}_01.xhtml", "<html/>")
    write(old / "text" / f"{OLD}_01_text.txt", "Chapter 1")
    write(old / "docx" / f"{OLD}_01.docx", "docx")
    write(old / "note.md", "ghi chú")
    write(old / "manifest.json", json.dumps({"source": {"path": f"data/ROOT/{OLD}.epub", "filename": f"{OLD}.epub"},
                                             "parts": [{"key": "01", "title": "Chapter 1",
                                                        "output": f"part/{OLD}_01.xhtml",
                                                        "text": {"output": f"text/{OLD}_01_text.txt"}}]}))
    write(datas / "ROOT" / f"{OLD}.epub", "old copy")             # ROOT/ không phải thư mục sách
    write(books / f"{STEM}.epub", "epub")
    write(books / "Other Book (2020).pdf", "pdf")
    split = SplitCfg(pdf={}, epub={OLD: {"01": 5, "02": (6, 7)}})
    return datas, books, root, split


def treeHash(folder: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        h.update(str(p.relative_to(folder)).encode())
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()


def test_match_stem():
    stems = [STEM, "Hands-On Large Language Models (2024)", "Other Book (2020)"]
    assert matchStem(OLD, stems)[0] == STEM
    assert matchStem("Completely_Unrelated_Title_XYZ", stems)[0] is None


def test_map_file():
    t = "Hands-On RAG for Production"
    assert mapFile(Path(f"part/{OLD}_01.xhtml"), OLD, t) == Path("trans/part/01.xhtml")
    assert mapFile(Path(f"text/{OLD}_01_text.txt"), OLD, t) == Path("trans/text/01.txt")
    assert mapFile(Path(f"tran/{OLD}_preface_vi.md"), OLD, t) == Path("trans/md/preface.md")
    assert mapFile(Path(f"docx/{OLD}_01.docx"), OLD, t) == Path(f"trans/docx/{t}_01.docx")
    assert mapFile(Path(f"done/{OLD}_00.docx"), OLD, t) == Path(f"trans/done/{t}_00.docx")
    assert mapFile(Path("manifest.json"), OLD, t) == Path("trans/manifest.json")
    assert mapFile(Path(f"slide/md/{OLD}_01.md"), OLD, t) == Path("slide/md/01.md")
    assert mapFile(Path("slide/md/img/01.3.jpg"), OLD, t) == Path("slide/md/img/01.3.jpg")
    assert mapFile(Path(f"slide/sum/{OLD}_01_sum.md"), OLD, t) == Path("slide/sum/01.md")
    assert mapFile(Path(f"slide/section/{OLD}_01_slide.md"), OLD, t) == Path("slide/section/01.md")
    assert mapFile(Path(f"slide/pptx/{OLD}_01.pptx"), OLD, t) == Path(f"slide/pptx/{t}_01.pptx")
    for odd in ("done2/x.docx", f"{OLD}_1.pdf", "note.md", f"tran/{OLD}_01_vi.md.part", f"tran/Other_01_vi.md"):
        assert mapFile(Path(odd), OLD, t) is None


def test_plan_matches(tmp_path):
    datas, books, root, split = setup(tmp_path)
    rows = planMigration(datas, books, split, root)
    assert len(rows) == 1
    row = rows[0]
    assert (row["name"], row["stem"], row["kind"], row["target"], row["status"]) == (
        OLD, STEM, "epub", "2026/Hands-On RAG for Production", "ok")
    assert row["old"] == "LLM/RAG/" + OLD


def test_apply_copies_and_keeps_datas(tmp_path):
    datas, books, root, split = setup(tmp_path)
    before = treeHash(datas)
    log = applyMigration(planMigration(datas, books, split, root), datas, books, split, root)
    folder = root / "2026" / "Hands-On RAG for Production"
    assert (folder / "trans" / "md" / "01.md").read_text(encoding="utf-8") == "# Chương 1"
    assert (folder / "trans" / "part" / "01.xhtml").is_file()
    assert (folder / "trans" / "text" / "01.txt").is_file()
    assert (folder / "trans" / "docx" / "Hands-On RAG for Production_01.docx").is_file()
    assert (folder / "_old" / "note.md").read_text(encoding="utf-8") == "ghi chú"
    cfg = readBook(folder)
    assert (cfg.stem, cfg.kind) == (STEM, "epub") and Path(cfg.source) == books / f"{STEM}.epub"
    assert [(c.key, c.spine, c.title) for c in cfg.chapters] == [("01", 5, "Chapter 1"), ("02", [6, 7], "")]
    mani = json.loads((folder / "trans" / "manifest.json").read_text(encoding="utf-8"))
    assert mani["parts"][0]["output"] == "trans/part/01.xhtml"
    assert mani["parts"][0]["text"]["output"] == "trans/text/01.txt"
    assert treeHash(datas) == before
    assert any("Hands-On RAG for Production" in line for line in log)


def test_apply_twice_skips(tmp_path):
    datas, books, root, split = setup(tmp_path)
    applyMigration(planMigration(datas, books, split, root), datas, books, split, root)
    md = root / "2026" / "Hands-On RAG for Production" / "trans" / "md" / "01.md"
    md.write_text("đã sửa", encoding="utf-8")
    rows = planMigration(datas, books, split, root)
    assert rows[0]["status"] == "exists"
    applyMigration(rows, datas, books, split, root)
    assert md.read_text(encoding="utf-8") == "đã sửa"


def test_chapters_from_files_without_split(tmp_path):
    datas, books, root, _ = setup(tmp_path)
    write(datas / "LLM" / "RAG" / OLD / "tran" / f"{OLD}_preface_vi.md")
    applyMigration(planMigration(datas, books, SplitCfg({}, {}), root), datas, books, SplitCfg({}, {}), root)
    cfg = readBook(root / "2026" / "Hands-On RAG for Production")
    assert [c.key for c in cfg.chapters] == ["preface", "01"]
    assert all(c.spine is None and c.pages is None for c in cfg.chapters)


def test_report_round_trip_with_edit(tmp_path):
    datas, books, root, split = setup(tmp_path)
    rows = planMigration(datas, books, split, root)
    tsv, html = tmp_path / "r.tsv", tmp_path / "r.html"
    writeReport(rows, tsv, html)
    assert "Hands-On RAG for Production" in html.read_text(encoding="utf-8")
    text = tsv.read_text(encoding="utf-8").replace(STEM, "Other Book (2020)")     # anh/chị sửa cột stem
    tsv.write_text(text, encoding="utf-8")
    edited = readReport(tsv)
    assert edited[0]["stem"] == "Other Book (2020)"
    plan = planMigration(datas, books, split, root, stems={edited[0]["old"]: edited[0]["stem"]})
    assert plan[0]["status"] == "no_format"            # Other Book chỉ có PDF, dữ liệu cũ là EPUB


def test_dup_targets(tmp_path):
    datas, books, root, split = setup(tmp_path)
    write(datas / "LLM" / "odd" / OLD / "tran" / f"{OLD}_01_vi.md")
    rows = planMigration(datas, books, split, root)
    assert sorted(r["status"] for r in rows) == ["dup", "dup"]
    applyMigration(rows, datas, books, split, root)
    assert not (root / "2026").exists()
