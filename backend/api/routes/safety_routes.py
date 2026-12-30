"""The safety rules in plain words, and how often each one has stepped in."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Request, Response

from backend.api.dashboard_view import blocks_by_rule
from backend.api.visitor_session import visitor_session
from backend.guardrails.limits import Limits
from backend.guardrails.rule_descriptions import describe_rules

router = APIRouter(prefix="/api/safety-rules", tags=["safety"])


@router.get("")
def safety_rules(request: Request, response: Response) -> dict:
    with visitor_session(request, response) as session:
        blocks = blocks_by_rule(session)
    return {"rules": [{**asdict(rule), "times_used": blocks.get(rule.code, 0)}
                      for rule in describe_rules(Limits())]}
