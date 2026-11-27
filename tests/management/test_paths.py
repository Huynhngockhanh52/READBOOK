"""Learning paths (arrows between books of a branch), new-book intake and the admin page tools."""
import re
import time

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.repositories import links as links_repo
from app.errors import InvalidInput
from app.services import auth
from management.services import ingest, paths
from app.services.jobs import JobRunner
from management import tools
from management.services.startup import prepare

from tests.conftest import make_pdf

BRANCH = "Offensive Security/Penetration Testing"


class PathBackend:
    """Answers like the model: one good arrow, one that closes a loop, one with an unknown book."""
    def __init__(self, *args, **kwargs):
        pass

    def start(self):
        pass

    def send(self, content):
        assert "<BRANCH>" not in content and "Nhánh: " in content
        a, b = re.findall(r"^- B(\d+) \|", content, re.M)[:2]
        return f"## Lộ trình\n- B{a} -> B{b}: nền tảng trước\n- B{b} -> B{a}: vòng lặp\n- B999 -> B{a}: bịa\n"


def setup_branch(con, settings):
    """Black Hat Bash and Malware Data Science in one branch, both with a level."""
    prepare(con, settings)
    ids = fields_repo.id_by_path(con)
    bash = books_repo.find_by_stem(con, "Black Hat Bash (2024)")["id"]
    mal = books_repo.find_by_stem(con, "Malware Data Science (2018)")["id"]
    books_repo.set_fields(con, bash, [ids[(BRANCH + "/Methodology & Kali Linux").lower()]], auto=False)
    books_repo.set_fields(con, mal, [ids[BRANCH.lower()]], auto=False)
    books_repo.update(con, bash, level="trung_cap")
    books_repo.update(con, mal, level="co_ban")
    con.commit()
    return ids[BRANCH.lower()], bash, mal


@pytest.fixture
def fake_llm(monkeypatch):
    import utils.llm
    monkeypatch.setattr(utils.llm, "makeBackend", lambda *a, **k: PathBackend())


def test_drop_cycles_keeps_order_and_limits():
    edges = [(1, 2, None), (2, 3, None), (3, 1, "loop"), (1, 2, "again"), (4, 4, None),
             (5, 9, None), (6, 9, None), (7, 9, None), (8, 9, "too many")]
    kept = paths.dropCycles(edges)
    assert (3, 1, "loop") not in kept and (4, 4, None) not in kept and (8, 9, "too many") not in kept
    assert kept[:2] == [(1, 2, None), (2, 3, None)] and len(kept) == 5


def test_branch_of_a_book_is_its_level_two_field(con, settings):
    fid, bash, mal = setup_branch(con, settings)
    bmap = paths.branchMap(con)
    assert bmap[bash] == fid and bmap[mal] == fid


def test_run_paths_writes_markdown_and_skips_bad_arrows(con, settings, fake_llm):
    fid, bash, mal = setup_branch(con, settings)
    res = paths.runPaths(con, settings, log_dir=settings.data_dir)
    assert res["done"] == 1 and not res["failed"]
    links = links_repo.branchLinks(con, fid)
    assert len(links) == 1 and links[0]["note"] == "nền tảng trước"
    md = paths.mdFile(settings, BRANCH).read_text(encoding="utf-8")
    assert "by: claude" in md and " -> " in md and "B999" not in md
    assert links_repo.allBranches(con)[fid] == "claude"


def test_admin_edits_are_saved_and_protected_from_the_model(con, settings, fake_llm):
    fid, bash, mal = setup_branch(con, settings)
    paths.addArrow(con, settings, fid, mal, bash, "đọc nền trước")
    with pytest.raises(InvalidInput):
        paths.addArrow(con, settings, fid, bash, mal)              # would close a loop
    with pytest.raises(InvalidInput):
        paths.addArrow(con, settings, fid, mal, bash)              # already there
    assert links_repo.allBranches(con)[fid] == "ban"
    md = paths.mdFile(settings, BRANCH).read_text(encoding="utf-8")
    assert "by: ban" in md and "Malware Data Science (2018) -> Black Hat Bash (2024): đọc nền trước" in md
    assert paths.runPaths(con, settings, log_dir=settings.data_dir)["branches"] == 0   # hand-edited: skipped
    assert paths.runPaths(con, settings, force=True, log_dir=settings.data_dir)["done"] == 1
    paths.dropArrow(con, settings, links_repo.branchLinks(con, fid)[0]["id"])
    assert links_repo.branchLinks(con, fid) == [] and links_repo.allBranches(con)[fid] == "ban"


def test_path_file_edited_by_hand_is_imported(con, settings):
    fid, bash, mal = setup_branch(con, settings)
    file = paths.mdFile(settings, BRANCH)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(paths.renderPath(BRANCH, [("Malware Data Science (2018)", "Black Hat Bash (2024)", "ok")], by="ban"),
                    encoding="utf-8")
    assert prepare(con, settings)["paths"] == 1
    assert [(r["from_id"], r["to_id"]) for r in links_repo.branchLinks(con, fid)] == [(mal, bash)]
    assert prepare(con, settings)["paths"] == 0                   # unchanged file: not imported again


def test_new_books_are_renamed_and_duplicates_set_aside(con, settings):
    prepare(con, settings)
    inbox = settings.sources_dir / "adds"
    inbox.mkdir()
    make_pdf(inbox / "Practical_Malware_Analysis_2012_(z-lib.org).pdf")
    make_pdf(inbox / "Black Hat Bash (2024).pdf")                 # already in the library
    rep = ingest.runIngest(con, settings, use_llm=False, notify=lambda _: None)
    assert rep["added"] == ["Practical Malware Analysis (2012).pdf"]
    assert (settings.sources_dir / "Practical Malware Analysis (2012).pdf").is_file()
    assert (inbox / "_trung" / "Black Hat Bash (2024).pdf").is_file()
    assert books_repo.find_by_stem(con, "Practical Malware Analysis (2012)") is not None


def test_clean_title():
    assert ingest.cleanTitle("Hacking_APIs [Retail] (Packt)") == "Hacking APIs"
    assert ingest.targetName("Hacking APIs", 2022, ".PDF") == "Hacking APIs (2022).pdf"


def test_job_runner_runs_one_tool_at_a_time(settings):
    runner = JobRunner(settings, tools.HANDLERS, tools.LABELS, unstoppable=("sync",))
    runner.start("sync", {})
    for _ in range(100):
        if runner.snapshot()["status"] != "running":
            break
        time.sleep(0.05)
    job = runner.snapshot()
    assert job["status"] == "done" and job["lines"][-1].endswith("Xong.")
    with pytest.raises(InvalidInput):
        runner.start("rm -rf", {})


@pytest.fixture
def client(settings, con):
    setup_branch(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    return TestClient(create_app(settings))


def test_only_admin_edits_arrows_and_runs_tools(client, con):
    fid = fields_repo.id_by_path(con)[BRANCH.lower()]
    bash = books_repo.find_by_stem(con, "Black Hat Bash (2024)")["id"]
    mal = books_repo.find_by_stem(con, "Malware Data Science (2018)")["id"]
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    body = {"field_id": fid, "from_id": mal, "to_id": bash}
    assert client.post("/api/admin/links", json=body).status_code == 403
    assert client.post("/api/admin/jobs", json={"kind": "sync"}).status_code == 403
    assert client.get("/api/admin/overview").status_code == 403
    client.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"})
    res = client.post("/api/admin/links", json=body)
    assert res.status_code == 200 and len(res.json()) == 1
    assert client.post("/api/admin/links", json={**body, "from_id": bash, "to_id": mal}).status_code == 422
    lib = client.get("/api/library").json()
    assert lib["links"][0]["from_id"] == mal and lib["branch_of"][str(bash)] == fid and lib["branch_by"][str(fid)] == "ban"
    over = client.get("/api/admin/overview").json()
    assert over["counts"]["books"] == 3 and any(b["field_id"] == fid and b["links"] == 1 for b in over["branches"])
    assert client.delete(f"/api/admin/links/{lib['links'][0]['id']}").json() == []
    assert client.post("/api/admin/jobs", json={"kind": "nope"}).status_code == 422


def test_branch_layout_is_saved_in_the_path_file(con, settings, fake_llm):
    fid, bash, mal = setup_branch(con, settings)
    layout = paths.saveLayout(con, settings, fid, [mal, bash], {bash: 1})
    assert [(r["book_id"], r["step"]) for r in layout] == [(mal, 0), (bash, 1)]
    assert links_repo.allBranches(con)[fid] == "ban"
    text = paths.mdFile(settings, BRANCH).read_text(encoding="utf-8")
    assert "## Bố cục\n- Malware Data Science (2018)\n- [cột 2] Black Hat Bash (2024)" in text
    with pytest.raises(InvalidInput):
        paths.saveLayout(con, settings, fid, [mal, 999], {})
    links_repo.replaceLayout(con, fid, [])                       # forget it, then read the file again
    con.execute("UPDATE path_branches SET md_hash = NULL")
    con.commit()
    paths.importPaths(con, settings)
    assert [(r["book_id"], r["step"]) for r in links_repo.branchLayout(con, fid)] == [(mal, 0), (bash, 1)]
    paths.runPaths(con, settings, force=True, log_dir=settings.data_dir)   # a new path from the model is unarranged
    assert links_repo.branchLayout(con, fid) == []


def test_branch_lane_columns(con, settings, fake_llm):
    fid, bash, mal = setup_branch(con, settings)
    paths.saveLayout(con, settings, fid, [mal, bash], {}, {"trung_cap": 2})
    assert paths.parseColumns(links_repo.branchInfo(con, fid)["columns"]) == {"trung_cap": 2}
    assert "columns: trung_cap=2" in paths.mdFile(settings, BRANCH).read_text(encoding="utf-8")
    paths.runPaths(con, settings, force=True, log_dir=settings.data_dir)          # the model's path: no columns
    assert links_repo.branchInfo(con, fid)["columns"] is None
