"""How WinBack compares with simple retrying on 400 made-up payments."""

from __future__ import annotations

from fastapi import APIRouter

from backend.evaluation.dashboard_comparison import compare_strategies

router = APIRouter(prefix="/api/results", tags=["results"])


@router.get("")
def results() -> dict:
    return compare_strategies()
