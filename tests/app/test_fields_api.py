"""POST /api/admin/fields/apply (chỉ admin): áp dụng thay đổi cây lĩnh vực; lỗi kiểm tra → 422, không ghi gì;
/api/library trả field_style cho web."""
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth
from management.repositories import fields as fields_repo
from management.services.startup import prepare


@pytest.fixture
def client(settings, con):
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    con.commit()
    c = TestClient(create_app(settings))
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"}).status_code == 200
    return c


def test_apply_then_library_shows_it(client, con, settings):
    ids = fields_repo.id_by_path(con)
    res = client.post("/api/admin/fields/apply", json={"ops": [
        {"op": "add", "ref": "n1", "parent": ids["ai agents"], "name": "Agent Evaluation"},
        {"op": "style", "id": ids["ai agents"], "code": "agt", "color": "#123456"}]})
    assert res.status_code == 200, res.text
    lib = client.get("/api/library").json()
    assert "Agent Evaluation" in {f["name"] for f in lib["fields"]}
    assert lib["field_style"]["AI Agents"] == {"code": "AGT", "color": "#123456"}


def test_bad_ops_422_nothing_written(client, con, settings):
    ids = fields_repo.id_by_path(con)
    before = settings.taxonomy_file.read_text(encoding="utf-8")
    res = client.post("/api/admin/fields/apply", json={"ops": [{"op": "rename", "id": ids["ai agents"], "name": "A/B"}]})
    assert res.status_code == 422 and "/" in res.json()["detail"]
    assert settings.taxonomy_file.read_text(encoding="utf-8") == before


def test_logged_out_cannot_apply(client):
    client.post("/api/auth/logout")
    assert client.post("/api/admin/fields/apply", json={"ops": []}).status_code in (401, 403)
