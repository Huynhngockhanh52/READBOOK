"""Phần chung của hai pipeline: chọn bước, chọn chương, kiểm tra đầu vào, báo kết quả."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import tests  # noqa: F401
from utils.bookdir import Book
from utils.steps import EXIT_ERR, EXIT_OK, EXIT_QUOTA, PipeError, checkInputs, parseSteps, pickKeys, report


class StepsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        work = Path(self.tmp.name)
        self.book = Book("Bk", "pdf", work / "Bk.pdf", work, {"01": 1, "02": 2})
        self.chain = [self.book.donePath, self.book.mdPath, self.book.sumPath,
                      self.book.slidePath, self.book.pptxPath]

    def tearDown(self):
        self.tmp.cleanup()

    def testParse(self):
        self.assertEqual(parseSteps("431"), [1, 3, 4])
        self.assertEqual(pickKeys(self.book, "02, 01"), ["01", "02"])
        for bad in ("15", ""):
            with self.assertRaises(PipeError):
                parseSteps(bad)
        with self.assertRaises(PipeError):
            pickKeys(self.book, "03")

    def testParseFive(self):
        """Slide có 5 bước (5 = PDF); dịch vẫn 4."""
        self.assertEqual(parseSteps("54321", last=5), [1, 2, 3, 4, 5])
        with self.assertRaisesRegex(PipeError, "1-4"):
            parseSteps("5")
        with self.assertRaisesRegex(PipeError, "1-5"):
            parseSteps("6", last=5)

    def testInputs(self):
        needs = {1: "DOCX trong done/", 2: "Markdown"}
        with self.assertRaisesRegex(PipeError, "Chương 01, 02 chưa có DOCX trong done/.*Giới hạn"):
            checkInputs(self.chain, [1, 2], self.book.keys, False, needs)
        self.book.done_dir.mkdir(parents=True)
        for k in self.book.keys:
            self.book.donePath(k).write_text("x")
        checkInputs(self.chain, [1, 2], self.book.keys, False, needs)
        with self.assertRaisesRegex(PipeError, "Chạy --step 1 trước"):
            checkInputs(self.chain, [2], self.book.keys, False, needs)
        checkInputs(self.chain, [3], self.book.keys, False, needs)  # bước 3 không kiểm tra

    def testReport(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(report(self.chain, self.book.keys, [4], [], None, "codex", "lệnh"), EXIT_OK)
            self.assertEqual(report(self.chain, self.book.keys, [4], ["02"], None, "codex", "lệnh"), EXIT_ERR)
            self.assertEqual(report(self.chain, self.book.keys, [4], [], "hết", "codex", "lệnh"), EXIT_QUOTA)
        self.assertIn("Chưa xong: 01, 02", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
