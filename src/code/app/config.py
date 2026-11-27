"""Paths and limits used across the app.

Paths come from READBOOK/config/app.toml; relative paths there are relative to the READBOOK folder.
Environment variables READBOOK_SOURCES / READBOOK_LOGS / READBOOK_DATA / READBOOK_WEB / READBOOK_TRANSLATE /
READBOOK_HOST / READBOOK_PORT override it; READBOOK_SETTINGS points to another settings file (used by tests)."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent             # READBOOK/src/code/app
ROOT_DIR = PKG_DIR.parents[2]                         # READBOOK
WEB_DIR = PKG_DIR / "web"
PROMPT_DIR = ROOT_DIR / "src" / "instructions"
SETTINGS_FILE = ROOT_DIR / "config" / "app.toml"

MAX_FIELDS_PER_BOOK = 5      # mirrored by the trigger in db/schema.sql
MAX_FIELD_DEPTH = 3          # mirrored by the CHECK in db/schema.sql
STATUSES = ("chua_doc", "dang_doc", "da_doc")
LEVELS = ("co_ban", "trung_cap", "nang_cao")
MARKS = ("yeu_thich", "chu_y", "quan_trong", "xem_them", "chua_day_du")   # the admin's marks on a book (migrate_007)
FORMATS = ("pdf", "epub")

DEFAULTS = {
    "sources_dir": "BOOKS",
    "logs_dir": "data/management/history",
    "data_dir": "data/management",
    "web_dir": "src/code/app/web",
    "translate_dir": "data",
    "host": "127.0.0.1",
    "port": 8765,
}


@dataclass(frozen=True)
class Settings:
    sources_dir: Path
    logs_dir: Path
    data_dir: Path
    web_dir: Path
    host: str = "127.0.0.1"
    port: int = 8765
    log_root: Path | None = None       # folder the move log's absolute paths start from (history only)
    translate_dir: Path | None = None  # data/: the translate folders data/<year>/<title>/ (None: READBOOK/data)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "library.db"

    @property
    def covers_dir(self) -> Path:
        return self.data_dir / "covers"

    @property
    def taxonomy_file(self) -> Path:
        return self.data_dir / "taxonomy.txt"

    @property
    def meta_dir(self) -> Path:
        return self.data_dir / "meta"

    @property
    def summary_dir(self) -> Path:
        """One Markdown file per book written by the LLM step (data/summaries/<stem>.md)."""
        return self.data_dir / "summaries"

    @property
    def term_dir(self) -> Path:
        """Terminology: sổ tay, Index trích, terminology.db (data/terminology/)."""
        return (self.translate_dir or ROOT_DIR / "data") / "terminology"

    @property
    def local_url(self) -> str:
        """Address to open on this computer (0.0.0.0 is not a browsable address)."""
        host = "127.0.0.1" if self.host in ("0.0.0.0", "::") else self.host
        return f"http://{host}:{self.port}"


def _read_file(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("rb") as f:
        return tomllib.load(f)


def load_settings() -> Settings:
    env = os.environ.get
    file = Path(env("READBOOK_SETTINGS", SETTINGS_FILE))
    values = {**DEFAULTS, **_read_file(file)}

    def path(key: str, env_name: str) -> Path:
        p = Path(env(env_name) or values[key])
        return p if p.is_absolute() else (ROOT_DIR / p).resolve()

    return Settings(
        sources_dir=path("sources_dir", "READBOOK_SOURCES"),
        logs_dir=path("logs_dir", "READBOOK_LOGS"),
        data_dir=path("data_dir", "READBOOK_DATA"),
        web_dir=path("web_dir", "READBOOK_WEB"),
        host=env("READBOOK_HOST") or values["host"],
        port=int(env("READBOOK_PORT") or values["port"]),
        translate_dir=path("translate_dir", "READBOOK_TRANSLATE"),
        log_root=Path(values["log_root"]) if values.get("log_root") else None,
    )
