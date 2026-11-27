"""Hàng đợi chung (Translate + Slide): hai làn chạy song song, mỗi lượt một process riêng."""
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from app.services import runs
from app.services.runqueue import RunQueue
from utils.config import ConfigError

PY = sys.executable


def fake(codes: dict):
    """build giả: lệnh python -c lấy theo run['model'] (dùng làm tên lượt)."""
    return lambda run: [PY, "-c", codes[run["model"]]]


def lane(run: dict) -> str:
    return "quick" if run["steps"] == "4" else "ai"


def run(name: str, title: str | None = None, quick: bool = False) -> dict:
    return {"kind": "translate", "year": "2024", "title": title or f"Sách {name}", "steps": "4" if quick else "3",
            "keys": [], "model": name, "options": {}}


def queue(tmp_path, codes, **kw) -> RunQueue:
    return RunQueue(tmp_path, fake(codes), laneOf=lane, **kw)


def waitFor(q: RunQueue, cond, timeout=20.0) -> dict:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        snap = q.snapshot()
        if cond(snap):
            return snap
        time.sleep(0.1)
    raise AssertionError(f"timeout: {q.snapshot()}")


def idle(snap) -> bool:
    return all(ln["state"] == "idle" and ln["current"] is None for ln in snap["lanes"].values())


def alive(pid: int) -> bool:
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
    return str(pid) in out


def test_runs_and_logs_utf8(tmp_path):
    q = queue(tmp_path, {"A": "print('xin chào')"})
    q.add(run("A"))
    snap = waitFor(q, lambda s: idle(s) and s["done"])
    done = snap["done"][0]
    assert (done["result"], done["exit"], done["lane"], done["kind"]) == ("done", 0, "ai", "translate")
    assert any("xin chào" in line for line in done["lines"])
    assert not any(k.startswith("_") for k in done)


def test_quota_pauses_and_requeues(tmp_path):
    marker = tmp_path / "second"
    code = f"import pathlib,sys; p=pathlib.Path(r'{marker}'); sys.exit(0 if p.exists() else (p.touch() or 75))"
    q = queue(tmp_path, {"A": code, "B": "pass"})
    q.add(run("A"))
    q.add(run("B"))
    snap = waitFor(q, lambda s: s["lanes"]["ai"]["state"] == "paused")
    assert snap["done"][0]["result"] == "quota"
    assert [r["model"] for r in snap["lanes"]["ai"]["waiting"]] == ["A", "B"]     # lượt hết quota quay về đầu làn
    q.resume("ai")
    snap = waitFor(q, lambda s: idle(s) and len(s["done"]) == 3)
    assert [d["result"] for d in snap["done"]] == ["done", "done", "quota"]       # mới nhất trước


def test_failure_continues(tmp_path):
    q = queue(tmp_path, {"A": "import sys; sys.exit(1)", "B": "pass"})
    q.add(run("A"))
    q.add(run("B"))
    snap = waitFor(q, lambda s: idle(s) and len(s["done"]) == 2)
    assert [(d["model"], d["result"]) for d in snap["done"]] == [("B", "done"), ("A", "failed")]


def test_quick_lane_runs_beside_a_long_ai_run(tmp_path):
    q = queue(tmp_path, {"A": "import time; time.sleep(5)", "B": "pass"})
    q.add(run("A"))
    q.add(run("B", quick=True))
    snap = waitFor(q, lambda s: s["done"], timeout=4)
    assert snap["done"][0]["model"] == "B" and snap["lanes"]["ai"]["current"]["model"] == "A"
    q.shutdown()


def test_same_book_never_runs_twice(tmp_path):
    q = queue(tmp_path, {"A": "import time; time.sleep(2)", "B": "pass", "C": "pass"})
    q.add(run("A", title="X"))
    waitFor(q, lambda s: s["lanes"]["ai"]["current"])
    q.add(run("B", title="X", quick=True))                  # cùng cuốn với A: phải chờ
    q.add(run("C", title="Y", quick=True))                  # cuốn khác: chạy luôn, không bị B chặn
    snap = waitFor(q, lambda s: any(d["model"] == "C" for d in s["done"]))
    quick = snap["lanes"]["quick"]
    assert snap["lanes"]["ai"]["current"]["model"] == "A"
    assert [r["model"] for r in quick["waiting"]] == ["B"] and quick["held"] is True
    snap = waitFor(q, lambda s: idle(s) and len(s["done"]) == 3)
    assert [d["model"] for d in snap["done"]] == ["B", "A", "C"]


def test_quota_pauses_only_ai_lane(tmp_path):
    q = queue(tmp_path, {"A": "import sys; sys.exit(75)", "B": "pass"})
    q.add(run("A"))
    q.add(run("B", quick=True))
    snap = waitFor(q, lambda s: s["lanes"]["ai"]["state"] == "paused" and len(s["done"]) == 2)
    assert snap["lanes"]["quick"]["state"] == "idle"
    assert {d["model"]: d["result"] for d in snap["done"]} == {"A": "quota", "B": "done"}


@pytest.mark.skipif(sys.platform != "win32", reason="kiểm tra cây process bằng tasklist")
def test_stop_kills_child_tree_and_calls_on_stop(tmp_path):
    parent = ("import subprocess,sys,time;"
              "c=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']);"
              "print('child', c.pid, flush=True); time.sleep(60)")
    stopped = []
    q = queue(tmp_path, {"A": parent}, onStop=stopped.append)
    q.add(run("A"))
    snap = waitFor(q, lambda s: s["lanes"]["ai"]["current"]
                   and any(" child " in f" {ln} " for ln in s["lanes"]["ai"]["current"]["lines"]))
    pid = int(next(ln for ln in snap["lanes"]["ai"]["current"]["lines"] if " child " in f" {ln} ").split()[-1])
    assert alive(pid)
    with pytest.raises(ConfigError):
        q.stop("quick")                                     # làn nhanh không có gì để dừng
    q.stop("ai")
    snap = waitFor(q, lambda s: s["lanes"]["ai"]["current"] is None)
    assert snap["lanes"]["ai"]["state"] == "paused" and snap["done"][0]["result"] == "stopped"
    assert [r["model"] for r in snap["lanes"]["ai"]["waiting"]] == ["A"]
    assert stopped and stopped[0]["model"] == "A" and stopped[0]["_wall"] <= time.time()
    end = time.monotonic() + 10
    while alive(pid) and time.monotonic() < end:
        time.sleep(0.2)
    assert not alive(pid)


def test_remove_waiting(tmp_path):
    q = queue(tmp_path, {"A": "import time; time.sleep(3)", "B": "pass"})
    q.add(run("A"))
    waitFor(q, lambda s: s["lanes"]["ai"]["current"] is not None)     # A đang chạy, B mới là lượt chờ
    rid = q.add(run("B"))["lanes"]["ai"]["waiting"][-1]["id"]
    q.remove(rid)
    assert q.snapshot()["lanes"]["ai"]["waiting"] == []
    with pytest.raises(ConfigError):
        q.remove(9999)
    with pytest.raises(ConfigError):
        q.resume("bus")
    q.shutdown()


def test_add_validates_with_build(tmp_path):
    def bad(run):
        raise ConfigError("sai")
    q = RunQueue(tmp_path, bad, laneOf=lane)
    with pytest.raises(ConfigError):
        q.add(run("A"))
    assert idle(q.snapshot()) and q.snapshot()["lanes"]["ai"]["waiting"] == []


def test_unexpected_error_does_not_jam_the_queue(tmp_path):
    calls = {"A": 0}

    def build(run):
        if run["model"] == "A":
            calls["A"] += 1
            if calls["A"] > 1:                  # lần 1 là kiểm tra lúc xếp hàng; lần 2 lúc chạy thì hỏng bất ngờ
                raise RuntimeError("bất ngờ")
        return [PY, "-c", "pass"]
    q = RunQueue(tmp_path, build, laneOf=lane)
    q.add(run("A"))
    q.add(run("B"))
    snap = waitFor(q, lambda s: idle(s) and len(s["done"]) == 2)
    assert [(d["model"], d["result"]) for d in snap["done"]] == [("B", "done"), ("A", "failed")]
    assert any("bất ngờ" in line for line in snap["done"][1]["lines"])


# ---------- runs: loại lượt, làn, dọn dẹp khi dừng ----------

def test_lane_of():
    assert runs.laneOf({"kind": "translate", "steps": "34"}) == "ai"
    assert runs.laneOf({"kind": "translate", "steps": "124"}) == "quick"
    assert runs.laneOf({"kind": "slide", "steps": "12345"}) == "ai"
    assert runs.laneOf({"kind": "slide", "steps": "145"}) == "quick"
    assert runs.laneOf({"kind": "slide", "steps": "3"}) == "ai"


def test_command_for_unknown_kind(tmp_path):
    settings = SimpleNamespace(translate_dir=tmp_path)
    with pytest.raises(ConfigError, match="Loại lượt"):
        runs.commandFor(settings, {"kind": "export", "year": "2024", "title": "X", "steps": "1"})


def test_after_stop_kills_own_powerpoint(tmp_path, monkeypatch):
    from slide import pdf
    from translate.workspace import BookCfg, Chapter, writeBook

    folder = tmp_path / "2024" / "X"
    writeBook(folder, BookCfg("X", "X (2024)", "x.pdf", "pdf", {}, [Chapter("01")]))
    calls = []
    monkeypatch.setattr(pdf, "killOwned", lambda path, since=0.0: calls.append((path, since)) or True)
    settings = SimpleNamespace(translate_dir=tmp_path)
    base = {"year": "2024", "title": "X", "_wall": 123.0}
    runs.afterStop(settings, {**base, "kind": "slide", "steps": "45"})
    runs.afterStop(settings, {**base, "kind": "slide", "steps": "34"})            # không có bước 5
    runs.afterStop(settings, {**base, "kind": "translate", "steps": "4"})
    assert calls == [(folder / "slide" / "pdf" / ".powerpoint.pid", 123.0)]


def test_add_says_which_run_it_queued(tmp_path):
    """The page that queued a run follows that run by its id (another tab may queue runs at the same time)."""
    q = queue(tmp_path, {"A": "import time; time.sleep(0.5)", "B": "print(1)"})
    first = q.add(run("A"))
    second = q.add(run("B"))
    assert second["added"] == first["added"] + 1
    ids = [r["id"] for lane in second["lanes"].values() for r in [lane["current"], *lane["waiting"]] if r]
    assert second["added"] in ids
    q.shutdown()


def test_resume_while_the_stopped_run_is_still_exiting(tmp_path, monkeypatch):
    """"Chạy tiếp" pressed before the stopped process has exited must not be undone when it finally exits: the lane
    keeps running and the run is done again from the start."""
    import app.services.runqueue as rq

    monkeypatch.setattr(rq, "killTree", lambda pid: None)        # the process takes its time to go away
    q = queue(tmp_path, {"A": "import time; time.sleep(0.8); print('xong')"})
    q.add(run("A"))
    waitFor(q, lambda s: s["lanes"]["ai"]["current"] is not None)
    q.stop("ai")
    snap = q.resume("ai")                                       # still exiting
    assert snap["lanes"]["ai"]["state"] == "running"
    snap = waitFor(q, lambda s: idle(s) and any(d["result"] == "done" for d in s["done"]))
    assert [d["result"] for d in snap["done"]] == ["done", "stopped"]
    assert snap["lanes"]["ai"]["state"] == "idle"
    q.shutdown()
