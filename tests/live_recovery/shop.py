"""A small helper that drives a demo shop in tests."""

from __future__ import annotations

from datetime import date
from itertools import count

from backend.demo.demo_customers import create_demo_session
from backend.live_recovery.recovery_calendar import go_to_next_day, start_recovery
from backend.live_recovery.recovery_tools import RecoveryTools
from backend.live_recovery.reply_handler import handle_reply
from backend.payments.gateways.fake_gateway import FakeGateway
from backend.payments.gateways.gateway_interface import GatewayError


class RecordingGateway(FakeGateway):
    def __init__(self) -> None:
        super().__init__(failure_rate=0.0)
        self.charges: list[tuple[str, str, int]] = []
        self.offline = False

    def create_and_attempt(self, *, idempotency_key, amount_paise, txn_id, notes):
        self.charges.append((txn_id, idempotency_key, amount_paise))
        if self.offline:
            raise GatewayError("offline")
        return super().create_and_attempt(idempotency_key=idempotency_key,
                                          amount_paise=amount_paise, txn_id=txn_id, notes=notes)


class Shop:
    def __init__(self, ai=None, start: date = date(2026, 12, 31)) -> None:
        self.gateway = RecordingGateway()
        self.tools = RecoveryTools(gateway=self.gateway, ai=ai)
        self.session = create_demo_session("test", start)
        start_recovery(self.session, self.tools)
        self._ids = count()

    def case(self, name: str):
        return self.session.case(f"pay_{name}")

    def reply(self, name: str, text: str, message_id: str | None = None) -> bool:
        return handle_reply(self.session, f"pay_{name}",
                            message_id or f"message-{next(self._ids)}", text, self.tools)

    def next_days(self, number: int = 1) -> None:
        for _ in range(number):
            go_to_next_day(self.session, self.tools)

    def charges_for(self, name: str) -> list[tuple[str, str, int]]:
        return [c for c in self.gateway.charges if c[0] == f"pay_{name}"]

    def sent_to(self, name: str) -> list[str]:
        return [m.text for m in self.session.messages_for(f"pay_{name}") if m.sender == "winback"]
