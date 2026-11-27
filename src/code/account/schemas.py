"""Thân request của các route trang Account (/api/account/*)."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class NewClassIn(BaseModel):
    username: str = Field(..., max_length=64)
    password: str = Field(..., max_length=200)   # = the login form (Credentials)


class FlagsIn(BaseModel):
    """Chỉ những công tắc của trang Account; trường khác (is_sv…) bị từ chối."""
    model_config = ConfigDict(extra="forbid")
    is_learn: bool | None = None
    is_lecture: bool | None = None
    can_pptx: bool | None = None
    locked: bool | None = None


class PasswordIn(BaseModel):
    password: str = Field(..., max_length=200)


class GrantIn(BaseModel):
    year: str = Field(..., max_length=20)
    title: str = Field(..., max_length=300)
    key: str = Field(..., max_length=80)


class GrantsIn(BaseModel):
    chapters: list[GrantIn] = Field(..., max_length=5000)
