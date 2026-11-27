import json

from app.db import connect
from management.repositories import books as books_repo
from management.services import metadata
from management.services.books import BookChanges, update_book
from management.services.startup import prepare

PILOT = {
    "version": 1,
    "books": [{
        "stem": "Malware Data Science (2018)",
        "fields": ["Malware & Reverse Engineering/Malware Analysis", "AI Agents/Agent Foundations"],
        "tags": ["Python", "Machine learning"],
        "summary": "Nói về phân tích mã độc bằng dữ liệu.",
        "learn": "Học cách huấn luyện bộ phát hiện.",
    }, {"stem": "Không Có Cuốn Này (2020)", "fields": []}],
}


def book(con, stem):
    return books_repo.get_for_api(con, books_repo.find_by_stem(con, stem)["id"])


def test_import_fills_summary_fields_and_tags(con, settings, tmp_path):
    prepare(con, settings)
    file = tmp_path / "meta.json"
    file.write_text(json.dumps(PILOT, ensure_ascii=False), encoding="utf-8")
    report = metadata.import_file(con, file)
    assert report.updated == 1 and report.unknown_books == ["Không Có Cuốn Này (2020)"]
    b = book(con, "Malware Data Science (2018)")
    assert (b["meta_by"], b["fields_auto"], len(b["field_ids"])) == ("claude", False, 2)
    assert b["tags"] == ["Machine learning", "Python"]


def test_import_keeps_what_you_edited(con, settings, tmp_path):
    prepare(con, settings)
    b = book(con, "Malware Data Science (2018)")
    update_book(con, settings, b["id"], BookChanges(summary="Tóm tắt của tôi"))
    file = tmp_path / "meta.json"
    file.write_text(json.dumps(PILOT, ensure_ascii=False), encoding="utf-8")
    report = metadata.import_file(con, file)
    assert report.skipped_edited == ["Malware Data Science (2018)"]
    assert book(con, "Malware Data Science (2018)")["summary"] == "Tóm tắt của tôi"


def test_export_then_import_restores_everything(settings, tmp_path):
    with connect(settings.db_path) as con:
        prepare(con, settings)
        b = book(con, "Black Hat Bash (2024)")
        update_book(con, settings, b["id"], BookChanges(status="da_doc", note="hay", tags=["bash"], summary="S"))
        backup = tmp_path / "backup.json"
        metadata.export_all(con, backup)
    con.close()

    settings.db_path.unlink()                     # lose the database
    with connect(settings.db_path) as fresh:
        prepare(fresh, settings)
        metadata.import_file(fresh, backup)
        restored = book(fresh, "Black Hat Bash (2024)")
        untouched = book(fresh, "Agent Memory (2026)_non")
    fresh.close()
    assert (restored["status"], restored["note"], restored["tags"], restored["summary"], restored["meta_by"]) == \
           ("da_doc", "hay", ["bash"], "S", "ban")
    assert untouched["fields_auto"] is True and untouched["meta_by"] == "auto"
