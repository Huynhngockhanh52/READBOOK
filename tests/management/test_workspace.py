"""Learning paths built by hand in the path workspace (services/workspace.py) and their admin API."""
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.errors import InvalidInput
from management.repositories import books as books_repo
from management.repositories import custom_paths as repo
from app.services import auth
from management.services import summary, workspace
from management.services.startup import prepare

from .test_paths import BRANCH, setup_branch


def ids(con):
    return [books_repo.find_by_stem(con, s)["id"] for s in
            ("Black Hat Bash (2024)", "Malware Data Science (2018)", "Agent Memory (2026)_non")]


def test_build_a_path_and_its_file(con, settings):
    prepare(con, settings)
    bash, mal, agent = ids(con)
    path = workspace.createPath(con, settings, "Lộ trình: thử / nghiệm")
    assert path["slug"] == "Lộ trình thử nghiệm" and path["books"] == []
    for book in (bash, mal, agent):
        path = workspace.addBook(con, settings, path["id"], book)
    path = workspace.addLink(con, settings, path["id"], bash, mal, "nền trước")
    path = workspace.addLink(con, settings, path["id"], mal, agent, None)
    with pytest.raises(InvalidInput):
        workspace.addLink(con, settings, path["id"], agent, bash, None)        # closes a loop
    with pytest.raises(InvalidInput):
        workspace.addLink(con, settings, path["id"], bash, mal, None)          # already there

    text = (workspace.folderOf(settings) / "Lộ trình thử nghiệm.md").read_text(encoding="utf-8")
    meta, parts = summary.parseMd(text)
    assert meta["title"] == "Lộ trình: thử / nghiệm" and meta["by"] == "ban"
    assert "Black Hat Bash (2024) -> Malware Data Science (2018): nền trước" in parts["Lộ trình"]

    path = workspace.removeBook(con, settings, path["id"], mal)                 # its arrows go too
    assert path["books"] == [bash, agent] and path["links"] == []


def test_reorder_books(con, settings):
    prepare(con, settings)
    bash, mal, agent = ids(con)
    path = workspace.createPath(con, settings, "Thứ tự")
    for book in (bash, mal, agent):
        path = workspace.addBook(con, settings, path["id"], book)
    assert workspace.reorder(con, settings, path["id"], [agent, bash, mal])["books"] == [agent, bash, mal]
    with pytest.raises(InvalidInput):
        workspace.reorder(con, settings, path["id"], [agent, bash])
    stems = summary.parseMd((workspace.folderOf(settings) / "Thứ tự.md").read_text(encoding="utf-8"))[1]["Sách"]
    assert stems.splitlines()[0] == "- Agent Memory (2026)_non"


def test_copy_a_branch_path(con, settings):
    fid, bash, mal = setup_branch(con, settings)
    con.execute("INSERT INTO book_links (field_id, from_id, to_id, note) VALUES (?, ?, ?, 'x')", (fid, mal, bash))
    con.commit()
    path = workspace.createPath(con, settings, "Bản sao", from_field=fid)
    assert set(path["books"]) == {bash, mal}
    assert [(l["from_id"], l["to_id"]) for l in path["links"]] == [(mal, bash)]


def test_files_edited_or_deleted_outside_the_app(con, settings):
    prepare(con, settings)
    bash, mal, _ = ids(con)
    path = workspace.createPath(con, settings, "Tay")
    file = workspace.folderOf(settings) / "Tay.md"
    file.write_text("---\ntitle: Sửa tay\n---\n## Sách\n- Black Hat Bash (2024)\n## Lộ trình\n"
                    "- Black Hat Bash (2024) -> Malware Data Science (2018): ok\n- Không Có (2020) -> Black Hat Bash (2024)\n",
                    encoding="utf-8")
    assert workspace.importAll(con, settings) == 1
    again = workspace.pathOut(con, path["id"])
    assert again["title"] == "Sửa tay" and again["books"] == [bash, mal] and len(again["links"]) == 1
    assert workspace.importAll(con, settings) == 0                               # unchanged file: skipped
    file.unlink()
    workspace.importAll(con, settings)
    assert repo.listPaths(con) == []


def test_delete_keeps_the_file_in_backup(con, settings):
    prepare(con, settings)
    path = workspace.createPath(con, settings, "Xoá đi")
    workspace.deletePath(con, settings, path["id"])
    assert repo.listPaths(con) == []
    assert any((settings.data_dir / "backup" / "deleted_paths").glob("Xoá đi *.md"))


def test_legacy_branch_path_becomes_a_custom_path(con, settings):
    prepare(con, settings)
    legacy = settings.data_dir / "paths" / "_legacy"
    legacy.mkdir(parents=True)
    (legacy / "Cũ - Pentest.md").write_text(
        "---\nfield: Cũ/Pentest\nby: ban\n---\n## Lộ trình\n- Black Hat Bash (2024) -> Malware Data Science (2018)\n",
        encoding="utf-8")
    workspace.importAll(con, settings)
    [path] = workspace.allOut(con)
    assert path["title"].startswith("Pentest (") and len(path["books"]) == 2 and len(path["links"]) == 1
    assert (legacy / "adopted" / "Cũ - Pentest.md").exists() and not (legacy / "Cũ - Pentest.md").exists()


@pytest.fixture
def client(settings, con):
    setup_branch(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    return TestClient(create_app(settings))


def test_only_admin_builds_paths_everyone_sees_them(client, con):
    bash, mal, _ = ids(con)
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    assert client.post("/api/admin/custom-paths", json={"title": "A"}).status_code == 403
    client.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"})
    path = client.post("/api/admin/custom-paths", json={"title": "Pentest"}).json()
    client.post(f"/api/admin/custom-paths/{path['id']}/books", json={"book_id": bash})
    client.post(f"/api/admin/custom-paths/{path['id']}/books", json={"book_id": mal})
    res = client.post(f"/api/admin/custom-paths/{path['id']}/links", json={"from_id": bash, "to_id": mal})
    assert res.status_code == 200 and len(res.json()["links"]) == 1
    assert client.post(f"/api/admin/custom-paths/{path['id']}/links",
                       json={"from_id": mal, "to_id": bash}).status_code == 422   # InvalidInput
    link = res.json()["links"][0]["id"]
    assert client.delete(f"/api/admin/custom-paths/{path['id']}/links/{link}").json()["links"] == []
    client.post("/api/auth/login", json={"username": "khach", "password": "khach-pass-1"})
    assert [p["title"] for p in client.get("/api/library").json()["custom_paths"]] == ["Pentest"]


def test_level_labels_read_old_and_new_names():
    for name, key in (("Cơ bản", "co_ban"), ("Nhập môn", "co_ban"), ("Chuyên sâu", "nang_cao"), ("Nâng cao", "nang_cao")):
        assert summary.readData({"Cấp độ": name})["level"] == key
    assert BRANCH


def test_steps_inside_a_level_are_saved_and_read_back(con, settings):
    prepare(con, settings)
    bash, mal, agent = ids(con)
    path = workspace.createPath(con, settings, "Bước")
    for book in (bash, mal, agent):
        path = workspace.addBook(con, settings, path["id"], book)
    path = workspace.reorder(con, settings, path["id"], [bash, mal, agent], {mal: 1, agent: 2})
    assert path["steps"] == {mal: 1, agent: 2}
    file = workspace.folderOf(settings) / "Bước.md"
    text = file.read_text(encoding="utf-8")
    assert "- Black Hat Bash (2024)\n- [cột 2] Malware Data Science (2018)\n- [cột 3] Agent Memory (2026)_non" in text
    assert workspace.reorder(con, settings, path["id"], [mal, bash, agent])["steps"] == {mal: 1, agent: 2}   # None keeps
    file.write_text(text.replace("[cột 3] Agent", "[bước 1] Agent"), encoding="utf-8")   # by hand, old tag
    workspace.importAll(con, settings)
    assert workspace.pathOut(con, path["id"])["steps"] == {mal: 1}


def test_lane_columns_are_kept_even_when_empty(con, settings):
    prepare(con, settings)
    bash, mal, _ = ids(con)
    path = workspace.createPath(con, settings, "Cột")
    path = workspace.addBook(con, settings, path["id"], bash)
    path = workspace.reorder(con, settings, path["id"], [bash], {bash: 1}, {"trung_cap": 3, "co_ban": 1, "x": 9})
    assert path["columns"] == {"trung_cap": 3} and path["steps"] == {bash: 1}
    text = (workspace.folderOf(settings) / "Cột.md").read_text(encoding="utf-8")
    assert "columns: trung_cap=3" in text and "- [cột 2] Black Hat Bash (2024)" in text
    assert workspace.reorder(con, settings, path["id"], [bash])["columns"] == {"trung_cap": 3}      # None keeps
    (workspace.folderOf(settings) / "Cột.md").write_text(text.replace("trung_cap=3", "nang_cao=9"), encoding="utf-8")
    workspace.importAll(con, settings)
    assert workspace.pathOut(con, path["id"])["columns"] == {"nang_cao": 6}                       # at most 6
