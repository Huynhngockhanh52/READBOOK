"""Thân request của các route Translate (/api/translate/*)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CreateIn(BaseModel):
    stem: str = Field(..., max_length=300)        # tên file sách trong BOOKS/, không đuôi
    format: Literal["pdf", "epub"]


class ChapterIn(BaseModel):
    key: str = Field(..., max_length=80)
    title: str = Field("", max_length=300)
    pages: list[int] | None = None                # PDF: [đầu, cuối]
    spine: int | list[int] | None = None          # EPUB: số hoặc [đầu, cuối]


class ChaptersIn(BaseModel):
    chapters: list[ChapterIn] = Field(..., max_length=500)


class OpenIn(BaseModel):
    what: Literal["docx", "folder"]
    key: str | None = Field(None, max_length=80)
