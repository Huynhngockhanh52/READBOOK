"""The Management tools of the admin page (rescan, new books, summaries, learning paths), run by app.services.jobs."""
from __future__ import annotations

from management.services import ingest, paths, summary
from management.services.startup import prepare


def doSync(con, settings, params, say, stop):
    return prepare(con, settings, say)


def doIngest(con, settings, params, say, stop):
    return ingest.runIngest(con, settings, model=params.get("model", "claude"), use_api=bool(params.get("api")),
                            jobs=int(params.get("jobs") or 1), notify=say, stop=stop)


def doSummary(con, settings, params, say, stop):
    prepare(con, settings, say)
    return summary.runSummary(con, settings, model=params.get("model", "claude"), use_api=bool(params.get("api")),
                              limit=int(params.get("limit") if params.get("limit") is not None else 30),
                              force=bool(params.get("force")), jobs=int(params.get("jobs") or 1), notify=say,
                              stop=stop)


def doPaths(con, settings, params, say, stop):
    fid = params.get("field_id")
    res = paths.runPaths(con, settings, model=params.get("model", "claude"), use_api=bool(params.get("api")),
                         fids={int(fid)} if fid else None, force=bool(params.get("force")), notify=say, stop=stop)
    if not res["branches"] and not stop():
        say("Không có nhánh nào cần tạo lộ trình (cần ít nhất 2 cuốn đã có cấp độ; nhánh chỉnh tay cần chọn 'Ghi đè').")
    return res


HANDLERS = {"sync": doSync, "ingest": doIngest, "summarize": doSummary, "paths": doPaths}
LABELS = {"sync": "Quét lại thư mục", "ingest": "Xử lý sách mới", "summarize": "Viết tóm tắt", "paths": "Tạo lộ trình học"}
