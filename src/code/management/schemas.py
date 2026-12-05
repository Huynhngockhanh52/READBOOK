"""Request and response shapes of the HTTP API."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.config import MAX_FIELDS_PER_BOOK

Status = Literal["chua_doc", "dang_doc", "da_doc"]
Level = Literal["co_ban", "trung_cap", "nang_cao"]
Format = Literal["pdf", "epub"]


class FileOut(BaseModel):
    format: Format
    filename: str
    size: int | None
    pages: int | None
    has_text: int | None


class BookOut(BaseModel):
    id: int
    stem: str
    title: str
    year: int | None
    marker: str | None
    summary: str | None
    learn: str | None
    meta_by: str | None
    status: Status | None          # None for viewers (the admin's own reading data)
    note: str | None
    level: Level | None = None
    toc: list[list] | None = None  # [[level, title, page]]; only in GET /api/books/{id}
    origin: str | None
    cover: str | None
    added_at: str
    fields_auto: bool
    files: list[FileOut]
    field_ids: list[int]
    tags: list[str]
    marks: list[str] | None = []    # None for viewers (the admin's own marks)
    reviewed: bool = False          # the admin checked the information and it is fine ("Đã duyệt")
    toc_approved: bool = False      # toc comes from the approved data/management/toc/<stem>.md (Mục lục duyệt được)
    pub: Literal["pub", "draft", "paper"] | None = None   # Phát hành (migrate_011)
    pub_info: dict[str, str] | None = None


class FieldOut(BaseModel):
    id: int
    name: str
    parent_id: int | None
    depth: int
    grp: str | None = None                  # tab group of a top-level field ("[Group]" in taxonomy.txt)


class LinkOut(BaseModel):
    id: int
    field_id: int
    from_id: int
    to_id: int
    note: str | None


class CustomPathLinkOut(BaseModel):
    id: int
    from_id: int
    to_id: int
    note: str | None


class CustomPathOut(BaseModel):
    id: int
    title: str
    note: str | None
    slug: str
    books: list[int]                         # book ids in the path, in board order
    steps: dict[int, int] = {}               # book id -> column inside its level (0 = first, left out)
    columns: dict[str, int] = {}             # level -> columns of its lane on the board (1 when left out)
    links: list[CustomPathLinkOut]


class LibraryOut(BaseModel):
    books: list[BookOut]
    fields: list[FieldOut]
    links: list[LinkOut] = []
    branch_of: dict[int, int] = {}          # book id -> branch (level-2 field) of its learning path
    branch_by: dict[int, str] = {}          # branch -> 'claude' (written by the model) | 'ban' (edited by hand)
    custom_paths: list[CustomPathOut] = []  # learning paths built by hand in the path workspace
    branch_layout: list[dict] = []          # {field_id, book_id, step, sort}: branches arranged by hand
    branch_columns: dict[int, dict[str, int]] = {}   # branch -> {level: columns of its lane}
    field_style: dict[str, dict[str, str]] = {}      # top field name -> {code, color} chosen in Cây lĩnh vực
    max_fields_per_book: int = MAX_FIELDS_PER_BOOK


class BookUpdate(BaseModel):
    status: Status | None = None
    note: str | None = Field(None, max_length=5000)
    summary: str | None = Field(None, max_length=5000)
    learn: str | None = Field(None, max_length=5000)
    field_ids: list[int] | None = Field(None, max_length=MAX_FIELDS_PER_BOOK)
    tags: list[str] | None = Field(None, max_length=30)
    level: Level | Literal[""] | None = None
    marks: list[Literal["yeu_thich", "chu_y", "quan_trong", "xem_them", "chua_day_du"]] | None = Field(None, max_length=5)
    source: Literal["claude", "duyet", "ban"] | None = None       # change the label (Nguồn) of the book's information
    pub: Literal["pub", "draft", "paper"] | None = None
    pub_info: dict[str, str] | None = None


class OpenRequest(BaseModel):
    format: Format


class OpenResult(BaseModel):
    opened: str


class SyncResult(BaseModel):
    added: int
    removed: int
    covers: int
    books: int
    new_fields: int
    guessed: int
    summaries: int = 0
    paths: int = 0
    warning: str | None = None


class LinkIn(BaseModel):
    field_id: int
    from_id: int
    to_id: int
    note: str | None = Field(None, max_length=120)


class CustomPathIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    note: str | None = Field(None, max_length=2000)
    from_field: int | None = None            # copy the books and arrows of this branch


class CustomPathPatch(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    note: str | None = Field(None, max_length=2000)


class PathBookIn(BaseModel):
    book_id: int


class PathOrderIn(BaseModel):
    book_ids: list[int] = Field(..., max_length=1000)
    steps: dict[int, int] | None = None      # book id -> column inside its level; None keeps the current ones
    columns: dict[str, int] | None = None    # level -> lane columns (1-6); None keeps the current ones


class PathLinkIn(BaseModel):
    from_id: int
    to_id: int
    note: str | None = Field(None, max_length=120)


class JobRequest(BaseModel):
    kind: Literal["sync", "ingest", "summarize", "paths"]
    model: Literal["claude", "codex"] = "claude"
    api: bool = False                       # Gemini API instead of a CLI
    limit: int = Field(30, ge=0, le=1000)   # summarize: 0 = every book without a summary
    jobs: int = Field(1, ge=1, le=6)
    force: bool = False
    field_id: int | None = None             # paths: one branch only

