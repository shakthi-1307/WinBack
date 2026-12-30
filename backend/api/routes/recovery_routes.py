"""The shop as a whole: overview, next day, pause, start again."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from backend.api.app_services import recovery_tools
from backend.api.dashboard_view import dashboard
from backend.api.visitor_session import start_again, visitor_session
from backend.live_recovery.recovery_calendar import go_to_next_day

router = APIRouter(prefix="/api/recovery", tags=["recovery"])


@router.get("")
def overview(request: Request, response: Response) -> dict:
    with visitor_session(request, response) as session:
        return dashboard(session)


@router.post("/next-day")
def next_day(request: Request, response: Response) -> dict:
    with visitor_session(request, response) as session:
        go_to_next_day(session, recovery_tools())
        return dashboard(session)


@router.post("/pause")
def pause(request: Request, response: Response) -> dict:
    """The stop button: nothing is charged or sent until Resume is pressed."""
    with visitor_session(request, response) as session:
        session.paused = True
        return dashboard(session)


@router.post("/resume")
def resume(request: Request, response: Response) -> dict:
    with visitor_session(request, response) as session:
        session.paused = False
        return dashboard(session)


@router.post("/start-again")
def restart(request: Request, response: Response) -> dict:
    return dashboard(start_again(request, response))
