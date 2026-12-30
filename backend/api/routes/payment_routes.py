"""One payment: its details, the customer's replies, and the owner's decision."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, StringConstraints

from backend.api.app_services import recovery_tools
from backend.api.dashboard_view import payment_detail
from backend.api.visitor_session import visitor_session
from backend.live_recovery.customer_payment import pay_through_link
from backend.live_recovery.owner_decisions import OwnerChoice, apply_owner_choice
from backend.live_recovery.reply_handler import handle_reply

router = APIRouter(prefix="/api/payments", tags=["payments"])


class CustomerReply(BaseModel):
    message_id: Annotated[str, StringConstraints(min_length=8, max_length=64)]
    """Made by the browser once per message, so a repeated send is ignored."""
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class OwnerDecision(BaseModel):
    choice: OwnerChoice


@router.get("/{payment_id}")
def detail(payment_id: str, request: Request, response: Response) -> dict:
    with visitor_session(request, response) as session:
        return payment_detail(session, payment_id)


@router.post("/{payment_id}/replies")
def reply(payment_id: str, body: CustomerReply, request: Request,
          response: Response) -> dict:
    with visitor_session(request, response) as session:
        handle_reply(session, payment_id, body.message_id, body.text, recovery_tools())
        return payment_detail(session, payment_id)


@router.post("/{payment_id}/pay")
def pay(payment_id: str, request: Request, response: Response) -> dict:
    with visitor_session(request, response) as session:
        pay_through_link(session, payment_id, recovery_tools())
        return payment_detail(session, payment_id)


@router.post("/{payment_id}/owner-decision")
def owner_decision(payment_id: str, body: OwnerDecision, request: Request,
                   response: Response) -> dict:
    with visitor_session(request, response) as session:
        apply_owner_choice(session, payment_id, body.choice, recovery_tools())
        return payment_detail(session, payment_id)
