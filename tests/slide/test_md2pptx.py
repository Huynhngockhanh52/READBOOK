"""Bước 4: dựng PowerPoint bằng 2 template thật (base_red, base_blue)."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.shapes.placeholder import PlaceholderPicture

import tests  # noqa: F401
from slide.layout import loadTpl
from slide.md2pptx import inline, makePptx, plain, toParas

SECTION = """## SLIDE 1. Background

**Script:** Giới thiệu **chương**.

### TITLE

Sách Mẫu

### TXT_CHAPTER

Chương Một

## SLIDE 2. 01.tbcontent

**Script:** Hai mục.

### TXT1

01

### TXT2

Mục A

### TXT3

Mô tả A

### TXT4

02

### TXT5

Mục B

### TXT6

Mô tả B

## SLIDE 3. 05.main_img

**Script:** Có hình.

### TITLE

Hình

### TXT1

- Ý một

### IMG1

![Sơ đồ](img/wide.png)

## SLIDE 4. 05.main_img

**Script:** Hình không có.

### TITLE

Thiếu hình

### TXT1

- Ý

### IMG1

img/khong_co.png
"""


class TextTest(unittest.TestCase):
    def testParas(self):
        md = "**Nhóm**\n- Ý một\n  - Ý con\n1. Bước\n# Đề mục\n| a | b |\n|---|---|\ndòng\nnối"
        self.assertEqual(toParas(md), [
            ("**Nhóm**", 0, False), ("Ý một", 0, True), ("Ý con", 1, True),
            ("1. Bước", 0, False), ("**Đề mục**", 0, False), ("a • b", 0, False),
            ("dòng nối", 0, False),
        ])

    def testInline(self):
        self.assertEqual(inline("a **b** *c* `d` [e](http://x) f\\_g"), [
            ("a ", False, False), ("b", True, False), (" ", False, False), ("c", False, True),
            (" ", False, False), ("d", False, False), (" ", False, False), ("e", False, False),
            (" f_g", False, False),
        ])
        self.assertEqual(plain("**A** b\n- c"), "A b\nc")


class BuildTest(unittest.TestCase):
    def build(self, name):
        tmp = Path(self.tmp.name) / name
        src = tmp / "section" / "Bk_01_slide.md"
        src.parent.mkdir(parents=True)
        src.write_text(SECTION, encoding="utf-8")
        img = tmp / "md" / "img" / "wide.png"
        img.parent.mkdir(parents=True)
        Image.new("RGB", (400, 100), "red").save(img)
        out = tmp / f"{name}.pptx"
        note = makePptx(src, out, loadTpl(name), [src.parent, tmp / "md"])
        return note, Presentation(str(out))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def testTemplateTag(self):
        """Tên template ghi vào thuộc tính file, để web biết chương dựng bằng template nào."""
        _, prs = self.build("base_red")
        self.assertEqual(prs.core_properties.category, "template:base_red")

    def testTemplates(self):
        for name in ("base_red", "base_blue"):
            with self.subTest(name):
                note, prs = self.build(name)
                self.assertEqual(note, "xong | 4 slide | thiếu 1 hình")
                self.assertEqual(len(prs.slides), 4)  # slide có sẵn trong template đã bỏ
                cover, toc, pic, nopic = prs.slides
                self.assertEqual(cover.notes_slide.notes_text_frame.text, "Giới thiệu chương.")
                self.assertEqual(len(toc.placeholders), 7)  # 6 ô của 2 mục + chân trang
                foot = [p for p in toc.placeholders if p.placeholder_format.idx == 40]
                self.assertEqual(foot[0].text_frame.text, "Sách Mẫu · Chương Một")
                image = [s for s in pic.placeholders if isinstance(s, PlaceholderPicture)][0]
                box = [p for p in pic.slide_layout.placeholders if p.name == "IMG1"][0]
                self.assertAlmostEqual(image.width / image.height, 4, places=2)  # không cắt
                self.assertEqual(image.crop_left + image.crop_top, 0)
                self.assertGreaterEqual(image.left, box.left)
                self.assertLessEqual(image.left + image.width, box.left + box.width + 1)
                self.assertFalse(any(isinstance(s, PlaceholderPicture) for s in nopic.placeholders))


if __name__ == "__main__":
    unittest.main()
