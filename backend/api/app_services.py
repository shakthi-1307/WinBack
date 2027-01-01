"""The long-lived objects the web app shares: database, gateway and AI."""

from __future__ import annotations

from functools import lru_cache

from backend.config.app_settings import app_settings
from backend.config.config_report import gateway_is_live, model_is_live
from backend.database.session_store import SessionStore
from backend.live_recovery.recovery_tools import RecoveryTools
from backend.llm.client_interface import LLMClient
from backend.llm.daily_call_limit import DailyLimitedClient
from backend.llm.live_client import LiveClient
from backend.payments.gateways.fake_gateway import FakeGateway
from backend.payments.gateways.gateway_interface import Gateway
from backend.payments.gateways.razorpay_gateway import RazorpayGateway

CHAT_TIMEOUT_SECONDS = 12
"""Someone is waiting for an answer, so give up sooner than a batch run would."""


@lru_cache(maxsize=1)
def session_store() -> SessionStore:
    return SessionStore(app_settings().database_path)


@lru_cache(maxsize=1)
def _ai_client() -> LLMClient | None:
    if not model_is_live():
        return None
    return DailyLimitedClient(LiveClient(timeout_seconds=CHAT_TIMEOUT_SECONDS),
                              app_settings().ai_calls_per_day)


def ai_status() -> str:
    """'off', 'working' or 'not_answering'. A key alone doesn't prove the AI
    works, so this looks at how the latest call went."""
    client = _ai_client()
    if client is None:
        return "off"
    return "not_answering" if client.usage.consecutive_failures else "working"


@lru_cache(maxsize=1)
def _gateway() -> Gateway:
    """Razorpay TEST mode when keys are set (live keys are refused), otherwise
    a stand-in. The dashboard always shows which one is in use."""
    return RazorpayGateway() if gateway_is_live() else FakeGateway(failure_rate=0.0)


def recovery_tools() -> RecoveryTools:
    return RecoveryTools(gateway=_gateway(), ai=_ai_client())
