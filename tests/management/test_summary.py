"""LLM summaries: one Markdown file per book, imported into the database; table of contents."""
import pymupdf as fitz

from management.repositories import books as books_repo
from management.services import summary, toc
from management.services.books import BookChanges, update_book
from management.services.startup import prepare

ANSWER = """## Lĩnh vực
- Malware & Reverse Engineering/Malware Analysis
- Lĩnh vực/Không có thật

## Cấp độ
Trung cấp

## Tag
Python, Machine learning, PE

## Sách nói về
Sách kết hợp phân tích mã độc với khoa học dữ liệu.

## Đọc xong, bạn sẽ học được
- Biết cách trích đặc trưng từ file PE bằng Python.
- Tự huấn luyện được bộ phát hiện mã độc.
"""


class FakeBackend:
    def __init__(self, *args, **kwargs):
        pass

    def start(self):
        pass

    def send(self, content):
        assert "Danh sách lĩnh vực hợp lệ" in content and "Tên sách:" in content
        return ANSWER


def book(con, stem):
    return books_repo.get_for_api(con, books_repo.find_by_stem(con, stem)["id"])


def test_parse_answer():
    data = summary.readData(summary.parseMd(ANSWER)[1])
    assert data["level"] == "trung_cap"
    assert data["tags"] == ["Python", "Machine learning", "PE"]
    assert data["learn"].splitlines() == ["- Biết cách trích đặc trưng từ file PE bằng Python.",
                                          "- Tự huấn luyện được bộ phát hiện mã độc."]


def test_summarize_writes_markdown_and_imports_it(con, settings, monkeypatch):
    import utils.llm
    monkeypatch.setattr(utils.llm, "makeBackend", lambda *a, **k: FakeBackend())
    monkeypatch.setattr(summary, "PROMPT_FILE", summary.PROMPT_FILE)          # real prompt file must exist
    prepare(con, settings)
    res = summary.runSummary(con, settings, stems=["Malware Data Science (2018)"], log_dir=settings.data_dir)
    assert res["done"] == 1 and not res["failed"]
    md = (settings.summary_dir / "Malware Data Science (2018).md").read_text(encoding="utf-8")
    assert md.startswith("---\nstem: Malware Data Science (2018)\nby: claude")
    b = book(con, "Malware Data Science (2018)")
    assert b["level"] == "trung_cap" and b["meta_by"] == "claude" and len(b["field_ids"]) == 1
    assert b["learn"].startswith("- ")


def test_edited_markdown_is_reimported_and_app_edits_are_written_back(con, settings):
    prepare(con, settings)
    path = settings.summary_dir / "Black Hat Bash (2024).md"
    settings.summary_dir.mkdir(parents=True, exist_ok=True)
    path.write_text("---\nstem: Black Hat Bash (2024)\nby: claude\n---\n" + ANSWER, encoding="utf-8")
    assert summary.importAll(con, settings)["imported"] == 1
    assert summary.importAll(con, settings)["imported"] == 0                 # unchanged file: skipped
    b = book(con, "Black Hat Bash (2024)")
    update_book(con, settings, b["id"], BookChanges(summary="Tóm tắt do tôi viết", level="nang_cao"))
    text = path.read_text(encoding="utf-8")
    assert "by: ban" in text and "Tóm tắt do tôi viết" in text and "Chuyên sâu" in text
    assert summary.importAll(con, settings)["imported"] == 0                 # app wrote it, hash already stored


def test_summarize_skips_books_you_edited(con, settings):
    prepare(con, settings)
    b = book(con, "Agent Memory (2026)_non")
    update_book(con, settings, b["id"], BookChanges(summary="của tôi"))
    picked = {r["stem"] for r in summary.pickBooks(con, settings, 0, force=True, stems=None)}
    assert "Agent Memory (2026)_non" not in picked


def test_table_of_contents_and_pages(con, settings):
    pdf = settings.sources_dir / "Malware Data Science (2018).pdf"
    doc = fitz.open(pdf)
    doc.set_toc([[1, "Chapter 1: Static Analysis", 1], [2, "The PE Format", 1], [1, "Chapter 2: Networks", 2]])
    doc.saveIncr()
    doc.close()
    prepare(con, settings)
    b = book(con, "Malware Data Science (2018)")
    assert b["toc"] == [[1, "Chapter 1: Static Analysis", 1], [2, "The PE Format", 1], [1, "Chapter 2: Networks", 2]]
    assert b["files"][0]["pages"] == 2
    assert toc.fillToc(con, settings) == 0                                   # read once only


def test_hand_edited_book_without_summary_gets_one_but_keeps_the_edits(con, settings, monkeypatch):
    import utils.llm
    from management.repositories import fields as fields_repo
    monkeypatch.setattr(utils.llm, "makeBackend", lambda *a, **k: FakeBackend())
    prepare(con, settings)
    bash = books_repo.find_by_stem(con, "Black Hat Bash (2024)")["id"]
    field = fields_repo.id_by_path(con)["offensive security/penetration testing/offensive scripting"]
    update_book(con, settings, bash, BookChanges(field_ids=[field], level="nang_cao"))      # by hand, no summary
    assert books_repo.get(con, bash)["meta_by"] == "ban"
    res = summary.runSummary(con, settings, limit=0, log_dir=settings.data_dir)
    assert "Black Hat Bash (2024)" not in res["failed"]
    after = book(con, "Black Hat Bash (2024)")
    assert after["summary"].startswith("Sách kết hợp") and after["level"] == "nang_cao" and after["field_ids"] == [field]
    md = (settings.summary_dir / "Black Hat Bash (2024).md").read_text(encoding="utf-8")
    assert "by: ban" in md and "Offensive Security/Penetration Testing/Offensive Scripting" in md
    # with a summary now, a later run leaves it alone
    assert "Black Hat Bash (2024)" not in [b["stem"] for b in summary.pickBooks(con, settings, 0, True, None)]
