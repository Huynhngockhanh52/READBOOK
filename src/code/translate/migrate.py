#!/usr/bin/env python3
"""Chuyển dữ liệu dịch cũ từ datas/<NHÓM>/<Tên_cũ>/ sang data/<năm>/<Tên sách>/. Chỉ CHÉP, không sửa datas/.

    python src/code/translate/migrate.py            lập danh sách đối chiếu logs/migrate_datas.tsv + .html
    python src/code/translate/migrate.py --apply    chép theo danh sách (sửa cột stem trong .tsv trước nếu đoán sai)

- Tên cũ (Prompt_Engineering_for_LLM) được đoán ghép với một cuốn trong BOOKS/ (Prompt Engineering for LLMs (2025)).
- File đúng mẫu được đổi tên theo cấu trúc mới (tran/X_01_vi.md -> trans/md/01.md ...); file khác chép nguyên vào _old/.
- book.toml: bảng chương lấy từ env_split.py (pdf_splits / epub_splits) nếu có, không thì từ các khoá tìm thấy trong tên file.
- Cuốn đã có book.toml thì bỏ qua, không ghi đè.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import html as htmlmod
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

CODE_DIR = Path(__file__).resolve().parents[1]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from translate.workspace import TOML, BookCfg, Chapter, bookFolder, normKey, sourceText, splitStem, writeBook  # noqa: E402
from utils.config import ConfigError, SplitCfg, getRoot, loadSplit  # noqa: E402
from utils.console import setUtf8  # noqa: E402


STD = ("part", "text", "tran", "docx", "done", "slide")
FIELDS = ("old", "name", "stem", "score", "kind", "target", "keys", "status", "note")
MIN_SCORE = 0.6
FRONT = ("preface", "foreword", "introduction", "intro", "prologue")
STATUS_TEXT = {
    "ok": "sẽ chép", "no_match": "chưa ghép được sách", "dup": "nhiều thư mục cũ cùng một cuốn",
    "exists": "đã có book.toml, bỏ qua", "no_format": "BOOKS không có đúng định dạng",
}


# ---------- tìm và ghép ----------

def isOldBook(folder: Path) -> bool:
    if any((folder / s).is_dir() for s in STD):
        return True
    return any(folder.glob(f"{glob_escape(folder.name)}_*.pdf"))


def glob_escape(name: str) -> str:
    return re.sub(r"([\[\]*?])", r"[\1]", name)


def findOld(datas: Path) -> list[Path]:
    """Các thư mục sách cũ trong datas/ (trừ ROOT/); không đi vào bên trong một thư mục sách."""
    out: list[Path] = []

    def walk(folder: Path) -> None:
        for d in sorted(p for p in folder.iterdir() if p.is_dir()):
            if folder == datas and d.name == "ROOT":
                continue
            if isOldBook(d):
                out.append(d)
            else:
                walk(d)

    if datas.is_dir():
        walk(datas)
    return out


def normName(text: str) -> str:
    text = re.sub(r"\(\d{4}\)", " ", text.lower())
    text = re.sub(r"[_\-]+", " ", text)
    text = re.sub(r"[^\w ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def matchStem(name: str, stems: list[str]) -> tuple[str | None, float]:
    """Cuốn trong BOOKS gần tên cũ nhất; điểm < 0.6 thì (None, điểm)."""
    want = normName(name)
    best, score = None, 0.0
    for stem in stems:
        s = difflib.SequenceMatcher(None, want, normName(stem)).ratio()
        if s > score:
            best, score = stem, s
    return (best if score >= MIN_SCORE else None), score


def oldKind(folder: Path) -> str:
    if (folder / "manifest.json").is_file() or any((folder / "part").glob("*.xhtml")):
        return "epub"
    return "pdf"


# ---------- đổi tên file ----------

def keyOf(stem: str, name: str, suffix: str = "") -> str | None:
    pre = f"{name}_"
    if not stem.startswith(pre):
        return None
    key = stem[len(pre):]
    if suffix:
        if not key.endswith(suffix):
            return None
        key = key[: -len(suffix)]
    try:
        return normKey(key)
    except ConfigError:
        return None


def mapFile(rel: Path, name: str, title: str) -> Path | None:
    """Đường dẫn cũ (tính từ thư mục sách cũ) -> đường dẫn mới; None = chép vào _old/."""
    parts = rel.parts
    if rel == Path("manifest.json"):
        return Path("trans", "manifest.json")
    if len(parts) == 4 and parts[:3] == ("slide", "md", "img"):
        return Path(*parts)
    if len(parts) == 2:
        sub, file = parts
        stem, ext = Path(file).stem, Path(file).suffix.lower()
        rules = {("part", ".pdf"): ("", "trans/part/{k}.pdf"), ("part", ".xhtml"): ("", "trans/part/{k}.xhtml"),
                 ("text", ".txt"): ("_text", "trans/text/{k}.txt"), ("tran", ".md"): ("_vi", "trans/md/{k}.md"),
                 ("docx", ".docx"): ("", "trans/docx/{t}_{k}.docx"), ("done", ".docx"): ("", "trans/done/{t}_{k}.docx")}
    elif len(parts) == 3 and parts[0] == "slide":
        sub, file = parts[1], parts[2]
        stem, ext = Path(file).stem, Path(file).suffix.lower()
        rules = {("md", ".md"): ("", "slide/md/{k}.md"), ("sum", ".md"): ("_sum", "slide/sum/{k}.md"),
                 ("section", ".md"): ("_slide", "slide/section/{k}.md"),
                 ("pptx", ".pptx"): ("", "slide/pptx/{t}_{k}.pptx")}
    else:
        return None
    rule = rules.get((sub, ext))
    if rule is None:
        return None
    key = keyOf(stem, name, rule[0])
    return Path(rule[1].format(k=key, t=title)) if key else None


def keyOfTarget(target: Path, title: str) -> str | None:
    if target.parts[:2] not in (("trans", "part"), ("trans", "text"), ("trans", "md"), ("trans", "docx"),
                                ("trans", "done")):
        return None
    stem = target.stem
    return stem[len(title) + 1:] if stem.startswith(f"{title}_") else stem


def filesOf(folder: Path) -> list[Path]:
    return sorted(p.relative_to(folder) for p in folder.rglob("*") if p.is_file())


# ---------- lập danh sách ----------

def naturalKey(key: str) -> tuple:
    rank = 0 if key in FRONT else 1 if key[:1].isdigit() else 2
    return (rank, [int(s) if s.isdigit() else s for s in re.split(r"(\d+)", key)])


def planMigration(datas: Path, books_dir: Path, split: SplitCfg | None, root: Path,
                  stems: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Mỗi thư mục cũ một dòng {old, name, stem, score, kind, target, keys, status, note}.
    stems: {old: stem} do anh/chị sửa trong file đối chiếu (bỏ qua bước đoán)."""
    split = split or SplitCfg({}, {})
    book_stems = sorted({p.stem for p in books_dir.iterdir() if p.suffix.lower() in (".pdf", ".epub")}) \
        if books_dir.is_dir() else []
    rows = []
    for folder in findOld(datas):
        old = folder.relative_to(datas).as_posix()
        if stems is not None and old in stems:
            stem, score = (stems[old] or None), (1.0 if stems[old] else 0.0)
        else:
            stem, score = matchStem(folder.name, book_stems)
        kind = oldKind(folder)
        title = splitStem(stem)[0] if stem else folder.name
        keys = sorted({k for rel in filesOf(folder)
                       if (dst := mapFile(rel, folder.name, title)) and (k := keyOfTarget(dst, title))}, key=naturalKey)
        rows.append({"old": old, "name": folder.name, "stem": stem or "", "score": round(score, 2), "kind": kind,
                     "target": "", "keys": ",".join(keys), "status": "", "note": ""})
    counts = Counter(r["stem"] for r in rows if r["stem"])
    for row in rows:
        stem, notes = row["stem"], []
        plan = (split.pdf if row["kind"] == "pdf" else split.epub).get(row["name"])
        if plan is None:
            notes.append("không có trong env_split: chương lấy theo tên file, chưa có khoảng trang")
        else:
            extra = [k for k in row["keys"].split(",") if k and k not in {normKey(x) for x in plan}]
            if extra:
                notes.append(f"khoá có file nhưng không có trong env_split: {', '.join(extra)}")
        if not stem:
            row["status"] = "no_match"
        elif stem not in book_stems:
            row["status"] = "no_match"
            notes.insert(0, f"không có '{stem}' trong BOOKS")
        else:
            target = bookFolder(stem, root)
            row["target"] = f"{target.parent.name}/{target.name}"
            if counts[stem] > 1:
                row["status"] = "dup"
            elif (target / TOML).exists():
                row["status"] = "exists"
            elif not (books_dir / f"{stem}.{row['kind']}").is_file():
                row["status"] = "no_format"
                notes.insert(0, f"BOOKS không có bản .{row['kind']} của cuốn này")
            else:
                row["status"] = "ok"
        row["note"] = "; ".join(notes)
    return rows


# ---------- chép ----------

def chaptersFor(name: str, kind: str, split: SplitCfg, keys: list[str], titles: dict[str, str]) -> list[Chapter]:
    plan = (split.pdf if kind == "pdf" else split.epub).get(name) or {}
    chapters: list[Chapter] = []
    for raw, rng in plan.items():
        key = normKey(raw)
        rng = list(rng) if isinstance(rng, (tuple, list)) else rng
        chapters.append(Chapter(key, titles.get(key, ""), pages=rng if kind == "pdf" else None,
                                spine=rng if kind == "epub" else None))
    have = {c.key for c in chapters}
    chapters += [Chapter(k, titles.get(k, "")) for k in sorted(set(keys) - have, key=naturalKey)]
    return chapters


def fixManifest(path: Path, work: Path, title: str, kind: str, source: Path) -> dict[str, str]:
    """Ghi lại đường dẫn trong manifest.json theo cấu trúc mới; trả về {khoá: tên chương}."""
    from utils.bookdir import Book                     # tránh vòng import khi chạy như script

    try:
        mani = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    book = Book(title, kind, source, work, {})
    rel = lambda p: p.relative_to(work).as_posix()      # noqa: E731
    titles: dict[str, str] = {}
    for part in mani.get("parts") or []:
        if not isinstance(part, dict) or "key" not in part:
            continue
        try:
            key = normKey(part["key"])
        except ConfigError:
            continue
        titles[key] = part.get("title") or ""
        part["output"] = rel(book.partPath(key))
        for sub, path_of in (("text", book.textPath), ("translation", book.tranPath), ("docx", book.docxPath)):
            if isinstance(part.get(sub), dict):
                part[sub]["output"] = rel(path_of(key))
    if isinstance(mani.get("source"), dict):
        mani["source"].update(path=sourceText(source), filename=source.name)
    mani["config"] = {**(mani.get("config") or {}), "path": TOML, "book_key": title}
    mani["work_dir"] = sourceText(work)
    path.write_text(json.dumps(mani, ensure_ascii=False, indent=2), encoding="utf-8")
    return titles


def applyMigration(rows: list[dict[str, Any]], datas: Path, books_dir: Path, split: SplitCfg | None,
                   root: Path) -> list[str]:
    """Chép các dòng 'ok'; trả về các dòng log. book.toml được ghi sau cùng, nên chạy lại sau khi bị ngắt vẫn an toàn."""
    split = split or SplitCfg({}, {})
    log: list[str] = []
    for row in rows:
        if row["status"] != "ok":
            log.append(f"Bỏ qua {row['old']}: {STATUS_TEXT.get(row['status'], row['status'])}")
            continue
        folder, stem, kind = datas / row["old"], row["stem"], row["kind"]
        target = bookFolder(stem, root)
        if (target / TOML).exists():
            log.append(f"Bỏ qua {row['old']}: {target} đã có {TOML}")
            continue
        title = splitStem(stem)[0]
        copied = to_old = 0
        keys: set[str] = set()
        for rel in filesOf(folder):
            dst_rel = mapFile(rel, row["name"], title)
            dst = target / dst_rel if dst_rel else target / "_old" / rel
            if dst_rel:
                key = keyOfTarget(dst_rel, title)
                if key:
                    keys.add(key)
            if dst.exists():
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(folder / rel, dst)
            copied += dst_rel is not None
            to_old += dst_rel is None
        source = books_dir / f"{stem}.{kind}"
        titles = {}
        if (target / "trans" / "manifest.json").is_file():
            titles = fixManifest(target / "trans" / "manifest.json", target, title, kind, source)
        chapters = chaptersFor(row["name"], kind, split, sorted(keys), titles)
        writeBook(target, BookCfg(title, stem, sourceText(source), kind, {}, chapters))
        log.append(f"{row['old']} → {target}: chép {copied} file, {to_old} file vào _old/, {len(chapters)} chương")
    return log


# ---------- file đối chiếu ----------

def writeReport(rows: list[dict[str, Any]], tsv: Path, html: Path) -> None:
    tsv.parent.mkdir(parents=True, exist_ok=True)
    with tsv.open("w", encoding="utf-8-sig", newline="") as fh:     # BOM: Excel mở đúng tiếng Việt
        w = csv.DictWriter(fh, fieldnames=FIELDS, delimiter="\t")
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in rows)
    colors = {"ok": "#e6f4ea", "exists": "#eef1f5", "no_match": "#fde8e8", "dup": "#fff4d6", "no_format": "#fde8e8"}
    head = "".join(f"<th>{h}</th>" for h in ("Thư mục cũ", "Ghép với sách trong BOOKS", "Điểm", "Loại", "Thư mục mới",
                                             "Khoá chương có file", "Trạng thái", "Ghi chú"))
    body = "".join(
        f'<tr style="background:{colors.get(r["status"], "#fff")}">'
        + "".join(f"<td>{htmlmod.escape(str(r[k]))}</td>" for k in ("old", "stem", "score", "kind", "target", "keys"))
        + f"<td>{htmlmod.escape(STATUS_TEXT.get(r['status'], r['status']))}</td>"
        + f"<td>{htmlmod.escape(r['note'])}</td></tr>"
        for r in rows)
    count = Counter(r["status"] for r in rows)
    summary = ", ".join(f"{STATUS_TEXT.get(k, k)}: {v}" for k, v in count.items())
    html.write_text(
        '<!doctype html><meta charset="utf-8"><title>Chuyển dữ liệu dịch cũ</title>'
        "<style>body{font-family:system-ui,sans-serif;margin:24px}table{border-collapse:collapse;font-size:14px}"
        "td,th{border:1px solid #ccc;padding:4px 8px;text-align:left;vertical-align:top}</style>"
        f"<h1>Chuyển dữ liệu dịch cũ (datas/ → data/)</h1><p>{htmlmod.escape(summary)}</p>"
        f"<p>Đoán sai thì sửa cột <b>stem</b> trong <code>{htmlmod.escape(str(tsv))}</code> (để trống = bỏ qua), "
        "rồi chạy <code>python src/code/translate/migrate.py --apply</code>. Chỉ chép, không sửa datas/.</p>"
        f"<table><tr>{head}</tr>{body}</table>", encoding="utf-8")


def readReport(tsv: Path) -> list[dict[str, str]]:
    with tsv.open(encoding="utf-8-sig", newline="") as fh:
        return [dict(r) for r in csv.DictReader(fh, delimiter="\t")]


# ---------- dòng lệnh ----------

def main(argv: Sequence[str] | None = None) -> int:
    setUtf8()
    root = getRoot()
    ap = argparse.ArgumentParser(description="Chuyển dữ liệu dịch cũ từ datas/ sang data/<năm>/<sách>/ (chỉ chép).")
    ap.add_argument("--apply", action="store_true", help="Chép theo file đối chiếu (mặc định chỉ lập danh sách).")
    ap.add_argument("--report", type=Path, default=root / "logs" / "migrate_datas.tsv", help="File đối chiếu .tsv")
    ap.add_argument("--datas", type=Path, default=root / "datas")
    ap.add_argument("--books", type=Path, default=root / "BOOKS")
    ap.add_argument("--data", type=Path, default=root / "data")
    ap.add_argument("--split", type=Path, default=root / "config" / "env_split.py")
    args = ap.parse_args(argv)
    try:
        split = loadSplit(args.split) if args.split.is_file() else SplitCfg({}, {})
        stems = None
        if args.apply and args.report.is_file():
            stems = {r["old"]: r.get("stem", "") for r in readReport(args.report)}
        rows = planMigration(args.datas, args.books, split, args.data, stems=stems)
        if args.apply:
            for line in applyMigration(rows, args.datas, args.books, split, args.data):
                print(line)
            rows = planMigration(args.datas, args.books, split, args.data, stems=stems)
        html = args.report.with_suffix(".html")
        writeReport(rows, args.report, html)
        count = Counter(r["status"] for r in rows)
        print(f"{len(rows)} thư mục cũ: " + ", ".join(f"{STATUS_TEXT.get(k, k)} {v}" for k, v in count.items()))
        print(f"Danh sách đối chiếu: {html}")
    except ConfigError as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
