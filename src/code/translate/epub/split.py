"""Bước 1 (EPUB): ghép các mục spine của từng chương thành một file XHTML.

part/Sách_01.xhtml ... và manifest.json (metadata sách, spine, các chương).
Số trong epub_splits là vị trí spine (từ 1), không phải số trang.
Cấu trúc EPUB: xem docs/epub_architecture.md.
"""

from __future__ import annotations

import posixpath
import zipfile
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from lxml import etree

from translate.epub.common import (
    EPUB_NS, XHTML_NS, EpubError, localName, nodeText, parseXml,
)
from utils.bookdir import Book
from utils.config import getRoot
from utils.fileio import fileHash, readJson, relName, writeAtomic, writeJson
from utils.runlog import DONE, FAIL, SKIP, RunLog, skipNote


XML_NS = "http://www.w3.org/XML/1998/namespace"
MAX_MEMBER = 50_000_000
HTML_TYPES = {"application/xhtml+xml", "text/html"}


@dataclass(frozen=True)
class SpineItem:
    index: int
    idref: str
    href: str
    media_type: str
    props: str
    linear: str
    toc_title: str | None = None


@dataclass(frozen=True)
class EpubInfo:
    title: str
    creators: list[str]
    language: str | None
    ident: str | None
    opf_path: str
    version: str | None
    spine: list[SpineItem]


def normMember(name: str, label: str) -> str:
    """Đường dẫn trong file zip; chặn đường dẫn thoát ra ngoài."""
    norm = posixpath.normpath(unquote(name).replace("\\", "/"))
    if not norm or norm in {".", ".."} or norm.startswith(("/", "../")):
        raise EpubError(f"Đường dẫn {label} không an toàn: {name!r}")
    return norm


def readMember(arc: zipfile.ZipFile, name: str, label: str) -> bytes:
    member = normMember(name, label)
    try:
        info = arc.getinfo(member)
    except KeyError as exc:
        raise EpubError(f"EPUB không có {label}: {member}") from exc
    if info.file_size > MAX_MEMBER:
        raise EpubError(f"{label} quá lớn ({info.file_size:,} byte): {member}")
    try:
        return arc.read(info)
    except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
        raise EpubError(f"Không đọc được {label} {member}: {exc}") from exc


def findChild(node: Any, name: str) -> Any | None:
    for n in node.iter():
        if localName(n.tag) == name:
            return n
    return None


def resolveHref(base: str, href: str) -> tuple[str, str]:
    parts = urlsplit(href)
    if parts.scheme or parts.netloc:
        raise EpubError(f"href trỏ ra ngoài EPUB: {href!r}")
    path = normMember(posixpath.join(posixpath.dirname(base), parts.path), "href")
    return path, unquote(parts.fragment)


def getOpfPath(arc: zipfile.ZipFile) -> str:
    root = parseXml(readMember(arc, "META-INF/container.xml", "container.xml"),
                    "META-INF/container.xml")
    for n in root.iter():
        if localName(n.tag) == "rootfile" and n.get("full-path"):
            return normMember(n.get("full-path"), "OPF")
    raise EpubError("container.xml không khai báo OPF.")


def getMeta(opf: Any, name: str) -> list[str]:
    meta = findChild(opf, "metadata")
    if meta is None:
        return []
    vals = [nodeText(n) for n in meta.iter() if localName(n.tag) == name]
    return [v for v in vals if v]


def addTitle(nav_map: dict[str, str], path: str, frag: str, title: str) -> None:
    key = f"{path}#{frag}" if frag else path
    nav_map.setdefault(key, title)
    nav_map.setdefault(path, title)


def navFromDoc(arc: zipfile.ZipFile, nav_path: str) -> dict[str, str]:
    """Mục lục EPUB 3 (nav document, ưu tiên nav epub:type="toc")."""
    nav_map: dict[str, str] = {}
    root = parseXml(readMember(arc, nav_path, "EPUB nav"), nav_path)
    toc_nav = None
    for n in root.iter():
        if localName(n.tag) != "nav":
            continue
        if "toc" in n.get(f"{{{EPUB_NS}}}type", "").split():
            toc_nav = n
            break
        if toc_nav is None:
            toc_nav = n
    if toc_nav is None:
        return nav_map
    for n in toc_nav.iter():
        if localName(n.tag) != "a" or not n.get("href"):
            continue
        try:
            path, frag = resolveHref(nav_path, n.get("href"))
        except EpubError:
            continue
        title = nodeText(n)
        if title:
            addTitle(nav_map, path, frag, title)
    return nav_map


def navFromNcx(arc: zipfile.ZipFile, ncx_path: str) -> dict[str, str]:
    """Mục lục EPUB 2 (toc.ncx)."""
    nav_map: dict[str, str] = {}
    root = parseXml(readMember(arc, ncx_path, "EPUB NCX"), ncx_path)
    for pt in root.iter():
        if localName(pt.tag) != "navPoint":
            continue
        title, src = "", ""
        for n in pt.iter():
            kind = localName(n.tag)
            if kind == "text" and not title:
                title = nodeText(n)
            elif kind == "content" and not src:
                src = n.get("src", "")
        if not title or not src:
            continue
        try:
            path, frag = resolveHref(ncx_path, src)
        except EpubError:
            continue
        addTitle(nav_map, path, frag, title)
    return nav_map


def getNavMap(
    arc: zipfile.ZipFile, items: dict[str, dict[str, str]], toc_id: str | None
) -> dict[str, str]:
    for item in items.values():
        if "nav" in item.get("props", "").split():
            try:
                nav_map = navFromDoc(arc, item["path"])
            except EpubError:
                nav_map = {}
            if nav_map:
                return nav_map
            break
    ncx = items.get(toc_id or "")
    if ncx is None:
        ncx = next(
            (i for i in items.values() if i.get("media_type") == "application/x-dtbncx+xml"),
            None,
        )
    return navFromNcx(arc, ncx["path"]) if ncx else {}


def loadInfo(arc: zipfile.ZipFile, src: Path) -> EpubInfo:
    try:
        mime = readMember(arc, "mimetype", "mimetype").decode("ascii").strip()
    except UnicodeDecodeError as exc:
        raise EpubError("mimetype của EPUB không hợp lệ.") from exc
    if mime != "application/epub+zip":
        raise EpubError(f"mimetype của EPUB không hợp lệ: {mime!r}")
    opf_path = getOpfPath(arc)
    opf = parseXml(readMember(arc, opf_path, "OPF"), opf_path)
    mani_node = findChild(opf, "manifest")
    spine_node = findChild(opf, "spine")
    if mani_node is None or spine_node is None:
        raise EpubError("OPF phải có manifest và spine.")
    items: dict[str, dict[str, str]] = {}
    for n in mani_node:
        item_id = (n.get("id") or "").strip()
        href = (n.get("href") or "").strip()
        if localName(n.tag) != "item" or not item_id or not href:
            continue
        path, _ = resolveHref(opf_path, href)
        items[item_id] = {
            "path": path,
            "media_type": n.get("media-type", ""),
            "props": n.get("properties", ""),
        }
    if not items:
        raise EpubError("OPF manifest không có item hợp lệ.")
    nav_map = getNavMap(arc, items, spine_node.get("toc"))
    spine: list[SpineItem] = []
    for n in spine_node:
        if localName(n.tag) != "itemref":
            continue
        idref = (n.get("idref") or "").strip()
        item = items.get(idref)
        if item is None:
            raise EpubError(f"Spine trỏ tới id không có trong manifest: {idref!r}")
        spine.append(SpineItem(
            index=len(spine) + 1,
            idref=idref,
            href=item["path"],
            media_type=item["media_type"],
            props=item["props"],
            linear=n.get("linear", "yes"),
            toc_title=nav_map.get(item["path"]),
        ))
    if not spine:
        raise EpubError("Spine của EPUB rỗng.")
    titles = getMeta(opf, "title")
    langs = getMeta(opf, "language")
    idents = getMeta(opf, "identifier")
    return EpubInfo(
        title=titles[0] if titles else src.stem,
        creators=getMeta(opf, "creator"),
        language=langs[0] if langs else None,
        ident=idents[0] if idents else None,
        opf_path=opf_path,
        version=opf.get("version"),
        spine=spine,
    )


def openEpub(src: Path) -> zipfile.ZipFile:
    try:
        return zipfile.ZipFile(src)
    except (OSError, zipfile.BadZipFile) as exc:
        raise EpubError(f"Không mở được EPUB {src.name}: {exc}") from exc


def readInfo(src: Path) -> EpubInfo:
    with openEpub(src) as arc:
        return loadInfo(arc, src)


def spineRange(raw: Any, total: int) -> tuple[int, int]:
    if isinstance(raw, int) and not isinstance(raw, bool):
        start = end = raw
    elif (
        isinstance(raw, (tuple, list)) and len(raw) == 2
        and all(isinstance(v, int) and not isinstance(v, bool) for v in raw)
    ):
        start, end = raw
    else:
        raise EpubError(f"spine phải là một số hoặc (đầu, cuối), đang là {raw!r}")
    if start < 1 or end < start or end > total:
        raise EpubError(
            f"khoảng spine ({start}, {end}) sai, EPUB có {total} mục spine "
            "(xem bằng --init)"
        )
    return start, end


def docTitle(arc: zipfile.ZipFile, item: SpineItem) -> str | None:
    if item.toc_title:
        return item.toc_title
    root = parseXml(readMember(arc, item.href, "spine XHTML"), item.href)
    for tags in ({"h1", "h2", "h3", "h4", "h5", "h6"}, {"title"}):
        for n in root.iter():
            if localName(n.tag) in tags and nodeText(n):
                return nodeText(n)
    return None


def partTitle(arc: zipfile.ZipFile, items: list[SpineItem], key: str) -> str:
    for item in items:
        title = docTitle(arc, item)
        if title:
            return title
    return key.lstrip("_") or key


def mergeXhtml(
    arc: zipfile.ZipFile, items: list[SpineItem], title: str, lang: str | None
) -> bytes:
    """Ghép body của các mục spine vào một XHTML, mỗi mục là một <section>."""
    root = etree.Element(f"{{{XHTML_NS}}}html", nsmap={None: XHTML_NS, "epub": EPUB_NS})
    if lang:
        root.set("lang", lang)
        root.set(f"{{{XML_NS}}}lang", lang)
    head = etree.SubElement(root, f"{{{XHTML_NS}}}head")
    etree.SubElement(head, f"{{{XHTML_NS}}}meta").set("charset", "utf-8")
    etree.SubElement(head, f"{{{XHTML_NS}}}title").text = title
    body = etree.SubElement(root, f"{{{XHTML_NS}}}body")
    for item in items:
        if item.media_type not in HTML_TYPES:
            raise EpubError(
                f"mục spine {item.index} không phải XHTML: {item.media_type} | {item.href}"
            )
        src_root = parseXml(readMember(arc, item.href, "spine XHTML"), item.href)
        src_body = findChild(src_root, "body")
        if src_body is None:
            raise EpubError(f"XHTML không có body: {item.href}")
        sec = etree.SubElement(body, f"{{{XHTML_NS}}}section")
        sec.set("data-epub-href", item.href)
        sec.set("data-spine-index", str(item.index))
        sec.set("data-spine-idref", item.idref)
        if src_body.text and src_body.text.strip():
            sec.text = src_body.text
        for child in src_body:
            sec.append(deepcopy(child))
    return etree.tostring(
        root, encoding="utf-8", xml_declaration=True,
        doctype="<!DOCTYPE html>", pretty_print=False,
    )


def spineData(item: SpineItem) -> dict[str, Any]:
    return {
        "index": item.index,
        "idref": item.idref,
        "href": item.href,
        "media_type": item.media_type,
        "properties": item.props.split(),
        "linear": item.linear,
        "toc_title": item.toc_title,
    }


def makeManifest(book: Book, info: EpubInfo, parts: list[dict[str, Any]]) -> dict[str, Any]:
    root = getRoot()
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "path": relName(book.src, root),
            "filename": book.src.name,
            "size_bytes": book.src.stat().st_size,
            "sha256": fileHash(book.src),
        },
        "config": {
            "path": "config/env_split.py",
            "book_key": book.name,
            "range_unit": "spine_item_1_based_inclusive",
        },
        "book": {
            "title": info.title,
            "creators": info.creators,
            "language": info.language,
            "identifier": info.ident,
            "epub_version": info.version,
            "opf_path": info.opf_path,
        },
        "spine": [spineData(i) for i in info.spine],
        "parts": parts,
        "work_dir": relName(book.work, root),
    }


def oldParts(book: Book) -> dict[str, dict[str, Any]]:
    mani = readJson(book.mani_path)
    parts = mani.get("parts") if isinstance(mani, dict) else None
    if not isinstance(parts, list):
        return {}
    return {p["key"]: p for p in parts if isinstance(p, dict) and "key" in p}


def splitEpub(book: Book, keys: list[str], overwrite: bool, log: RunLog) -> list[str]:
    """Trả về danh sách chương bị lỗi. manifest.json luôn được cập nhật."""
    fails: list[str] = []
    parts = oldParts(book)
    with openEpub(book.src) as arc:
        info = loadInfo(arc, book.src)
        for key in keys:
            out = book.partPath(key)
            try:
                start, end = spineRange(book.plan[key], len(info.spine))
                items = info.spine[start - 1:end]
                title = partTitle(arc, items, key)
                if out.exists() and not overwrite:
                    log.part(key, SKIP, skipNote(book.src, out))
                else:
                    writeAtomic(out, mergeXhtml(arc, items, title, info.language))
                    log.part(key, DONE, f"xong | spine {start}-{end} | {title}")
                entry = {
                    "order": book.keys.index(key) + 1,
                    "key": key,
                    "title": title,
                    "spine_range": {"start": start, "end": end},
                    "output": relName(out, book.work),
                    "spine_items": [spineData(i) for i in items],
                }
                for field in ("text", "translation", "docx"):
                    if field in parts.get(key, {}):
                        entry[field] = parts[key][field]
                parts[key] = entry
            except Exception as exc:
                fails.append(key)
                log.part(key, FAIL, f"lỗi: {exc}")
        ordered = [parts[k] for k in book.keys if k in parts]
        writeJson(book.mani_path, makeManifest(book, info, ordered))
    return fails
