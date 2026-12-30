"""The helpers every recovery step needs, passed in so tests can swap them."""

from __future__ import annotations

from dataclasses import dataclass, field

from backend.guardrails.policy_engine import PolicyEngine
from backend.llm.client_interface import LLMClient
from backend.llm.scripted_client import ScriptedClient
from backend.payments.gateways.gateway_interface import Gateway
from backend.strategies.winback_agent import WinbackAgent


@dataclass
class RecoveryTools:
    gateway: Gateway
    ai: LLMClient | None = None
    """None means no AI key is set: keywords and templates are used instead."""

    policy: PolicyEngine = field(default_factory=PolicyEngine)
    strategy: WinbackAgent = field(init=False)

    def __post_init__(self) -> None:
        self.strategy = WinbackAgent(client=self.ai or ScriptedClient())
