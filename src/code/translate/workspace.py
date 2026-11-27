"""Thư mục làm việc của một cuốn dịch: data/<năm>/<Tên sách>/ và file book.toml.

Tên thư mục lấy từ tên file sách trong thư viện (BOOKS/<stem>.pdf|.epub):
    "Prompt Engineering for LLMs (2025)"  ->  data/2025/Prompt Engineering for LLMs/
    sách không có "(YYYY)"                 ->  data/unknown/<tên>/

book.toml thay cho pdf_splits / epub_splits / classification của env_split.py:
tên sách, file nguồn, loại (pdf | epub), tuỳ chọn lần chạy gần nhất và bảng chương.
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from utils.config import ConfigError, checkName, getRoot
from utils.fileio import writeAtomic


UNKNOWN = "unknown"
TOML = "book.toml"
KINDS = ("pdf", "epub")
YEAR_RE = re.compile(r"\s*\((\d{4})\)")
HEADER = "# Do app ghi; sửa tay được. Thứ tự [[chapters]] là thứ tự chương.\n"


@dataclass
class Chapter:
    key: str
    title: str = ""
    pages: list[int] | None = None        # PDF: [trang đầu, trang cuối], đánh số từ 1
    spine: int | list[int] | None = None  # EPUB: vị trí spine, một số hoặc [đầu, cuối]


@dataclass
class BookCfg:
    title: str
    stem: str      # tên file sách trong thư viện (không đuôi)
    source: str    # đường dẫn file sách, tương đối theo READBOOK nếu nằm trong đó
    kind: str      # "pdf" | "epub"
    options: dict[str, Any] = field(default_factory=dict)
    chapters: list[Chapter] = field(default_factory=list)


def dataRoot() -> Path:
    return getRoot() / "data"


def splitStem(stem: str) -> tuple[str, str]:
    """'Tên (2025) MEAP' -> ('Tên MEAP', '2025'); không có năm -> (tên, 'unknown')."""
    m = YEAR_RE.search(stem)
    year = m.group(1) if m else UNKNOWN
    title = YEAR_RE.sub(" ", stem, count=1) if m else stem
    title = re.sub(r"\s+", " ", title).strip().rstrip(".").strip()
    return title, year


def bookFolder(stem: str, root: Path | None = None) -> Path:
    title, year = splitStem(stem)
    return (root or dataRoot()) / year / title


def checkYear(year: str) -> str:
    if year != UNKNOWN and not re.fullmatch(r"\d{4}", year or ""):
        raise ConfigError(f"Năm không hợp lệ: {year!r}")
    return year


def folderOf(year: str, title: str, root: Path | None = None) -> Path:
    """Thư mục của một cuốn dịch đã có; tên lạ hay không có book.toml thì ConfigError."""
    checkYear(year)
    checkName(title, "Tên sách")
    folder = (root or dataRoot()) / year / title
    if not (folder / TOML).is_file():
        raise ConfigError(f"Không có cuốn dịch {year}/{title}")
    return folder


def bookIdOf(folder: Path) -> tuple[str, str]:
    return folder.parent.name, folder.name


def normKey(raw: Any) -> str:
    """Khoá chương: bỏ dấu '_' ở đầu ('_part1' -> 'part1'), phải là tên file hợp lệ."""
    key = checkName(raw, "Khoá chương").lstrip("_")
    return checkName(key, "Khoá chương")


# ---------- book.toml ----------

def tomlValue(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, str):
        return json.dumps(val, ensure_ascii=False)       # chuỗi JSON cũng là chuỗi TOML hợp lệ
    if isinstance(val, list):
        return "[" + ", ".join(tomlValue(v) for v in val) + "]"
    raise ConfigError(f"Không ghi được giá trị {val!r} vào {TOML}")


def toToml(cfg: BookCfg) -> str:
    lines = [HEADER.rstrip("\n")]
    for name in ("title", "stem", "source", "kind"):
        lines.append(f"{name} = {tomlValue(getattr(cfg, name))}")
    lines += ["", "[options]"] + [f"{tomlKey(k)} = {tomlValue(v)}" for k, v in cfg.options.items()]
    for ch in cfg.chapters:
        lines += ["", "[[chapters]]", f"key = {tomlValue(ch.key)}", f"title = {tomlValue(ch.title)}"]
        if ch.pages is not None:
            lines.append(f"pages = {tomlValue(ch.pages)}")
        if ch.spine is not None:
            lines.append(f"spine = {tomlValue(ch.spine)}")
    return "\n".join(lines) + "\n"


def writeBook(folder: Path, cfg: BookCfg) -> Path:
    path = folder / TOML
    writeAtomic(path, toToml(cfg))
    return path


OPT_HEAD = re.compile(r"^\s*\[\s*options\s*\]\s*(#.*)?$")
ANY_HEAD = re.compile(r"^\s*\[")
BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+$")


def tomlKey(key: str) -> str:
    """Khoá TOML: chữ không dấu thì để trần, còn lại (có dấu, khoảng trắng: "ghi chú") thì đặt trong ngoặc kép."""
    return key if BARE_KEY.match(key) else json.dumps(key, ensure_ascii=False)


def parses(text: str) -> dict[str, Any] | None:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return None


def splitNote(line: str) -> tuple[str, str]:
    """'model = "x"  # ghi chú' -> ('model = "x"', '  # ghi chú'): dấu # đầu tiên nằm ngoài chuỗi."""
    for i, ch in enumerate(line):
        if ch == "#" and parses(line[:i]) is not None:
            j = len(line[:i].rstrip())
            return line[:j], line[j:]
    return line, ""


def optionLines(body: list[str], options: dict[str, Any]) -> list[str] | None:
    """Các dòng mới của bảng [options]: dòng có giá trị không đổi giữ nguyên như đã gõ, dòng đổi giá trị giữ cách viết
    khoá và ghi chú cuối dòng, khoá bị bỏ thì bỏ dòng, khoá mới thêm sau khoá cuối cùng. None: có dòng không hiểu
    được (giá trị nhiều dòng, khoá có dấu chấm…) — khi đó không sửa gì."""
    out: list[str] = []
    seen: set[str] = set()
    last = -1                                           # index in out of the last key line
    for line in body:
        if not line.strip() or line.strip().startswith("#"):
            out.append(line)
            continue
        code, note = splitNote(line)
        pair = parses(code)
        if pair is None or len(pair) != 1:
            return None
        (key, val), = pair.items()
        if isinstance(val, dict):                       # a dotted key: options.x.y
            return None
        seen.add(key)
        if key not in options:
            continue
        new = options[key]
        if new == val and type(new) is type(val):
            out.append(line)
        else:
            spelled = code.split("=", 1)[0].rstrip()
            if (parses(f"{spelled} = 0") or {}).keys() != {key}:
                spelled = tomlKey(key)
            out.append(f"{spelled} = {tomlValue(new)}{note}")
        last = len(out) - 1
    added = [f"{tomlKey(k)} = {tomlValue(v)}" for k, v in options.items() if k not in seen]
    out[last + 1:last + 1] = added
    return out


def sameOptions(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Bằng nhau cả kiểu: ocr = 1 gõ tay khác ocr = true (1 == True trong Python)."""
    return a.keys() == b.keys() and all(type(a[k]) is type(b[k]) and a[k] == b[k] for k in a)


def writeOptions(folder: Path, options: dict[str, Any]) -> bool:
    """Chỉ sửa bảng [options] của book.toml (anh/chị thường gõ tay file này): mọi chỗ khác giữ nguyên từng chữ, kể cả
    ghi chú; trong [options], dòng không đổi giữ nguyên, ghi chú cuối dòng giữ. Tuỳ chọn không đổi thì không ghi gì.
    Không sửa được một cách chắc chắn (kết quả đọc lại khác dự kiến) thì để nguyên file: ghi nhớ tuỳ chọn chỉ là cho
    tiện, không đáng làm hỏng hay ghi lại cả file. Trả về True khi đã ghi."""
    cfg = readBook(folder)
    if sameOptions(cfg.options, options):
        return False
    path = folder / TOML
    raw = path.read_bytes().decode("utf-8-sig")
    crlf = "\r\n" in raw                             # a file saved with Windows line ends keeps them
    old = raw.replace("\r\n", "\n")
    lines = old.split("\n")
    start = next((i for i, line in enumerate(lines) if OPT_HEAD.match(line)), None)
    if start is None:                                   # no [options] yet: put it before the first table
        at = next((i for i, line in enumerate(lines) if ANY_HEAD.match(line)), len(lines))
        while at > 0 and lines[at - 1].strip().startswith("#"):    # above the comment that belongs to that table
            at -= 1
        lines[at:at] = ["[options]", *(f"{tomlKey(k)} = {tomlValue(v)}" for k, v in options.items()), ""]
    else:
        end = next((i for i in range(start + 1, len(lines)) if ANY_HEAD.match(lines[i])), len(lines))
        body = optionLines(lines[start + 1:end], options)
        if body is None:
            return False
        lines[start + 1:end] = body
    text = "\n".join(lines)
    before, after = parses(old), parses(text)
    if before is None or after is None or after.get("options") != options or \
            {k: v for k, v in after.items() if k != "options"} != {k: v for k, v in before.items() if k != "options"}:
        return False                                    # could not be done safely: the file stays as typed
    writeAtomic(path, text.replace("\n", "\r\n") if crlf else text)
    return True


def isRange(val: Any) -> bool:
    return (isinstance(val, list) and len(val) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) for v in val))


def readChapter(raw: Any, where: str) -> Chapter:
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: mỗi [[chapters]] phải là một bảng")
    pages, spine = raw.get("pages"), raw.get("spine")
    if pages is not None and not isRange(pages):
        raise ConfigError(f"{where}: pages phải là [trang đầu, trang cuối], đang là {pages!r}")
    if spine is not None and not (isRange(spine) or (isinstance(spine, int) and not isinstance(spine, bool))):
        raise ConfigError(f"{where}: spine phải là một số hoặc [đầu, cuối], đang là {spine!r}")
    title = raw.get("title", "")
    if not isinstance(title, str):
        raise ConfigError(f"{where}: title phải là chuỗi")
    return Chapter(normKey(raw.get("key")), title, pages, spine)


def readBook(folder: Path) -> BookCfg:
    path = folder / TOML
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8-sig"))    # -sig: "UTF-8 with BOM" from some editors
    except FileNotFoundError:
        raise ConfigError(f"Không có {path}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ConfigError(f"Lỗi khi đọc {path}: {exc}") from exc
    for name in ("title", "stem", "source", "kind"):
        if not isinstance(data.get(name), str) or not data[name].strip():
            raise ConfigError(f"{path}: thiếu {name}")
    if data["kind"] not in KINDS:
        raise ConfigError(f"{path}: kind phải là pdf hoặc epub")
    options = data.get("options", {})
    if not isinstance(options, dict):
        raise ConfigError(f"{path}: [options] phải là một bảng")
    chapters = [readChapter(c, f"{path} chương {i + 1}") for i, c in enumerate(data.get("chapters", []))]
    return BookCfg(data["title"], data["stem"], data["source"], data["kind"], options, chapters)


def sourceText(src: Path) -> str:
    """Đường dẫn file sách ghi vào book.toml: tương đối theo READBOOK nếu nằm trong đó."""
    try:
        return src.relative_to(getRoot().absolute()).as_posix()
    except ValueError:
        return str(src)


def createBook(src: Path, root: Path | None = None) -> Path:
    """Tạo data/<năm>/<tên>/book.toml cho file sách, với bảng chương gợi ý từ mục lục."""
    from translate.suggest import suggestChapters   # suggest dùng Chapter của module này

    src = Path(src).expanduser().absolute()
    kind = {".pdf": "pdf", ".epub": "epub"}.get(src.suffix.lower())
    if kind is None:
        raise ConfigError(f"Chỉ hỗ trợ .pdf và .epub: {src.name}")
    if not src.is_file():
        raise ConfigError(f"Không tìm thấy file sách: {src}")
    folder = bookFolder(src.stem, root)
    if (folder / TOML).exists():
        raise ConfigError(f"{folder} đã có {TOML}; sửa file đó hoặc dùng nút Gợi ý lại trên web.")
    title, _ = splitStem(src.stem)
    writeBook(folder, BookCfg(title, src.stem, sourceText(src), kind, {}, suggestChapters(src, kind)))
    return folder


def yearOrder(name: str) -> tuple[int, int]:
    return (1, 0) if name == UNKNOWN else (0, -int(name))


def listBooks(root: Path | None = None) -> list[Path]:
    """Các thư mục sách có book.toml: năm mới trước, 'unknown' cuối; trong một năm theo tên."""
    root = root or dataRoot()
    if not root.is_dir():
        return []
    years = [d for d in root.iterdir() if d.is_dir() and (d.name == UNKNOWN or re.fullmatch(r"\d{4}", d.name))]
    out: list[Path] = []
    for year in sorted(years, key=lambda d: yearOrder(d.name)):
        out += sorted((d for d in year.iterdir() if (d / TOML).is_file()), key=lambda d: d.name.casefold())
    return out
