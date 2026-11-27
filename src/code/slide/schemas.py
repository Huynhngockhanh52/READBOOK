"""Thân request của các route Slide (/api/slide/*)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class OpenIn(BaseModel):
    what: Literal["folder", "section", "pptx"]
    key: str | None = Field(None, max_length=80)
