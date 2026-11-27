"""Hàng đợi chung của web: chạy các pipeline (dịch, slide) trong process riêng, hai làn song song.

Mỗi lượt là {kind, year, title, steps, keys, model, options}; build(run) dựng lệnh (sai thì ConfigError, báo ngay lúc
xếp hàng), laneOf(run) chọn làn:

    "ai"     lượt có bước gọi AI (dịch, tóm tắt, soạn slide): có thể chạy hàng giờ, có thể hết quota
    "quick"  lượt chỉ gồm bước không gọi AI (tách, trích, DOCX, PPTX, PDF): không phải chờ làn AI

Trong một làn các lượt chạy lần lượt. Hai lượt trên cùng một cuốn không bao giờ chạy cùng lúc: một làn bỏ qua (tạm
giữ) lượt của cuốn mà làn kia đang chạy, chạy lượt sau nó nếu có. Kết quả theo mã thoát của pipeline:

    0   done     chạy lượt sau
    1   failed   chạy lượt sau
    75  quota    lượt quay về đầu làn, làn đó dừng (paused) chờ "Chạy tiếp"; làn kia vẫn chạy
    stop(lane)   tắt cả cây process (claude -p / codex con), gọi onStop(lượt) để dọn phần ngoài cây process
                 (PowerPoint do bước 5 mở), lượt quay về đầu làn, làn dừng

Hàng đợi chỉ nằm trong bộ nhớ: đóng server là mất các lượt đang chờ; phần đã làm vẫn còn trên đĩa.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Callable

from utils.config import ConfigError


LANES = ("ai", "quick")
MAX_LINES = 500
MAX_DONE = 12
DONE_LINES = 40
EXIT_QUOTA = 75
EXIT_CTRL_C = 130
RUN_FIELDS = ("kind", "year", "title", "steps", "keys", "model", "options")


def killTree(pid: int) -> None:
    """Tắt process và mọi process con của nó."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    else:
        try:
            os.killpg(os.getpgid(pid), signal.SIGKILL)
        except ProcessLookupError:
            pass


def clock() -> str:
    return datetime.now().strftime("%H:%M:%S")


def public(run: dict) -> dict:
    return {k: v for k, v in run.items() if not k.startswith("_")}


class Lane:
    def __init__(self, name: str):
        self.name = name
        self.state = "idle"                      # idle | running | paused
        self.waiting: deque[dict] = deque()
        self.current: dict | None = None
        self.worker: threading.Thread | None = None
        self.proc: subprocess.Popen | None = None
        self.stopping = False
        self.resumed = False                     # "Chạy tiếp" while the stopped run was still exiting


class RunQueue:
    def __init__(self, cwd: Path, build: Callable[[dict], list[str]],
                 laneOf: Callable[[dict], str] = lambda run: "ai",
                 onStop: Callable[[dict], None] | None = None):
        """cwd: thư mục chạy lệnh (READBOOK); build(run) -> lệnh; laneOf(run) -> "ai" | "quick";
        onStop(run): dọn dẹp sau khi tắt một lượt (không được làm hỏng việc dừng nếu báo lỗi)."""
        self.cwd = Path(cwd)
        self.build = build
        self.laneOf = laneOf
        self.onStop = onStop
        self.lock = threading.Lock()
        self.wake = threading.Condition(self.lock)
        self.lanes = {name: Lane(name) for name in LANES}
        self.done: list[dict] = []
        self.seq = 0

    # ---------- điều khiển ----------

    def laneNamed(self, name: str) -> Lane:
        if name not in self.lanes:
            raise ConfigError(f"Không có làn {name!r} (chọn {' hoặc '.join(LANES)})")
        return self.lanes[name]

    def add(self, run: dict) -> dict:
        item = {k: run.get(k) for k in RUN_FIELDS}
        self.build(item)                          # sai thì báo ngay, không xếp hàng
        lane = self.laneNamed(self.laneOf(item))
        with self.lock:
            self.seq += 1
            item.update(id=self.seq, added=clock(), lane=lane.name)
            lane.waiting.append(item)
            if lane.state == "idle":
                lane.state = "running"
                self.startWorker(lane)
            self.wake.notify_all()
        return {**self.snapshot(), "added": item["id"]}       # the page follows its own run by this id

    def remove(self, run_id: int) -> dict:
        with self.lock:
            for lane in self.lanes.values():
                item = next((r for r in lane.waiting if r["id"] == run_id), None)
                if item is not None:
                    lane.waiting.remove(item)
                    if lane.state == "paused" and not lane.waiting and lane.current is None:
                        lane.state = "idle"
                    self.wake.notify_all()
                    break
            else:
                raise ConfigError("Không có lượt này trong hàng chờ")
        return self.snapshot()

    def stop(self, name: str) -> dict:
        with self.lock:
            lane = self.laneNamed(name)
            if lane.current is None:
                raise ConfigError("Không có lượt nào đang chạy ở làn này")
            lane.stopping = True
            lane.resumed = False
            lane.state = "paused"
            proc, cur = lane.proc, lane.current
        if proc is not None:
            killTree(proc.pid)
        self.cleanup(cur)
        return self.snapshot()

    def resume(self, name: str) -> dict:
        with self.lock:
            lane = self.laneNamed(name)
            if lane.state != "paused":
                raise ConfigError("Làn này không ở trạng thái dừng")
            if lane.current is not None:          # the stopped run is still exiting: its worker runs it again after
                lane.resumed = True
                lane.state = "running"
            else:
                lane.state = "running" if lane.waiting else "idle"
                if lane.state == "running":
                    self.startWorker(lane)
            self.wake.notify_all()
        return self.snapshot()

    def shutdown(self) -> None:
        """Server tắt: tắt các lượt đang chạy, không chạy tiếp lượt nào."""
        with self.lock:
            busy = []
            for lane in self.lanes.values():
                lane.state = "paused"
                lane.stopping = True
                busy.append((lane.proc, lane.current))
            self.wake.notify_all()
        for proc, cur in busy:
            if proc is not None:
                killTree(proc.pid)
            if cur is not None:
                self.cleanup(cur)

    def cleanup(self, cur: dict) -> None:
        if self.onStop is None:
            return
        try:
            self.onStop(cur)
        except Exception as exc:          # dọn dẹp lỗi không được làm hỏng việc dừng
            self.say(cur, f"[LỖI] Dọn dẹp sau khi dừng: {type(exc).__name__}: {exc}")

    def snapshot(self) -> dict:
        with self.lock:
            lanes = {}
            for name, lane in self.lanes.items():
                cur = None
                if lane.current is not None:
                    cur = public(lane.current)
                    cur["lines"] = list(lane.current["lines"])
                    cur["elapsed"] = round(time.monotonic() - lane.current["_t0"])
                lanes[name] = {"state": lane.state, "current": cur, "waiting": [dict(r) for r in lane.waiting],
                               "held": lane.state == "running" and lane.current is None and bool(lane.waiting)}
            return {"lanes": lanes, "done": [dict(d) for d in self.done]}

    # ---------- chạy ----------

    def startWorker(self, lane: Lane) -> None:
        """Gọi khi đang giữ lock."""
        if lane.worker is None or not lane.worker.is_alive():
            lane.worker = threading.Thread(target=self.loop, args=(lane,), daemon=True)
            lane.worker.start()

    def nextRun(self, lane: Lane) -> dict | None:
        """Lượt chờ đầu tiên không trùng cuốn với lượt đang chạy ở làn khác (gọi khi đang giữ lock)."""
        busy = {(o.current["year"], o.current["title"]) for o in self.lanes.values()
                if o is not lane and o.current is not None}
        return next((r for r in lane.waiting if (r["year"], r["title"]) not in busy), None)

    def loop(self, lane: Lane) -> None:
        while True:
            with self.lock:
                while True:
                    if lane.state != "running" or not lane.waiting:
                        if lane.state == "running":
                            lane.state = "idle"
                        lane.worker = None
                        return
                    run = self.nextRun(lane)
                    if run is not None:
                        break
                    self.wake.wait(timeout=1.0)     # cuốn này đang chạy ở làn kia: chờ nó xong
                lane.waiting.remove(run)
                cur = {**run, "lines": [], "started": clock(), "_t0": time.monotonic(), "_wall": time.time()}
                lane.current = cur
                lane.stopping = False
            try:
                result, code = self.runOne(lane, cur)
            except Exception as exc:          # never leave the lane stuck with a "current" run
                self.say(cur, f"[LỖI] {type(exc).__name__}: {exc}")
                with self.lock:
                    lane.proc = None
                result, code = "failed", None
            with self.lock:
                rec = {k: v for k, v in public(cur).items() if k != "lines"}
                rec.update(result=result, exit=code, elapsed=round(time.monotonic() - cur["_t0"]),
                           lines=cur["lines"][-DONE_LINES:])
                if result in ("quota", "stopped"):
                    lane.waiting.appendleft(run)
                    if not (result == "stopped" and lane.resumed):
                        lane.state = "paused"
                lane.resumed = False
                self.done.insert(0, rec)
                del self.done[MAX_DONE:]
                lane.current = None
                self.wake.notify_all()

    def say(self, cur: dict, line: str) -> None:
        cur["lines"].append(f"{clock()}  {line}")
        del cur["lines"][:-MAX_LINES]

    def runOne(self, lane: Lane, cur: dict) -> tuple[str, int | None]:
        try:
            cmd = self.build(cur)
        except ConfigError as exc:
            self.say(cur, f"[LỖI] {exc}")
            return "failed", None
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
        flags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
        try:
            proc = subprocess.Popen(cmd, cwd=self.cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                                    env=env, creationflags=flags, start_new_session=sys.platform != "win32")
        except OSError as exc:
            self.say(cur, f"[LỖI] Không chạy được lệnh: {exc}")
            return "failed", None
        with self.lock:
            lane.proc = proc
            stop_now = lane.stopping
        if stop_now:
            killTree(proc.pid)
        assert proc.stdout is not None
        for line in proc.stdout:
            self.say(cur, line.rstrip())
        code = proc.wait()
        with self.lock:
            lane.proc = None
            stopped = lane.stopping
        if stopped or code == EXIT_CTRL_C:
            self.say(cur, "Đã dừng. Chương đang làm dở sẽ được làm lại ở lần chạy sau.")
            return "stopped", code
        if code == EXIT_QUOTA:
            return "quota", code
        return ("done" if code == 0 else "failed"), code
