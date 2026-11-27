"""The shared run queue of the web (/api/queue): translate and slide runs, two lanes (app/services/runqueue.py)."""
from __future__ import annotations

import sqlite3
import sys

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_settings, needAdmin
from app.api.schemas import LaneIn, RunIn
from app.config import Settings
from app.services import runs

router = APIRouter(prefix="/api/queue")


def queueOf(request: Request):
    return request.app.state.queue


@router.get("")
def snapshot(request: Request, user: sqlite3.Row = Depends(needAdmin)):
    return queueOf(request).snapshot()


@router.post("")
def enqueue(body: RunIn, request: Request, user: sqlite3.Row = Depends(needAdmin),
            settings: Settings = Depends(get_settings)):
    run = body.model_dump()
    snap = queueOf(request).add(run)
    try:
        runs.remember(settings, run)                  # only so the form is filled in next time
    except Exception as exc:                          # the run is queued: never answer an error for it
        print(f"[queue] không ghi nhớ được tuỳ chọn: {exc}", file=sys.stderr)
    return snap


@router.delete("/{run_id}")
def drop_run(run_id: int, request: Request, user: sqlite3.Row = Depends(needAdmin)):
    return queueOf(request).remove(run_id)


@router.post("/stop")
def stop(body: LaneIn, request: Request, user: sqlite3.Row = Depends(needAdmin)):
    return queueOf(request).stop(body.lane)


@router.post("/resume")
def resume(body: LaneIn, request: Request, user: sqlite3.Row = Depends(needAdmin)):
    return queueOf(request).resume(body.lane)
