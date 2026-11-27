"""Định dạng slide Markdown: đọc, kiểm tra, ghi lại."""

import unittest

import tests  # noqa: F401
from slide.slidemd import Slide, SlideError, checkSlides, parseSlides, renderSlides

LAYOUTS = {"Background": ("TITLE", "TXT_CHAPTER"), "03.main_def": ("TITLE", "SUBTITLE", "TXT1")}

TEXT = """Lời dẫn của model, bị bỏ qua.

## SLIDE 1. Background

**Script:** Mở đầu
chương.

### TITLE

Sách

### TXT_CHAPTER

Chương 1

## SLIDE 7. 03.main_def

**Script:** Nội dung.

### TITLE

Mục A

### SUBTITLE

### TXT1

- Ý một
```python
### KHÔNG_PHẢI_Ô
```
"""


class ParseTest(unittest.TestCase):
    def testParse(self):
        s = parseSlides(TEXT)
        self.assertEqual([x.layout for x in s], ["Background", "03.main_def"])
        self.assertEqual(s[0].script, "Mở đầu\nchương.")
        self.assertEqual(s[0].fields, {"TITLE": "Sách", "TXT_CHAPTER": "Chương 1"})
        self.assertNotIn("SUBTITLE", s[1].fields)  # ô trống coi như không có
        self.assertIn("### KHÔNG_PHẢI_Ô", s[1].fields["TXT1"])  # trong code block

    def testRenderRoundTrip(self):
        s = parseSlides(TEXT)
        out = renderSlides(s)
        self.assertTrue(out.startswith("## SLIDE 1. Background\n\n**Script:** Mở đầu"))
        self.assertIn("## SLIDE 2. 03.main_def", out)  # đánh số lại liên tục
        self.assertEqual(parseSlides(out), s)

    def testBadText(self):
        with self.assertRaises(SlideError):
            parseSlides("không có slide nào")
        with self.assertRaises(SlideError):
            parseSlides("## SLIDE 1. Background\nchữ lạc\n**Script:** a")
        with self.assertRaises(SlideError):
            parseSlides("## SLIDE 1. Background\n**Script:** a\n### TITLE\nx\n### TITLE\ny")


class CheckTest(unittest.TestCase):
    def testRules(self):
        checkSlides([Slide("Background", "s", {"TITLE": "x"})], LAYOUTS)
        cases = [
            Slide("Không có", "s"),
            Slide("Background", "s", {"TXT1": "x"}),
            Slide("Background", "", {"TITLE": "x"}),
        ]
        for bad in cases:
            with self.assertRaises(SlideError):
                checkSlides([bad], LAYOUTS)


if __name__ == "__main__":
    unittest.main()
