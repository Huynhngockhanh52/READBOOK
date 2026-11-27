"""Bước 1: DOCX (style của template Word phần dịch) -> Markdown + hình có chú thích."""

import tempfile
import unittest
from pathlib import Path

from docx import Document
from PIL import Image

import tests  # noqa: F401
from slide.docx2md import mdPart
from translate.core.md2docx import TEMPLATE


def makeDocx(path: Path, img: Path) -> None:
    doc = Document(str(TEMPLATE))
    body = doc.element.body
    for el in list(body):
        if not el.tag.endswith("sectPr"):
            body.remove(el)
    doc.add_paragraph("Chương 1", style="Heading 1")
    doc.add_paragraph("Mục A", style="KC H2")
    para = doc.add_paragraph("Đoạn ", style="KC NORMAL")
    para.add_run("đậm").bold = True
    para.add_run(" có dấu *sao*.")
    doc.add_paragraph(style="KC NORMAL").add_run("x = 1", style="Command")  # style ký tự
    doc.add_paragraph("• Ý một", style="KC NORMAL")
    doc.add_paragraph("Định nghĩa", style="KC DEF")
    table = doc.add_table(rows=2, cols=2)
    for r, row in enumerate([["a", "b"], ["1", "2|3"]]):
        for c, val in enumerate(row):
            table.cell(r, c).text = val
    doc.add_picture(str(img))
    doc.add_paragraph("Hình 1. Kiến trúc [mẫu]", style="KC NORMAL")
    doc.add_picture(str(img))  # không có chú thích -> bỏ
    doc.add_paragraph("Hết.", style="KC NORMAL")
    doc.save(str(path))


class DocxMdTest(unittest.TestCase):
    def testConvert(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            img = tmp / "a.png"
            Image.new("RGBA", (40, 20), (255, 0, 0, 128)).save(img)
            src = tmp / "Bk_01.docx"
            makeDocx(src, img)
            out = tmp / "md" / "Bk_01.md"
            note = mdPart(src, out, "01")
            md = out.read_text(encoding="utf-8")
            jpg = out.parent / "img" / "01.1.jpg"
            self.assertTrue(jpg.is_file())
            with Image.open(jpg) as im:
                self.assertEqual(im.mode, "RGB")
        self.assertEqual(note, "xong | 1 hình | bỏ 1 hình không có chú thích")
        self.assertEqual(md, (
            "# Chương 1\n\n## Mục A\n\nĐoạn **đậm** có dấu \\*sao\\*.\n\n"
            "`x = 1`\n\n- Ý một\n\n> Định nghĩa\n\n"
            "| a | b |\n| --- | --- |\n| 1 | 2\\|3 |\n\n"
            "![Hình 1. Kiến trúc \\[mẫu\\]](img/01.1.jpg)\n\nHết.\n"
        ))


    def testConvertAllImages(self):
        """Bản đọc trên web (thẻ Đọc) giữ cả hình không có chú thích, alt rỗng."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            img = tmp / "a.png"
            Image.new("RGB", (40, 20), (255, 0, 0)).save(img)
            src = tmp / "Bk_01.docx"
            makeDocx(src, img)
            out = tmp / "read" / "01.md"
            note = mdPart(src, out, "01", allImages=True)
            md = out.read_text(encoding="utf-8")
            self.assertTrue((out.parent / "img" / "01.2.jpg").is_file())
        self.assertEqual(note, "xong | 2 hình")
        self.assertTrue(md.endswith(
            "![Hình 1. Kiến trúc \\[mẫu\\]](img/01.1.jpg)\n\n![](img/01.2.jpg)\n\nHết.\n"))


    def testBrokenImagesAreSkipped(self):
        """Một hình hỏng (EMF, file lạ) không làm hỏng cả chương: bỏ hình đó, ghi chú lại."""
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            img = tmp / "a.png"
            Image.new("RGB", (40, 20), (255, 0, 0)).save(img)
            src = tmp / "Bk_01.docx"
            makeDocx(src, img)
            out = tmp / "read" / "01.md"
            with mock.patch("slide.docx2md.toJpeg", side_effect=OSError("cannot identify image")):
                note = mdPart(src, out, "01", allImages=True)
            md = out.read_text(encoding="utf-8")
        self.assertEqual(note, "xong | 0 hình | bỏ 2 hình lỗi")
        self.assertNotIn("img/", md)
        self.assertIn("Hết.", md)

    def testMultiLineCodeRunBecomesFence(self):
        """Đoạn thường mà toàn bộ chữ là code nhiều dòng (style ký tự Command, có dòng trống) -> khối code.
        Viết thành code nội dòng thì dòng trống làm vỡ đoạn và code hiện thành chữ thường."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc = Document(str(TEMPLATE))
            body = doc.element.body
            for el in list(body):
                if not el.tag.endswith("sectPr"):
                    body.remove(el)
            doc.add_paragraph("Trước.", style="KC NORMAL")
            doc.add_paragraph(style="KC NORMAL").add_run("# === A ===\ndef f():\n\n    return 1", style="Command")
            doc.add_paragraph("Sau.", style="KC NORMAL")
            src = tmp / "Bk_01.docx"
            doc.save(str(src))
            out = tmp / "md" / "Bk_01.md"
            mdPart(src, out, "01")
            md = out.read_text(encoding="utf-8")
        self.assertEqual(md, "Trước.\n\n```\n# === A ===\ndef f():\n\n    return 1\n```\n\nSau.\n")

    def _convert(self, build) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc = Document(str(TEMPLATE))
            body = doc.element.body
            for el in list(body):
                if not el.tag.endswith("sectPr"):
                    body.remove(el)
            build(doc)
            src = tmp / "Bk_01.docx"
            doc.save(str(src))
            out = tmp / "md" / "Bk_01.md"
            mdPart(src, out, "01")
            return out.read_text(encoding="utf-8")

    def testCodeKeepsFirstLineIndent(self):
        """Khối code bắt đầu bằng dòng thụt lề (đoạn cắt giữa hàm): dòng đầu giữ nguyên thụt lề."""
        md = self._convert(lambda doc: doc.add_paragraph(style="KC NORMAL").add_run("    return x\nprint(1)", style="Command"))
        self.assertEqual(md, "```\n    return x\nprint(1)\n```\n")

    def testDefinitionStaysQuoteEvenIfAllCode(self):
        """Đoạn KC DEF mà toàn bộ chữ là code có xuống dòng vẫn là trích dẫn (>), không thành khối code."""
        md = self._convert(lambda doc: doc.add_paragraph(style="KC DEF").add_run("pip install x\npip install y", style="Command"))
        self.assertTrue(md.startswith("> "), md)
        self.assertNotIn("```", md)


if __name__ == "__main__":
    unittest.main()
