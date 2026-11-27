"""Bước 2 (tóm tắt) và bước 3 (nội dung slide) với model giả."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tests  # noqa: F401
from slide.layout import Tpl
from slide.sum2slide import slideBook
from slide.summary import sumBook
from utils import runlog
from utils.bookdir import Book
from utils.llm import LlmOpt, QuotaError, SetupError
from utils.runlog import RunLog

OPT = LlmOpt(model="codex", prompt="P", limit=30)
TPL = Tpl("t", Path("t.pptx"), {"Background": ("TITLE",), "03.main_def": ("TITLE", "TXT1")}, "")
SLIDES = [
    "## SLIDE 1. Background\n\n**Script:** a\n\n### TITLE\n\nSách",
    "## SLIDE 1. 03.main_def\n\n**Script:** b\n\n### TITLE\n\nMục\n\n### TXT1\n\n- x",
]


class Fake:
    """Model giả: trả lần lượt replies (hết thì lặp lại cái cuối); quota=True thì hết quota."""

    def __init__(self, replies=("OK",), quota=False):
        self.replies = list(replies)
        self.quota = quota
        self.sent = []
        self.starts = 0

    def start(self):
        self.starts += 1

    def send(self, content):
        if self.quota:
            raise QuotaError("usage limit")
        self.sent.append(content)
        return self.replies[min(len(self.sent), len(self.replies)) - 1]


class StepTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        work = Path(self.tmp.name)
        self.book = Book("Bk", "pdf", work / "Bk.pdf", work, {"01": (1, 1), "02": (2, 2)})
        for k in self.book.keys:
            self.write(self.book.mdPath(k), f"# Mục {k}\n\nĐoạn một khá dài.\n\nĐoạn hai.")

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run2(self, step, fake, opt=OPT):
        with mock.patch.object(runlog, "openBackend", return_value=fake):
            with RunLog(step, "Bk", echo=False, log_dir=self.book.work, kind="slide") as log:
                if step == 2:
                    fails = sumBook(self.book, self.book.keys, opt, False, log)
                else:
                    fails = slideBook(self.book, self.book.keys, opt, TPL, False, log)
        text = (self.book.work / f"slide{step}.log").read_text(encoding="utf-8")
        return fails, log.quota, text

    def testSummaryChunks(self):
        fake = Fake(["S1", "S2"])
        fails, _, text = self.run2(2, fake)
        self.assertEqual(fails, [])
        self.assertEqual(fake.starts, 2)  # mỗi chương một hội thoại
        self.assertEqual(fake.sent[:2], ["# Mục 01\n\nĐoạn một khá dài.", "Đoạn hai."])
        self.assertEqual(self.book.sumPath("01").read_text(encoding="utf-8"), "S1\n\nS2\n")
        self.assertIn("[01] xong | 2 phiên", text)
        self.assertTrue(text.splitlines()[1].startswith("Slide2. Bk"))

    def testSummaryWhole(self):
        fake = Fake(["S"])
        self.run2(2, fake, LlmOpt(model="codex", prompt="P"))
        self.assertEqual(fake.sent[0], "# Mục 01\n\nĐoạn một khá dài.\n\nĐoạn hai.")  # giữ nguyên

    def testSlides(self):
        for k in self.book.keys:
            self.write(self.book.sumPath(k), "# Tóm tắt\n\nPhần một dài.\n\nPhần hai.")
        fails, _, text = self.run2(3, Fake(SLIDES))
        self.assertEqual(fails, [])
        out = self.book.slidePath("01").read_text(encoding="utf-8")
        self.assertIn("## SLIDE 1. Background", out)
        self.assertIn("## SLIDE 2. 03.main_def", out)  # 2 phần nối lại, đánh số liên tục
        self.assertIn("[01] xong | 2 phiên | 2 slide", text)

    def testBadSlides(self):
        for k in self.book.keys:
            self.write(self.book.sumPath(k), "# Tóm tắt")
        fails, _, text = self.run2(3, Fake(["## SLIDE 1. Lạ\n\n**Script:** a"]))
        self.assertEqual(fails, ["01", "02"])
        self.assertFalse(self.book.slidePath("01").exists())
        self.assertIn("layout 'Lạ' không có trong template", text)

    def testQuota(self):
        fails, quota, text = self.run2(2, Fake(quota=True))
        self.assertEqual((fails, quota), ([], "usage limit"))
        self.assertIn("[01] dừng ở phiên 1/2: hết quota, lần sau tóm tắt lại cả chương", text)
        self.assertIn("[02] chưa tóm tắt (hết quota)", text)

    def testSetupStops(self):
        with mock.patch.object(runlog, "openBackend", side_effect=SetupError("thiếu codex")):
            with self.assertRaises(SetupError):
                with RunLog(2, "Bk", echo=False, log_dir=self.book.work, kind="slide") as log:
                    sumBook(self.book, self.book.keys, OPT, False, log)


if __name__ == "__main__":
    unittest.main()
