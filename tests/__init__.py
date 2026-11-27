"""Test cho READBOOK. Chạy: python -m unittest discover -s tests -t . -v"""

import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1] / "src" / "code"
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))
