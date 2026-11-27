"""Các việc của trang Translate (tạo cuốn, chia chương, đọc, duyệt) trên thư mục tạm."""
import os
import time
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest
from docx import Document
from PIL import Image

from translate import service
from translate.workspace import readBook
from utils.config import ConfigError


def makePdf(path: Path) -> None:
    doc = pymupdf.open()
    for i in range(6):
        doc.new_page().insert_text((72, 72), f"page {i + 1}")
    doc.set_toc([[1, "Preface", 1], [1, "Chapter 1. Intro", 3], [1, "Chapter 2. More", 5]])
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)


def makeDocx(path: Path, tmp: Path, text: str, images: int = 1) -> None:
    img = tmp / "pic.png"
    Image.new("RGB", (30, 20), (0, 128, 255)).save(img)
    doc = Document()
    doc.add_paragraph(text)
    for _ in range(images):
        doc.add_picture(str(img))
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))


@pytest.fixture
def settings(tmp_path):
    s = SimpleNamespace(sources_dir=tmp_path / "BOOKS", translate_dir=tmp_path / "data")
    makePdf(s.sources_dir / "X (2024).pdf")
    makePdf(s.sources_dir / "C# & Tips' v1.0 (2024).pdf")
    return s


def book(settings):
    return service.createFromLibrary(settings, "X (2024)", "pdf")


def test_create_list_detail(settings):
    d = book(settings)
    assert (d["year"], d["title"], d["stem"], d["kind"], d["source_ok"]) == ("2024", "X", "X (2024)", "pdf", True)
    assert [c["key"] for c in d["chapters"]] == ["preface", "01", "02"]
    assert service.createFromLibrary(settings, "X (2024)", "pdf")["title"] == "X"     # lần 2: mở cuốn đã có
    listed = service.listForWeb(settings)
    assert [(b["year"], b["title"], b["chapters"]) for b in listed] == [("2024", "X", 3)]


def test_special_title(settings):
    d = service.createFromLibrary(settings, "C# & Tips' v1.0 (2024)", "pdf")
    assert d["title"] == "C# & Tips' v1.0"
    assert service.detail(settings, "2024", "C# & Tips' v1.0")["stem"] == "C# & Tips' v1.0 (2024)"


@pytest.mark.parametrize("stem,fmt", [("../x", "pdf"), ("X (2024)", "exe"), ("Không có (2020)", "pdf")])
def test_create_rejects(settings, stem, fmt):
    with pytest.raises(ConfigError):
        service.createFromLibrary(settings, stem, fmt)


@pytest.mark.parametrize("year,title", [("2024", ".."), ("..", "X"), ("2024", "../2024/X"), ("2024", "a/b"),
                                        ("2024", "Missing")])
def test_traversal_rejected(settings, year, title):
    book(settings)
    with pytest.raises(service.Missing):
        service.detail(settings, year, title)


def test_image_name_rejected(settings):
    book(settings)
    for name in ("../book.toml", "..\\x.jpg", "a/b.jpg", "x.exe", "nothere.jpg"):
        with pytest.raises(service.Missing):
            service.imagePath(settings, "2024", "X", name)


def test_save_chapters_warns(settings):
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    (work / "trans" / "part").mkdir(parents=True)
    (work / "trans" / "part" / "01.pdf").write_bytes(b"%PDF")
    (work / "trans" / "part" / "02.pdf").write_bytes(b"%PDF")
    res = service.saveChapters(settings, "2024", "X", [
        {"key": "01", "title": "Intro", "pages": [3, 5]},          # đổi khoảng của chương đã tách
        {"key": "03", "title": "New", "pages": [6, 6]}])           # bỏ "02" (đã tách) và "preface" (chưa tách)
    assert sorted(res["warnings"]) == ["01", "02"]
    assert [c.key for c in readBook(work).chapters] == ["01", "03"]


@pytest.mark.parametrize("chapters", [
    [{"key": "01", "pages": [5, 3]}], [{"key": "01", "pages": [0, 3]}], [{"key": "01", "pages": [1]}],
    [{"key": "01", "pages": [1, 2]}, {"key": "_01", "pages": [3, 4]}], [{"key": "a/b", "pages": [1, 2]}],
    [{"key": "01", "spine": 3}]])                               # sách PDF không dùng spine
def test_save_chapters_rejects(settings, chapters):
    book(settings)
    with pytest.raises(ConfigError):
        service.saveChapters(settings, "2024", "X", chapters)


def test_suggest(settings):
    book(settings)
    assert [c["key"] for c in service.suggestFor(settings, "2024", "X")] == ["preface", "01", "02"]


def test_read_chapter_sources(settings, tmp_path):
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    assert service.readChapter(settings, "2024", "X", "01")["source"] is None
    (work / "trans" / "md").mkdir(parents=True)
    (work / "trans" / "md" / "01.md").write_text("# Bản thô", encoding="utf-8")
    (work / "trans" / "text").mkdir(parents=True)
    (work / "trans" / "text" / "01.txt").write_text("Original", encoding="utf-8")
    ch = service.readChapter(settings, "2024", "X", "01")
    assert (ch["source"], ch["md"], ch["original"]) == ("md", "# Bản thô", "Original")

    makeDocx(work / "trans" / "docx" / "X_01.docx", tmp_path, "Bản DOCX")
    ch = service.readChapter(settings, "2024", "X", "01")
    assert ch["source"] == "docx" and "Bản DOCX" in ch["md"] and "img/01.1.jpg" in ch["md"]
    assert service.imagePath(settings, "2024", "X", "01.1.jpg").is_file()

    service.review(settings, "2024", "X", "01")                 # chép docx -> done
    assert service.readChapter(settings, "2024", "X", "01")["source"] == "done"

    done = work / "trans" / "done" / "X_01.docx"
    makeDocx(done, tmp_path, "Bản đã sửa tay", images=0)       # sửa trong Word (thời gian có thể cũ hơn)
    old = time.time() - 3600
    os.utime(done, (old, old))
    assert "Bản đã sửa tay" in service.readChapter(settings, "2024", "X", "01")["md"]


def test_review_never_overwrites(settings, tmp_path):
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    makeDocx(work / "trans" / "docx" / "X_01.docx", tmp_path, "máy tạo")
    done = work / "trans" / "done" / "X_01.docx"
    done.parent.mkdir(parents=True)
    done.write_bytes(b"ban da sua tay")
    service.review(settings, "2024", "X", "01")
    assert done.read_bytes() == b"ban da sua tay"


def test_unreview_moves_to_old(settings, tmp_path):
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    makeDocx(work / "trans" / "docx" / "X_01.docx", tmp_path, "máy tạo")
    service.review(settings, "2024", "X", "01")
    st = service.unreview(settings, "2024", "X", "01")
    assert st["steps"]["done"] is False
    assert len(list((work / "_old" / "done").glob("X_01.*.docx"))) == 1
    with pytest.raises(ConfigError):
        service.unreview(settings, "2024", "X", "01")


def test_source_missing_still_listed(settings):
    book(settings)
    (settings.sources_dir / "X (2024).pdf").unlink()
    assert service.detail(settings, "2024", "X")["source_ok"] is False
    assert service.listForWeb(settings)[0]["source_ok"] is False
    with pytest.raises(ConfigError):
        service.suggestFor(settings, "2024", "X")


def test_command_and_remembered_options(settings):
    book(settings)
    run = {"year": "2024", "title": "X", "steps": "34", "keys": ["01"], "model": "claude",
           "options": {"overwrite": True}}
    cmd = service.commandFor(settings, run)
    assert cmd[cmd.index("-s"):] == ["-s", "34", "-m", "claude", "-p", "01", "--overwrite"]
    assert cmd[cmd.index("-i") + 1] == str(settings.translate_dir / "2024" / "X")
    service.rememberOptions(settings, "2024", "X", "claude", {"columns": 2})
    assert readBook(settings.translate_dir / "2024" / "X").options == {"model": "claude", "columns": 2}


def test_remember_options_keeps_other_keys(settings):
    """Lưu tuỳ chọn dịch không xoá tuỳ chọn của trang Slide (slide_template) trong cùng [options]."""
    from translate.workspace import BookCfg, writeBook

    book(settings)
    folder = settings.translate_dir / "2024" / "X"
    cfg = readBook(folder)
    writeBook(folder, BookCfg(cfg.title, cfg.stem, cfg.source, cfg.kind, {"slide_template": "base_blue"}, cfg.chapters))
    service.rememberOptions(settings, "2024", "X", "codex", {"columns": 1})
    assert readBook(folder).options == {"slide_template": "base_blue", "model": "codex", "columns": 1}


def test_remember_options_clears_translate_fields(settings):
    """A Translate field left empty (limit, timeout...) is dropped, not kept from the last run: the form must not
    silently bring an old value back. Slide's keys stay."""
    from translate.workspace import BookCfg, writeBook

    book(settings)
    folder = settings.translate_dir / "2024" / "X"
    cfg = readBook(folder)
    writeBook(folder, BookCfg(cfg.title, cfg.stem, cfg.source, cfg.kind,
                              {"slide_template": "base_blue", "limit": 5000, "timeout": 600, "ocr": True}, cfg.chapters))
    service.rememberOptions(settings, "2024", "X", "codex", {"columns": 1})
    assert readBook(folder).options == {"slide_template": "base_blue", "model": "codex", "columns": 1}


@pytest.mark.parametrize("fmt", ["pdf", "epub"])
def test_broken_book_file_is_a_clear_error(settings, fmt):
    """A damaged (or password-protected) book file: a plain message naming the file, not a server error."""
    (settings.sources_dir / f"Broken (2024).{fmt}").write_bytes(b"not a real book file")
    with pytest.raises(ConfigError) as err:
        service.createFromLibrary(settings, "Broken (2024)", fmt)
    assert f"Broken (2024).{fmt}" in str(err.value) and "hỏng" in str(err.value)


def test_broken_source_on_suggest_and_outline(settings):
    book(settings)
    (settings.sources_dir / "X (2024).pdf").write_bytes(b"damaged")
    for call in (service.suggestFor, service.outline):
        with pytest.raises(ConfigError) as err:
            call(settings, "2024", "X")
        assert "hỏng" in str(err.value), call.__name__


HAND = """# Sách tôi chia tay, đừng xoá ghi chú này
title = "X"
stem = "X (2024)"
source = "BOOKS/X (2024).pdf"
kind = "pdf"

[options]
# model cho sách này
model = "claude"

[[chapters]]
key = "01"   # chương mở đầu
title = "Một"
pages = [1, 2]
"""


def test_remember_options_keeps_hand_comments(settings):
    """book.toml is written by hand: remembering the run's options only touches [options], the rest stays as typed;
    the same options again do not rewrite the file at all."""
    from slide import service as slide_service

    book(settings)
    path = settings.translate_dir / "2024" / "X" / "book.toml"
    path.write_text(HAND, encoding="utf-8")
    service.rememberOptions(settings, "2024", "X", "claude", {})
    assert path.read_text(encoding="utf-8") == HAND                              # nothing new: not rewritten
    service.rememberOptions(settings, "2024", "X", "codex", {"columns": 1})
    slide_service.rememberOptions(settings, "2024", "X", "claude", "base_red")
    text = path.read_text(encoding="utf-8")
    assert "# Sách tôi chia tay, đừng xoá ghi chú này" in text and 'key = "01"   # chương mở đầu' in text
    assert "# model cho sách này" in text
    cfg = readBook(path.parent)
    assert cfg.options == {"model": "codex", "columns": 1, "slide_model": "claude", "slide_template": "base_red"}
    assert [c.key for c in cfg.chapters] == ["01"] and cfg.chapters[0].pages == [1, 2]


QUOTED = """title = "X"
stem = "X (2024)"
source = "BOOKS/X (2024).pdf"
kind = "pdf"

[options]
"ghi chú" = "đọc kỹ chương 3"
model = "claude"  # tốt cho sách này
columns = 2 # hai cột

[[chapters]]
key = "01"
title = "Một"
pages = [1, 2]
note = "tôi tự thêm"
"""


def test_remember_options_quoted_keys_trailing_comments_extra_keys(settings):
    """A Vietnamese key needs quotes; comments may follow a value; a chapter may carry a key of the user's own. After
    remembering options the file still reads, and all of that is still there."""
    from slide import service as slide_service

    book(settings)
    path = settings.translate_dir / "2024" / "X" / "book.toml"
    path.write_text(QUOTED, encoding="utf-8")
    slide_service.rememberOptions(settings, "2024", "X", "claude", "base_red")      # adds keys, changes nothing typed
    service.rememberOptions(settings, "2024", "X", "codex", {"columns": 2})        # model changes, columns same
    text = path.read_text(encoding="utf-8")
    cfg = readBook(path.parent)
    assert cfg.options["ghi chú"] == "đọc kỹ chương 3" and cfg.options["model"] == "codex"
    assert 'model = "codex"  # tốt cho sách này' in text and "columns = 2 # hai cột" in text
    assert 'note = "tôi tự thêm"' in text


@pytest.mark.parametrize("odd", ['["options"]\nmodel = "claude"\n', 'options.model = "claude"\n'])
def test_remember_options_leaves_an_unusual_file_alone(settings, odd):
    """A book.toml the options cannot be edited in safely (quoted header, dotted key) is left exactly as typed:
    remembering options is a convenience, never worth a broken or rewritten file."""
    book(settings)
    path = settings.translate_dir / "2024" / "X" / "book.toml"
    head = 'title = "X"\nstem = "X (2024)"\nsource = "BOOKS/X (2024).pdf"\nkind = "pdf"\n# ghi chú của tôi\n'
    text = head + odd + '\n[[chapters]]\nkey = "01"\ntitle = "Một"\npages = [1, 2]\n'
    if odd.startswith("options."):
        text = head.replace("# ghi chú của tôi\n", "# ghi chú của tôi\n" + odd) + '\n[[chapters]]\nkey = "01"\ntitle = "Một"\npages = [1, 2]\n'
    path.write_text(text, encoding="utf-8")
    service.rememberOptions(settings, "2024", "X", "codex", {"columns": 1})
    assert path.read_text(encoding="utf-8") == text
    readBook(path.parent)


# ---------- vùng chia chương tay: file sách và outline ----------

def test_source_file_and_pdf_outline(settings):
    book(settings)
    assert service.sourceFile(settings, "2024", "X").name == "X (2024).pdf"
    assert service.outline(settings, "2024", "X") == {"kind": "pdf", "pages": 6}
    (settings.sources_dir / "X (2024).pdf").unlink()
    with pytest.raises(service.Missing):
        service.sourceFile(settings, "2024", "X")


def test_epub_outline(settings):
    from tests.translate.test_suggest import makeEpub
    makeEpub(settings.sources_dir / "E (2025).epub")
    service.createFromLibrary(settings, "E (2025)", "epub")
    out = service.outline(settings, "2025", "E")
    assert out["kind"] == "epub"
    assert [(s["index"], s["title"]) for s in out["spine"]] == [(1, "Chapter 1. Intro"), (2, ""), (3, "Chapter 2. More")]
    assert out["spine"][1]["snippet"] == "2" and out["spine"][1]["words"] == 1



def test_read_chapter_conversion_error_is_clear(settings, tmp_path, monkeypatch):
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    makeDocx(work / "trans" / "docx" / "X_01.docx", tmp_path, "Bản DOCX")
    import slide.docx2md

    def broken(*a, **k):
        raise ValueError("docx hỏng")
    monkeypatch.setattr(slide.docx2md, "mdPart", broken)
    with pytest.raises(ConfigError, match="Không chuyển được DOCX") as err:
        service.readChapter(settings, "2024", "X", "01")
    assert not isinstance(err.value, service.Missing)


def test_clean_text():
    """Bản Anh trên thẻ Đọc: bỏ mã chỉ mục EPUB dính vào chữ, nối chữ đậm bị cắt."""
    assert service.cleanText("that idx_5f30448eexecute the") == "that execute the"
    assert service.cleanText("the **O****rchestrator** runs") == "the **Orchestrator** runs"
    assert service.cleanText("a **b** c\n\n# H") == "a **b** c\n\n# H"
    # chỗ cắt sau một chữ cái đầu hoặc quanh dấu nháy thì nối liền; còn lại vốn là dấu cách
    assert service.cleanText("**d****ependency****i****njection**") == "**dependency injection**"
    assert service.cleanText("the **Planner****and****Executor** and **mind****maps**") == \
        "the **Planner and Executor** and **mind maps**"
    assert service.cleanText("the **User****’****s High-Level Goal**") == "the **User’s High-Level Goal**"
    assert service.cleanText("a **multi-****agent system** and **Vector DB****(Pinecone)**") == \
        "a **multi-agent system** and **Vector DB (Pinecone)**"
    assert service.cleanText('key = "********"') == 'key = "********"'          # dấu sao thật trong code


def test_read_chapter_original_is_cleaned(settings):
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    (work / "trans" / "md").mkdir(parents=True)
    (work / "trans" / "md" / "01.md").write_text("# Bản thô", encoding="utf-8")
    (work / "trans" / "text").mkdir(parents=True)
    src = work / "trans" / "text" / "01.txt"
    src.write_text("map the idx_0123abcdflow", encoding="utf-8")
    assert service.readChapter(settings, "2024", "X", "01")["original"] == "map the flow"
    assert src.read_text(encoding="utf-8") == "map the idx_0123abcdflow"       # file trên đĩa không đổi


def test_clean_text_escaped_marker():
    """docx2md escape dấu gạch dưới: mã chỉ mục thành idx\_…, vẫn phải bỏ."""
    assert service.cleanText("chữ ký hàm idx\_14ac0b8agiờ đây") == "chữ ký hàm giờ đây"


def test_read_chapter_translation_is_cleaned(settings):
    """Bản dịch cũng có thể giữ mã chỉ mục do LLM chép lại từ bản gốc."""
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    (work / "trans" / "md").mkdir(parents=True)
    (work / "trans" / "md" / "01.md").write_text("map the idx_0123abcdflow", encoding="utf-8")
    assert service.readChapter(settings, "2024", "X", "01")["md"] == "map the flow"


def test_read_file_from_older_converter_is_rebuilt(settings, tmp_path):
    """Bản đọc do bộ chuyển DOCX cũ tạo ra (dấu nguồn kiểu cũ) được làm lại, không dùng mãi bản cũ."""
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    docx = work / "trans" / "docx" / "X_01.docx"
    makeDocx(docx, tmp_path, "Bản DOCX mới")
    read = work / "trans" / "read"
    read.mkdir(parents=True)
    (read / "01.md").write_text("BẢN CŨ", encoding="utf-8")
    st = docx.stat()
    (read / "01.src").write_text(f"docx:{st.st_mtime_ns}:{st.st_size}", encoding="utf-8")   # dấu nguồn kiểu cũ
    assert "Bản DOCX mới" in service.readChapter(settings, "2024", "X", "01")["md"]


def test_clean_text_leaves_code_alone():
    """Code mẫu trong sách giữ nguyên: mã giống chỉ mục, dấu sao che khoá API."""
    text = ("a idx_0123abcdword and `key = 'sk-****abcd'`\n\n```\nCREATE INDEX idx_20240115 ON t(x);\n"
            "key = 'sk-****abcd'  # AKIA****EXAMPLE\n```\n\nb **O****ne**")
    assert service.cleanText(text) == ("a word and `key = 'sk-****abcd'`\n\n```\nCREATE INDEX idx_20240115 ON t(x);\n"
                                       "key = 'sk-****abcd'  # AKIA****EXAMPLE\n```\n\nb **One**")


def test_read_chapter_keeps_word_split_bold_in_translation(settings):
    """Word tách một từ đậm thành nhiều run (**Orchest****r****ator**): bản dịch giữ nguyên, trình hiển thị tự nối."""
    book(settings)
    work = settings.translate_dir / "2024" / "X"
    (work / "trans" / "md").mkdir(parents=True)
    (work / "trans" / "md" / "01.md").write_text("Bộ **Orchest****r****ator** idx_0123abcdchạy", encoding="utf-8")
    assert service.readChapter(settings, "2024", "X", "01")["md"] == "Bộ **Orchest****r****ator** chạy"


def test_book_toml_saved_with_bom(settings):
    """Some Windows editors save "UTF-8 with BOM": the book still reads, and its options can still be remembered."""
    book(settings)
    path = settings.translate_dir / "2024" / "X" / "book.toml"
    path.write_bytes(b"\xef\xbb\xbf" + HAND.encode("utf-8"))
    assert readBook(path.parent).options == {"model": "claude"}
    service.rememberOptions(settings, "2024", "X", "codex", {})
    assert readBook(path.parent).options == {"model": "codex"}


def test_remember_options_keeps_windows_line_ends(settings):
    book(settings)
    path = settings.translate_dir / "2024" / "X" / "book.toml"
    path.write_bytes(HAND.replace("\n", "\r\n").encode("utf-8"))
    service.rememberOptions(settings, "2024", "X", "codex", {})
    data = path.read_bytes()
    assert data.count(b"\r\n") == data.count(b"\n") and b'model = "codex"' in data


def test_new_options_table_stays_above_the_next_tables_comment(settings):
    """No [options] yet: the new table goes above the comment that belongs to the first [[chapters]]."""
    book(settings)
    path = settings.translate_dir / "2024" / "X" / "book.toml"
    path.write_text('title = "X"\nstem = "X (2024)"\nsource = "BOOKS/X (2024).pdf"\nkind = "pdf"\n\n'
                    '# --- Chương 1 ---\n[[chapters]]\nkey = "01"\ntitle = "Một"\npages = [1, 2]\n', encoding="utf-8")
    service.rememberOptions(settings, "2024", "X", "codex", {})
    lines = path.read_text(encoding="utf-8").split("\n")
    assert lines[lines.index("[[chapters]]") - 1] == "# --- Chương 1 ---"
    assert readBook(path.parent).options == {"model": "codex"}


def test_hand_typed_1_becomes_true(settings):
    """ocr = 1 typed by hand reads as 1; the form's true is written back as true (1 == True is not "unchanged")."""
    book(settings)
    path = settings.translate_dir / "2024" / "X" / "book.toml"
    path.write_text(HAND.replace('model = "claude"', 'model = "claude"\nocr = 1'), encoding="utf-8")
    service.rememberOptions(settings, "2024", "X", "claude", {"ocr": True})
    assert readBook(path.parent).options["ocr"] is True


def test_create_reports_a_write_error_plainly(settings, monkeypatch):
    """A file that cannot be written (locked, disk full) is not reported as a damaged book."""
    import translate.workspace as ws

    def locked(*a, **k):
        raise PermissionError("[WinError 32] The process cannot access the file because it is being used")
    monkeypatch.setattr(ws, "writeBook", locked)
    with pytest.raises(ConfigError) as err:
        service.createFromLibrary(settings, "X (2024)", "pdf")
    assert "hỏng" not in str(err.value) and "đang được mở" in str(err.value)


# ---------- Song ngữ, sách PDF: tiêu đề cho bản tiếng Anh lấy từ mục lục của PDF ----------

PDF_TEXT = """CHAPTER 1
First Principles: What to Consider

Before We Start

Freedom is something that dies unless it is used.

1

Why Open Source?

We focus on open source solutions, first and foremost.
# load the model (a code comment, not a heading)

Strategic Considerations

Enterprise Requirements

Text about requirements.

Strategic Considerations
|
3

More text after a running head.
"""


def pdfBook(settings):
    """A PDF whose bookmarks go down to sections, and the plain text step 2 extracts from it (no headings)."""
    from translate.workspace import BookCfg, Chapter, writeBook

    src = settings.sources_dir / "T (2024).pdf"
    doc = pymupdf.open()
    for i in range(3):
        doc.new_page().insert_text((72, 72), f"page {i + 1}")
    doc.set_toc([[1, "Chapter 1. First Principles: What to Consider Before We Start", 1],
                 [2, "Why Open Source?", 1], [2, "Strategic Considerations", 2], [3, "Enterprise Requirements", 2],
                 [1, "Chapter 2. Next", 3], [2, "Elsewhere", 3]])
    doc.save(src)
    folder = settings.translate_dir / "2024" / "T"
    writeBook(folder, BookCfg("T", "T (2024)", str(src), "pdf", {}, [Chapter("01", "Một", pages=[1, 2])]))
    (folder / "trans" / "text").mkdir(parents=True)
    (folder / "trans" / "text" / "01.txt").write_text(PDF_TEXT, encoding="utf-8")
    (folder / "trans" / "md").mkdir(parents=True)
    (folder / "trans" / "md" / "01.md").write_text("# Chương 1\n\n## Tại sao là nguồn mở?\n", encoding="utf-8")
    return folder


def test_pdf_original_gets_headings_from_the_bookmarks(settings):
    """Step 2 of a PDF gives plain text: the reader marks the chapter's bookmarked sections as headings (levels from
    the bookmarks, the chapter title joined back when it runs over several lines), so the Song ngữ view can pair
    sections as it does for EPUB books. Only the shown text changes, never the file."""
    folder = pdfBook(settings)
    original = service.readChapter(settings, "2024", "T", "01")["original"]
    heads = [line for line in original.split("\n") if line.startswith("#")]
    assert heads == ["# Chapter 1. First Principles: What to Consider Before We Start", "## Why Open Source?",
                     "## Strategic Considerations", "### Enterprise Requirements"]
    assert "\\# load the model (a code comment, not a heading)" in original      # shown as text, not a heading
    assert "\nStrategic Considerations\n|\n3" in original                       # the running head stays plain
    assert (folder / "trans" / "text" / "01.txt").read_text(encoding="utf-8") == PDF_TEXT


def test_pdf_original_without_bookmarks_is_left_as_is(settings):
    folder = pdfBook(settings)
    (settings.sources_dir / "T (2024).pdf").unlink()                           # source gone: no bookmarks to use
    original = service.readChapter(settings, "2024", "T", "01")["original"]
    assert not any(line.startswith("#") for line in original.split("\n"))
    assert folder.is_dir()
