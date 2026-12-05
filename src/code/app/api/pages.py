"""The web app's files, plus its page addresses: /management/books, /terminology/study/<key>… are not files, so they
get index.html and the shell opens the page from the address (web/js/shell/url.js). A missing file (a path with a
dot in its last part, e.g. /css/x.css) and anything under /api/ or /covers/ stay 404."""
from __future__ import annotations

from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles

NOT_PAGES = ("api/", "covers/")


class AppFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            path = path.replace("\\", "/")                   # Starlette joins with os.sep on Windows
            last = path.rstrip("/").rsplit("/", 1)[-1]
            if exc.status_code != 404 or "." in last or path.startswith(NOT_PAGES):
                raise
            return await super().get_response("index.html", scope)
