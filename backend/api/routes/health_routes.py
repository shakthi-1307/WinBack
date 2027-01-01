"""Is the app up, and what is it connected to?"""

from __future__ import annotations

from fastapi import APIRouter

from backend.api.app_services import ai_status
from backend.config.config_report import gateway_is_live

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health() -> dict:
    return {
        "ok": True,
        "ai": ai_status(),
        "razorpay_test_mode_connected": gateway_is_live(),
    }
