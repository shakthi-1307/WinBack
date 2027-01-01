"""The two measurements: payments recovered, and replies understood."""

from __future__ import annotations

from fastapi import APIRouter

from backend.evaluation.dashboard_comparison import compare_strategies
from backend.reply_evaluation.score_report import latest_results

router = APIRouter(prefix="/api/results", tags=["results"])


@router.get("")
def results() -> dict:
    return {**compare_strategies(), "reply_reading": latest_results()}
