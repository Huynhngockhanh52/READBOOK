"""The FastAPI application: the routers of every function (accounts, Management, ...), cover images (login
required) and the web UI."""
from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import replace
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.api.pages import AppFiles

from account import api as account_api
from app.config import ROOT_DIR, Settings, load_settings
from app.db import connect
from app.errors import Forbidden, InvalidInput, NotFound, Unauthorized
from app.api import auth as auth_api
from app.api import queue as queue_api
from app.services import runs
from app.services.jobs import JobRunner
from app.services.runqueue import RunQueue
from management import api as management_api
from management import tools
from slide import api as slide_api
from terminology import api as term_api
from terminology import api_study as term_study_api
from management import api_fields as fields_api
from management import api_toc as toc_api
from translate import api as translate_api
from translate.service import Missing
from utils.config import ConfigError

ERROR_CODES = {NotFound: 404, InvalidInput: 422, Unauthorized: 401, Forbidden: 403,
               Missing: 404, ConfigError: 422}     # the last two: Translate and Slide (translate.service)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    settings.covers_dir.mkdir(parents=True, exist_ok=True)

    if settings.translate_dir is None:
        settings = replace(settings, translate_dir=ROOT_DIR / "data")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        app.state.queue.shutdown()    # closing the window must not leave a claude -p (or our PowerPoint) running

    app = FastAPI(title="READBOOK", docs_url="/api/docs", redoc_url=None, lifespan=lifespan)
    app.state.settings = settings
    app.state.connect = lambda: connect(settings.db_path)
    app.state.tools = JobRunner(settings, tools.HANDLERS, tools.LABELS, unstoppable=("sync",))  # Management tools
    app.state.queue = RunQueue(ROOT_DIR, build=lambda run: runs.commandFor(settings, run), laneOf=runs.laneOf,
                               onStop=lambda run: runs.afterStop(settings, run))      # Translate + Slide runs

    @app.middleware("http")
    async def same_site_only(request: Request, call_next):
        # Another website open in the browser must not be able to log in, edit the library or open files:
        # a changing request is accepted only from a page served by this app itself.
        origin = request.headers.get("origin")
        if request.method not in ("GET", "HEAD") and origin and urlparse(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Chỉ trang của thư viện được thay đổi dữ liệu"}, status_code=403)
        response = await call_next(request)
        # The web UI is plain files that change with every update of the app: the browser must ask again each time
        # (a 304 when nothing changed) instead of keeping an old main.js / admin.js for a while.
        if not request.url.path.startswith(("/api/", "/covers/")) and "cache-control" not in response.headers:
            response.headers["Cache-Control"] = "no-cache"
        return response

    for kind, code in ERROR_CODES.items():
        app.add_exception_handler(kind, lambda _req, exc, code=code: JSONResponse({"detail": str(exc)}, status_code=code))

    app.include_router(auth_api.router)
    app.include_router(management_api.router)
    app.include_router(translate_api.router)
    app.include_router(slide_api.router)
    app.include_router(queue_api.router)
    app.include_router(account_api.router)
    app.include_router(term_api.router)
    app.include_router(term_study_api.router)
    app.include_router(toc_api.router)
    app.include_router(fields_api.router)
    app.mount("/", AppFiles(directory=settings.web_dir, html=True), name="web")
    return app
