"""Bước 3 với model giả: dịch đủ mới ghi file, lỗi thì lần sau dịch lại cả chương."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tests  # noqa: F401
from translate.core.en2vi import stripTag, transBook
from utils import runlog
from utils.bookdir import Book
from utils.chunk import makeText
from utils.llm import LlmError, LlmOpt, QuotaError
from utils.runlog import RunLog


class Fake:
    """Model giả: dịch 'X' thành 'VI[X]'; gặp chữ trong fail/quota thì lỗi một lần."""

    def __init__(self, quota=(), fail=()):
        self.quota = list(quota)
        self.fail = list(fail)
        self.sent = []
        self.starts = 0

    def start(self):
        self.starts += 1

    def send(self, content):
        self.sent.append(content)
        for word in self.quota:
            if word in content:
                self.quota.remove(word)
                raise QuotaError("You've hit your usage limit")
        for word in self.fail:
            if word in content:
                self.fail.remove(word)
                raise LlmError("codex exited 1: boom")
        return f"VI[{content}]"


OPT = LlmOpt(model="codex", prompt="P", limit=10)


class BookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        work = Path(self.tmp.name)
        self.book = Book("Bk", "pdf", work / "Bk.pdf", work,
                         {"01": (1, 1), "02": (2, 2), "03": (3, 3)})
        self.book.text_dir.mkdir(parents=True)
        self.book.tran_dir.mkdir(parents=True)
        for k in self.book.keys:
            blocks = [f"Block {k}{c}" for c in "ABC"]  # 3 phiên mỗi chương (limit=10)
            self.book.textPath(k).write_text(makeText(blocks), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run3(self, fake, overwrite=False, keys=None):
        log_dir = self.book.work / "logs"
        with mock.patch.object(runlog, "openBackend", return_value=fake):
            with RunLog(3, "Bk", echo=False, log_dir=log_dir) as log:
                fails = transBook(self.book, keys or self.book.keys, OPT, overwrite, log)
        return fails, log.quota, (log_dir / "s3.log").read_text(encoding="utf-8")

    def tran(self, key):
        return self.book.tranPath(key).read_text(encoding="utf-8")

    def testAllDone(self):
        fake = Fake()
        fails, _, text = self.run3(fake)
        self.assertEqual(fails, [])
        self.assertEqual(fake.starts, 3)  # mỗi chương một hội thoại
        self.assertEqual(self.tran("01"), "VI[Block 01A]\n\nVI[Block 01B]\n\nVI[Block 01C]\n")
        self.assertRegex(text, r"\[01\] xong \| 3 phiên \| VI/EN \d\.\d\d \| \d+s")

    def testQuotaRedo(self):
        fake = Fake(quota=["Block 02B"])
        _, quota, text = self.run3(fake)
        self.assertEqual(quota, "You've hit your usage limit")
        self.assertTrue(self.book.tranPath("01").exists())
        self.assertFalse(self.book.tranPath("02").exists())  # dịch dở thì không ghi file
        self.assertIn("[02] dừng ở phiên 2/3: hết quota, lần sau dịch lại cả chương", text)
        self.assertIn("[03] chưa dịch (hết quota)", text)
        # Chạy lại: 01 bỏ qua, 02 dịch lại từ phiên 1, 03 dịch mới.
        fake = Fake()
        _, quota, text = self.run3(fake)
        self.assertIsNone(quota)
        self.assertEqual(fake.sent[0], "Block 02A")
        self.assertEqual(len(fake.sent), 6)
        self.assertIn("VI[Block 02B]", self.tran("02"))

    def testErrorGoesOn(self):
        fails, _, text = self.run3(Fake(fail=["Block 01C"]))
        self.assertEqual(fails, ["01"])
        self.assertFalse(self.book.tranPath("01").exists())
        self.assertIn("[01] lỗi ở phiên 3/3: codex exited 1: boom", text)
        self.assertTrue(self.book.tranPath("03").exists())  # chương sau vẫn dịch

    def testKeepOld(self):
        self.book.tranPath("01").write_text("cũ", encoding="utf-8")
        _, _, text = self.run3(Fake(), keys=["01"])
        self.assertIn("[01] đã có", text)
        self.run3(Fake(quota=["Block 01A"]), overwrite=True, keys=["01"])
        self.assertEqual(self.tran("01"), "cũ")  # dịch lại thất bại: giữ bản cũ
        self.run3(Fake(), overwrite=True, keys=["01"])
        self.assertTrue(self.tran("01").startswith("VI[Block 01A]"))

    def testLowRatio(self):
        fake = Fake()
        with mock.patch.object(Fake, "send", lambda self, c: "x"):
            _, _, text = self.run3(fake, keys=["01"])
        self.assertIn("⚠ thiếu?", text)


class TagTest(unittest.TestCase):
    def testStrip(self):
        self.assertEqual(stripTag("<van_ban>\n# A\n</van_ban>"), "# A")
        self.assertEqual(stripTag("# A <van_ban>"), "# A <van_ban>")


if __name__ == "__main__":
    unittest.main()
