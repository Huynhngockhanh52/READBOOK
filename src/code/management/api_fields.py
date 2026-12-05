"""Management › Phân loại › Cây lĩnh vực: apply a list of changes to the field tree (services/fieldedit.py)."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import get_con, get_settings, needAdmin
from app.config import Settings
from management.services import fieldedit

router = APIRouter(prefix="/api/admin/fields", dependencies=[Depends(needAdmin)])


class FieldOps(BaseModel):
    ops: list[dict] = Field(default_factory=list, max_length=500)


@router.post("/apply")
def apply(body: FieldOps, con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)):
    """Check everything first (422 with every problem, nothing written), then back up and apply."""
    return fieldedit.apply(con, settings, body.ops)
