"""Request and response bodies of the shared routes: accounts (/api/auth/*) and the run queue (/api/queue)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Credentials(BaseModel):
    username: str = Field(..., max_length=64)
    password: str = Field(..., max_length=200)


class UserOut(BaseModel):
    username: str
    role: Literal["admin", "viewer"]
    kind: Literal["admin", "class", "viewer"]          # "class": a class account (Account page)
    learn: bool                                         # may read translations of granted chapters
    lecture: bool                                       # may view slides of granted chapters
    pptx: bool                                          # may download their PPTX


class RunIn(BaseModel):
    """Một lượt của hàng đợi chung (/api/queue): chạy dịch, slide, hay cả cuốn (pipeline) cho một cuốn."""
    kind: Literal["translate", "slide", "pipeline", "term"]
    year: str = Field(..., max_length=10)
    title: str = Field(..., max_length=300)
    steps: str = Field(..., max_length=5)          # "1234", "34", "12345" ...; pipeline: "all"; term: "1", "2", "12"
    keys: list[str] = Field(default_factory=list, max_length=500)
    model: str = Field(..., max_length=20)
    options: dict[str, bool | int | str] = Field(default_factory=dict)


class LaneIn(BaseModel):
    lane: Literal["ai", "quick"]
