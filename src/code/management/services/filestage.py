"""Writing several files as one step with a database change: every new text goes to a temp file next to its target
first (inside the transaction, so a failure rolls the database back and nothing on disk changes); after the commit
the temp files replace their targets (os.replace), then old files are removed or moved. Used by fieldedit.py."""
from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path


def stageFile(path: Path, text: str) -> Path:
    """Write `text` to a temp file in the folder of `path`; returns the temp file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return Path(tmp)


@dataclass
class Stage:
    """Files to put in place after the commit: (temp, target), files to remove, (file, new place) to move."""
    writes: list[tuple[Path, Path]] = field(default_factory=list)
    removes: list[Path] = field(default_factory=list)
    moves: list[tuple[Path, Path]] = field(default_factory=list)

    def drop(self) -> None:
        """Before the commit something failed: remove the temp files."""
        for tmp, _ in self.writes:
            tmp.unlink(missing_ok=True)

    def finish(self) -> list[str]:
        """After the commit. Returns the problems (empty when every file is in place)."""
        bad, targets = [], {t for _, t in self.writes}
        for tmp, target in self.writes:
            try:
                os.replace(tmp, target)
            except OSError as exc:
                bad.append(f"{target.name}: {exc}")
        for old in self.removes:
            if old not in targets:
                try:
                    old.unlink(missing_ok=True)
                except OSError as exc:
                    bad.append(f"{old.name}: {exc}")
        for src, dst in self.moves:
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), dst)
            except OSError as exc:
                bad.append(f"{src.name}: {exc}")
        return bad
