"""The Stop button: JobRunner.stop() and the tools checking `stop()` between books / branches."""
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.errors import InvalidInput
from app.services import auth
from management import tools
from management.services import paths, summary
from app.services.jobs import JobRunner
from management.services.startup import prepare

from .test_paths import fake_llm, setup_branch  # noqa: F401  (fixture)
from .test_summary import FakeBackend


def wait(runner, busy=("running", "stopping")):
    for _ in range(200):
        if runner.snapshot()["status"] not in busy:
            return runner.snapshot()
        time.sleep(0.02)
    raise AssertionError("job did not finish")


def test_stop_a_running_job(settings, monkeypatch):
    started = threading.Event()

    def slow(con, settings, params, say, stop):
        started.set()
        while not stop():
            time.sleep(0.01)
        say("thấy lệnh dừng")
        return {"done": 1}

    monkeypatch.setitem(tools.HANDLERS, "summarize", slow)
    runner = JobRunner(settings, tools.HANDLERS, tools.LABELS, unstoppable=("sync",))
    with pytest.raises(InvalidInput):
        runner.stop()                                          # nothing running
    runner.start("summarize", {})
    started.wait(2)
    assert runner.stop()["status"] == "stopping"
    with pytest.raises(InvalidInput):
        runner.start("paths", {})                              # still busy while stopping
    job = wait(runner)
    assert job["status"] == "stopped" and any("Đã dừng" in line for line in job["lines"])
    assert "_stop" not in job


def test_rescan_cannot_be_stopped(settings, monkeypatch):
    gate = threading.Event()
    monkeypatch.setitem(tools.HANDLERS, "sync", lambda con, s, p, say, stop: gate.wait(2))
    runner = JobRunner(settings, tools.HANDLERS, tools.LABELS, unstoppable=("sync",))
    runner.start("sync", {})
    with pytest.raises(InvalidInput):
        runner.stop()
    gate.set()
    assert wait(runner)["status"] == "done"


def test_summary_stops_after_the_books_already_asked(con, settings, monkeypatch):
    import utils.llm
    asked = []

    class Counting(FakeBackend):
        def send(self, content):
            asked.append(content)
            return super().send(content)

    monkeypatch.setattr(utils.llm, "makeBackend", lambda *a, **k: Counting())
    prepare(con, settings)
    res = summary.runSummary(con, settings, limit=0, jobs=1, log_dir=settings.data_dir, stop=lambda: len(asked) >= 1)
    assert res["books"] == 3 and res["done"] == 1 and res["stopped"] == summary.USER_STOP and not res["failed"]
    assert len(list(settings.summary_dir.glob("*.md"))) == 1          # the finished book is kept


def test_paths_stop_before_the_next_branch(con, settings, fake_llm):  # noqa: F811
    setup_branch(con, settings)
    res = paths.runPaths(con, settings, log_dir=settings.data_dir, stop=lambda: True)
    assert res["done"] == 0 and res["stopped"] == summary.USER_STOP


def test_only_admin_stops_jobs(settings, con):
    auth.setAdmin(con, "admin", "admin-pass-123")
    client = TestClient(create_app(settings))
    client.post("/api/auth/register", json={"username": "khach", "password": "khach-pass-1"})
    assert client.post("/api/admin/jobs/stop").status_code == 403
    client.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"})
    assert client.post("/api/admin/jobs/stop").status_code == 422          # nothing running
