"""Background jobs started from the web page (the Management tools are in management/tools.py).

One job runs at a time, in a background thread with its own database connection; the page polls
`snapshot()` to show the progress lines. `stop()` (the Stop button) asks the job to end early:
status running -> stopping -> stopped. The tools check it between books / branches, so the LLM calls
already running finish and are saved (a rescan is short and cannot be stopped)."""
from __future__ import annotations

import threading
import time
import traceback
from datetime import datetime

from app.config import Settings
from app.db import connect
from app.errors import InvalidInput

MAX_LINES = 500
BUSY = ("running", "stopping")


class JobRunner:
    """handlers: {kind: fn(con, settings, params, say, stop)}; labels: {kind: name shown on the page};
    unstoppable: kinds that are short and cannot be stopped half-way."""

    def __init__(self, settings: Settings, handlers: dict, labels: dict, unstoppable: tuple[str, ...] = ()):
        self.settings = settings
        self.handlers = handlers
        self.labels = labels
        self.unstoppable = unstoppable
        self.lock = threading.Lock()
        self.job: dict | None = None
        self.seq = 0

    def start(self, kind: str, params: dict) -> dict:
        if kind not in self.handlers:
            raise InvalidInput(f"Không có công cụ '{kind}'")
        with self.lock:
            if self.job and self.job["status"] in BUSY:
                raise InvalidInput(f"Đang chạy '{self.labels[self.job['kind']]}', hãy chờ xong")
            self.seq += 1
            self.job = {"id": self.seq, "kind": kind, "label": self.labels[kind], "params": params, "status": "running",
                        "lines": [], "result": None, "started": datetime.now().strftime("%H:%M:%S"), "elapsed": 0}
            job = self.job
        job["_t0"] = time.monotonic()
        job["_stop"] = threading.Event()
        threading.Thread(target=self.run, args=(job,), daemon=True).start()
        return self.snapshot()

    def say(self, job: dict, line: str) -> None:
        job["lines"].append(f"{datetime.now():%H:%M:%S}  {line}")
        del job["lines"][:-MAX_LINES]

    def run(self, job: dict) -> None:
        con = connect(self.settings.db_path)
        try:
            job["result"] = self.handlers[job["kind"]](con, self.settings, job["params"], lambda s: self.say(job, s),
                                                  job["_stop"].is_set)
            if job["_stop"].is_set():
                job["status"] = "stopped"
                self.say(job, "Đã dừng theo yêu cầu. Phần đã làm xong được giữ lại; chạy lại công cụ để làm tiếp.")
            else:
                job["status"] = "done"
                self.say(job, "Xong.")
        except Exception as exc:          # shown to the admin, never crashes the server
            job["status"] = "failed"
            self.say(job, f"Lỗi: {exc}")
            self.say(job, traceback.format_exc().strip().splitlines()[-1])
        finally:
            job["elapsed"] = round(time.monotonic() - job["_t0"])
            con.close()

    def stop(self) -> dict:
        """Ask the running job to end after the books / branches already started."""
        with self.lock:
            job = self.job
            if not job or job["status"] not in BUSY:
                raise InvalidInput("Không có công cụ nào đang chạy")
            if job["kind"] in self.unstoppable:
                raise InvalidInput("Quét lại thư mục chạy nhanh, không dừng giữa chừng được")
            if job["status"] == "running":
                job["_stop"].set()
                job["status"] = "stopping"
                self.say(job, "Đang dừng: không bắt đầu cuốn / nhánh mới, chờ các lượt đang gọi LLM xong…")
        return self.snapshot()

    def snapshot(self) -> dict | None:
        job = self.job
        if job is None:
            return None
        out = {k: v for k, v in job.items() if not k.startswith("_")}
        if job["status"] in BUSY:
            out["elapsed"] = round(time.monotonic() - job["_t0"])
        out["lines"] = list(job["lines"])
        return out
