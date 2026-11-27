import tempfile
import unittest
from pathlib import Path

import tests  # noqa: F401
from utils.runlog import DONE, FAIL, RunLog, eachPart


class RunLogTest(unittest.TestCase):
    def testFormat(self):
        with tempfile.TemporaryDirectory() as tmp:
            with RunLog(3, "Bk", "codex", echo=False, log_dir=Path(tmp)) as log:
                log.part("01", DONE, "xong")
                log.part("02", FAIL, "lỗi: x")
                log.close(1)
            lines = (Path(tmp) / "s3.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "=" * 64)
        self.assertTrue(lines[1].startswith("Step3. Bk | "))
        self.assertTrue(lines[1].endswith(" | codex"))
        self.assertEqual(lines[2:4], ["  [01] xong", "  [02] lỗi: x"])
        self.assertRegex(lines[4], r"^  Tổng: 1 xong, 1 lỗi \| \d+s \| mã thoát 1$")

    def testCtrlC(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KeyboardInterrupt):
                with RunLog(1, "Bk", echo=False, log_dir=Path(tmp)):
                    raise KeyboardInterrupt
            text = (Path(tmp) / "s1.log").read_text(encoding="utf-8")
        self.assertIn("Ctrl+C", text)
        self.assertIn("mã thoát 130", text)


class EachPartTest(unittest.TestCase):
    def testRules(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name in ("a.in", "b.in", "b.out", "c.in"):
                (d / name).write_text("x", encoding="utf-8")

            def work(key, src, out):
                if key == "c":
                    raise ValueError("hỏng")
                out.write_text("y", encoding="utf-8")
                return "xong"

            with RunLog(2, "Bk", echo=False, log_dir=d) as log:
                fails = eachPart(log, ["a", "b", "c", "d"],
                                 lambda k: (d / f"{k}.in", d / f"{k}.out"),
                                 work, False, "chưa có đầu vào")
            lines = (d / "s2.log").read_text(encoding="utf-8").splitlines()[2:6]
        self.assertEqual(fails, ["c"])
        self.assertEqual(lines[0], "  [a] xong")
        self.assertTrue(lines[1].startswith("  [b] đã có"))
        self.assertEqual(lines[2:], ["  [c] lỗi: hỏng", "  [d] chưa có đầu vào"])

    def testStale(self):
        """stale(src, out): kết quả cũ hơn đầu vào thì làm lại dù đã có (PDF cũ hơn PPTX)."""
        import os

        from utils.fileio import isNewer
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src, out = d / "a.in", d / "a.out"
            out.write_text("old", encoding="utf-8")
            src.write_text("x", encoding="utf-8")
            os.utime(out, (1_000_000, 1_000_000))            # kết quả cũ hơn đầu vào
            calls = []

            def work(key, s, o):
                calls.append(key)
                return "xong"

            with RunLog(5, "Bk", echo=False, log_dir=d) as log:
                eachPart(log, ["a"], lambda k: (src, out), work, False, "thiếu")
                self.assertEqual(calls, [])                  # không có stale: bỏ qua như cũ
                eachPart(log, ["a"], lambda k: (src, out), work, False, "thiếu", stale=isNewer)
                self.assertEqual(calls, ["a"])
                os.utime(out, None)                          # kết quả mới hơn: bỏ qua
                os.utime(src, (1_000_000, 1_000_000))
                eachPart(log, ["a"], lambda k: (src, out), work, False, "thiếu", stale=isNewer)
                self.assertEqual(calls, ["a"])


if __name__ == "__main__":
    unittest.main()
