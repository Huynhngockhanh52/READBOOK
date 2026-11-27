"""The two data rules the user asked for: at most 5 fields per book, at most 3 field levels."""
import sqlite3

import pytest

from app.config import MAX_FIELD_DEPTH, MAX_FIELDS_PER_BOOK
from app.errors import InvalidInput
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.services import taxonomy


def test_database_refuses_a_sixth_field(con):
    book = books_repo.create(con, "X (2020)", "X", 2020, None, None)
    ids = [fields_repo.create(con, f"F{i}", None) for i in range(MAX_FIELDS_PER_BOOK + 1)]
    books_repo.set_fields(con, book, ids[:MAX_FIELDS_PER_BOOK], auto=False)
    with pytest.raises(sqlite3.IntegrityError, match="book_fields_max"):
        con.execute("INSERT INTO book_fields (book_id, field_id) VALUES (?, ?)", (book, ids[-1]))


def test_database_refuses_a_fourth_level(con):
    parent = None
    for level in range(MAX_FIELD_DEPTH):
        parent = fields_repo.create(con, f"L{level}", parent)
    with pytest.raises(sqlite3.IntegrityError):
        fields_repo.create(con, "too deep", parent)


def test_database_refuses_wrong_depth(con):
    with pytest.raises(sqlite3.IntegrityError, match="fields_depth"):
        con.execute("INSERT INTO fields (name, parent_id, depth) VALUES ('orphan', NULL, 2)")


def test_taxonomy_file_rejects_four_levels():
    with pytest.raises(InvalidInput):
        taxonomy.parse("A\n  B\n    C\n      D\n")


def test_taxonomy_file_rejects_skipped_level():
    with pytest.raises(InvalidInput):
        taxonomy.parse("A\n    C\n")


def test_taxonomy_seed_is_idempotent(con, settings):
    first = taxonomy.seed(con, settings.taxonomy_file)
    assert first == 16
    assert taxonomy.seed(con, settings.taxonomy_file) == 0
    assert "malware & reverse engineering/malware analysis" in fields_repo.id_by_path(con)
