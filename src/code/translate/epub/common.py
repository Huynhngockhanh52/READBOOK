"""Hàm XML dùng chung cho bước 1 và 2 của EPUB."""

from __future__ import annotations

from typing import Any

from lxml import etree


XHTML_NS = "http://www.w3.org/1999/xhtml"
EPUB_NS = "http://www.idpf.org/2007/ops"


class EpubError(RuntimeError):
    """EPUB/XHTML không xử lý được an toàn."""


def localName(tag: Any) -> str:
    """'{ns}body' hoặc 'epub:body' -> 'body'; comment/PI -> ''."""
    if not isinstance(tag, str):
        return ""
    if tag.startswith("{") and "}" in tag:
        return tag.split("}", 1)[1]
    return tag.rsplit(":", 1)[-1]


def nodeText(node: Any | None) -> str:
    """Chữ trong node, gộp khoảng trắng."""
    if node is None:
        return ""
    return " ".join("".join(node.itertext()).split())


def parseXml(data: bytes, label: str) -> Any:
    """Đọc XML an toàn: không nạp entity ngoài, không truy cập mạng."""
    parser = etree.XMLParser(
        resolve_entities=False, no_network=True, recover=False,
        remove_comments=False, huge_tree=False,
    )
    try:
        return etree.fromstring(data, parser=parser)
    except (etree.XMLSyntaxError, ValueError) as exc:
        raise EpubError(f"XML/XHTML lỗi tại {label}: {exc}") from exc
