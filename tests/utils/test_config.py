import tempfile
import unittest
from pathlib import Path

import tests  # noqa: F401
from utils.config import ConfigError, loadSplit, partSuffix


class ConfigTest(unittest.TestCase):
    def testSuffix(self):
        self.assertEqual(partSuffix("01"), "_01")
        self.assertEqual(partSuffix("_01"), "_01")
        with self.assertRaises(ConfigError):
            partSuffix("a/b")

    def testLoadSplitWithoutClassification(self):
        """env_split.py chỉ còn dùng cho công cụ chuyển dữ liệu: không bắt buộc classification."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "env_split.py"
            cfg_path.write_text('pdf_splits = {"Bk": {"01": (1, 2)}}\nepub_splits = {"Ep": {"01": 5}}\n',
                                encoding="utf-8")
            cfg = loadSplit(cfg_path)
        self.assertEqual(cfg.pdf, {"Bk": {"01": (1, 2)}})
        self.assertEqual(cfg.epub, {"Ep": {"01": 5}})
        self.assertFalse(hasattr(cfg, "groups"))

    def testLoadSplitBadType(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "env_split.py"
            cfg_path.write_text("pdf_splits = []\n", encoding="utf-8")
            with self.assertRaises(ConfigError):
                loadSplit(cfg_path)


if __name__ == "__main__":
    unittest.main()


def test_short_paths_keeps_only_file_names():
    from utils.config import shortPaths
    text = r"Package not found at 'C:\Users\A\data\2024\X\X_01.pptx' (also E:/data/x/y.docx)"
    assert shortPaths(text) == "Package not found at 'X_01.pptx' (also y.docx)"
    assert shortPaths("no path here") == "no path here"
