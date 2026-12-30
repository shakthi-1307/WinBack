"""Is the app up, and what is it connected to?"""

from __future__ import annotations

from fastapi import APIRouter

from backend.config.config_report import gateway_is_live, model_is_live

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health() -> dict:
    return {
        "ok": True,
        "ai_connected": model_is_live(),
        "razorpay_test_mode_connected": gateway_is_live(),
    }
