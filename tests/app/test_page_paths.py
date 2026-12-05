"""Mọi đường dẫn trang (/management/books, /terminology/study/<key>…) trả index.html để web tự mở đúng trang;
/api và file tĩnh không có vẫn là 404."""
from fastapi.testclient import TestClient

from app.api import create_app


def test_page_paths_serve_the_app_and_unknown_files_stay_404(settings):
    c = TestClient(create_app(settings))
    home = c.get("/").text
    for path in ("/management/books", "/terminology/study/85fa3f5c08", "/translate/read/2026/Claude%20Code%20Projects/03"):
        res = c.get(path)
        assert res.status_code == 200 and res.text == home, path
    assert c.get("/api/nothing").status_code == 404
    assert c.get("/css/missing.css").status_code == 404
    assert c.get("/js/missing.js").status_code == 404
