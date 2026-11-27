"""Xếp khung chữ OCR thành dòng/đoạn (không cần cài thư viện OCR)."""

import unittest

import tests  # noqa: F401
from translate.ocr.layout import Box, pageText, toBox


def box(x0, y0, text, w=100, h=10):
    return Box(x0, y0, x0 + w, y0 + h, text, 0.9)


class LayoutTest(unittest.TestCase):
    def testToBox(self):
        got = toBox([[5, 2], [50, 3], [50, 12], [4, 11]], " Hi ", "0.95")
        self.assertEqual(got, Box(4, 2, 50, 12, "Hi", 0.95))

    def testParas(self):
        boxes = [
            box(120, 0, "world", w=380),  # cùng dòng, khung bên phải
            box(0, 1, "Hello", w=100),
            box(0, 14, "second line full width", w=500),
            box(0, 28, "end.", w=100),         # dòng ngắn -> hết đoạn
            box(0, 42, "New para", w=500),
            box(0, 70, "After gap", w=500),    # cách xa -> đoạn mới
        ]
        self.assertEqual(
            pageText(boxes),
            "Hello world\nsecond line full width\nend.\n\nNew para\n\nAfter gap",
        )

    def testColumns(self):
        boxes = [box(300, 0, "R1", w=200), box(0, 0, "L1", w=200),
                 box(0, 12, "L2", w=200), box(300, 12, "R2", w=200)]
        self.assertEqual(pageText(boxes, cols=2, width=600), "L1\nL2\n\nR1\nR2")

    def testEmpty(self):
        self.assertEqual(pageText([box(0, 0, "  ".strip())]), "")


if __name__ == "__main__":
    unittest.main()
