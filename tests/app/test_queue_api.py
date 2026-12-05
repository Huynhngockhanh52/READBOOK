"""HTTP API của hàng đợi chung (/api/queue): lượt dịch và lượt slide, hai làn, chỉ admin."""
import sys
import time

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.services import auth, runs
from management.services.startup import prepare
from translate.workspace import BookCfg, Chapter, readBook, writeBook


@pytest.fixture
def client(settings, con):
    prepare(con, settings)
    auth.setAdmin(con, "admin", "admin-pass-123")
    writeBook(settings.translate_dir / "2024" / "X",
              BookCfg("X", "X (2024)", "BOOKS/X (2024).pdf", "pdf", {"columns": 2}, [Chapter("01", pages=[1, 2])]))
    c = TestClient(create_app(settings))
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"}).status_code == 200
    return c


def run(**kw):
    return {"kind": "slide", "year": "2024", "title": "X", "steps": "45", "keys": ["01"], "model": "codex",
            "options": {}, **kw}


def test_invalid_runs_rejected(client):
    assert client.post("/api/queue", json=run(kind="translate", steps="5")).status_code == 422
    assert client.post("/api/queue", json=run(steps="6")).status_code == 422
    assert client.post("/api/queue", json=run(options={"template": "nope"})).status_code == 422
    assert client.post("/api/queue", json=run(kind="export")).status_code == 422
    assert client.post("/api/queue", json=run(title="Nope")).status_code == 404
    snap = client.get("/api/queue").json()
    assert set(snap["lanes"]) == {"ai", "quick"} and snap["done"] == []
    assert all(ln["state"] == "idle" and ln["waiting"] == [] for ln in snap["lanes"].values())


def test_valid_slide_run_remembers_template(client, settings):
    queue = client.app.state.queue
    queue.build = lambda r: (runs.commandFor(settings, r), [sys.executable, "-c", "pass"])[1]  # kiểm tra thật, chạy giả
    res = client.post("/api/queue", json=run(options={"template": "base_blue"}))
    assert res.status_code == 200
    options = readBook(settings.translate_dir / "2024" / "X").options
    assert options == {"columns": 2, "slide_model": "codex", "slide_template": "base_blue"}
    end = time.monotonic() + 10
    while not client.get("/api/queue").json()["done"] and time.monotonic() < end:
        time.sleep(0.1)
    done = client.get("/api/queue").json()["done"][0]
    assert (done["kind"], done["lane"], done["result"]) == ("slide", "quick", "done")


def test_lane_controls(client):
    assert client.post("/api/queue/stop", json={"lane": "quick"}).status_code == 422       # không có gì đang chạy
    assert client.post("/api/queue/resume", json={"lane": "ai"}).status_code == 422       # không ở trạng thái dừng
    assert client.post("/api/queue/stop", json={"lane": "bus"}).status_code == 422
    assert client.delete("/api/queue/999").status_code == 422


def test_viewer_forbidden(client):
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    for method, path in (("GET", "/api/queue"), ("POST", "/api/queue"), ("POST", "/api/queue/stop"),
                         ("POST", "/api/queue/resume"), ("DELETE", "/api/queue/1")):
        assert client.request(method, path, json=run() if path == "/api/queue" else {"lane": "ai"}).status_code == 403, path


def test_remember_failing_never_fails_the_queued_run(client, settings, monkeypatch):
    """Remembering the form's options is a convenience done after queueing: if it fails (file locked, odd book.toml)
    the request still answers 200 with the run's id, so "Xuất PDF" never queues the same run twice."""
    from slide import service as slide_service

    queue = client.app.state.queue
    queue.build = lambda r: (runs.commandFor(settings, r), [sys.executable, "-c", "pass"])[1]

    def locked(*a, **k):
        raise PermissionError("[WinError 32] The process cannot access the file")
    monkeypatch.setattr(slide_service, "rememberOptions", locked)
    res = client.post("/api/queue", json=run(steps="5"))
    assert res.status_code == 200 and isinstance(res.json()["added"], int)


def pipelineRun(**kw):
    return {"kind": "pipeline", "year": "2024", "title": "X", "steps": "all", "keys": ["01"], "model": "codex",
            "options": {"review": "wait", "template": "base_blue", "pdf": True}, **kw}


def test_pipeline_run_queued_in_ai_lane_and_remembered(client, settings):
    queue = client.app.state.queue
    built = []
    queue.build = lambda r: (built.append(runs.commandFor(settings, r)), [sys.executable, "-c", "pass"])[1]
    res = client.post("/api/queue", json=pipelineRun())
    assert res.status_code == 200, res.text
    assert built[0][1].replace("\\", "/").endswith("src/code/pipeline/run.py") and "--overwrite" not in built[0]
    end = time.monotonic() + 10
    while not client.get("/api/queue").json()["done"] and time.monotonic() < end:
        time.sleep(0.1)
    done = client.get("/api/queue").json()["done"][0]
    assert (done["kind"], done["lane"], done["result"]) == ("pipeline", "ai", "done")
    options = readBook(settings.translate_dir / "2024" / "X").options
    assert options["pipeline_review"] == "wait" and options["pipeline_pdf"] is True
    assert options["slide_template"] == "base_blue" and options["slide_model"] == "codex" and options["model"] == "codex"


def test_pipeline_run_rejects(client):
    assert client.post("/api/queue", json=pipelineRun(steps="1234")).status_code == 422
    assert client.post("/api/queue", json=pipelineRun(options={"review": "maybe"})).status_code == 422
    assert client.post("/api/queue", json=pipelineRun(options={"overwrite": True})).status_code == 422


def test_after_stop_cleans_powerpoint_for_pipeline_with_pdf(client, settings, monkeypatch):
    seen = []
    monkeypatch.setattr(runs.pdf, "killOwned", lambda path, since=0.0: seen.append(path.name))
    runs.afterStop(settings, {"kind": "pipeline", "year": "2024", "title": "X", "options": {"pdf": True}, "_wall": 0})
    runs.afterStop(settings, {"kind": "pipeline", "year": "2024", "title": "X", "options": {"pdf": False}, "_wall": 0})
    assert seen == [".powerpoint.pid"]


def termRun(**kw):
    return {"kind": "term", "year": "terms", "title": "Thuật ngữ", "steps": "12", "keys": [], "model": "codex",
            "options": {"scope_name": "AI Agents"}, **kw}


def test_term_run_quick_lane(client, settings):
    queue = client.app.state.queue
    built = []
    queue.build = lambda r: (built.append(runs.commandFor(settings, r)), [sys.executable, "-c", "pass"])[1]
    res = client.post("/api/queue", json=termRun(keys=["A (2026)"], options={"field": 216, "scope_name": "AI Agents"}))
    assert res.status_code == 200, res.text
    cmd = built[0]
    assert cmd[1].replace("\\", "/").endswith("src/code/terminology/run.py")
    assert cmd[cmd.index("--root") + 1] == str(settings.term_dir) and cmd[cmd.index("--books") + 1] == "A (2026)"
    assert cmd[cmd.index("--field") + 1] == "216" and cmd[cmd.index("-s") + 1] == "12"
    end = time.monotonic() + 10
    while not client.get("/api/queue").json()["done"] and time.monotonic() < end:
        time.sleep(0.1)
    done = client.get("/api/queue").json()["done"][0]
    assert (done["kind"], done["lane"], done["result"]) == ("term", "quick", "done")
    assert runs.laneOf(termRun(steps="3")) == "ai" and runs.laneOf(termRun(steps="2")) == "quick"


def test_term_filter_run_is_an_ai_run_for_named_books(settings):
    """Bước f (AI lọc thuật ngữ của một cuốn): làn ai, có --model, phải chỉ rõ cuốn."""
    cmd = runs.commandFor(settings, termRun(steps="f", keys=["A (2026)"], model="claude", options={"scope_name": "Lọc A"}))
    assert cmd[cmd.index("-s") + 1] == "f" and cmd[cmd.index("--model") + 1] == "claude" and cmd[cmd.index("--books") + 1] == "A (2026)"
    assert runs.laneOf(termRun(steps="f")) == "ai"
    with pytest.raises(Exception, match="cuốn"):
        runs.commandFor(settings, termRun(steps="f", keys=[]))


def test_term_run_rejects(client):
    assert client.post("/api/queue", json=termRun(title="X")).status_code == 422
    assert client.post("/api/queue", json=termRun(steps="5")).status_code == 422
    assert client.post("/api/queue", json=termRun(options={"bad": 1})).status_code == 422
    assert client.post("/api/queue", json=termRun(keys=["a|b"])).status_code == 422


def test_term_run_rejects_path_like_keys(client):
    assert client.post("/api/queue", json=termRun(keys=["..\\x"])).status_code == 422
    assert client.post("/api/queue", json=termRun(keys=["a/b"])).status_code == 422
