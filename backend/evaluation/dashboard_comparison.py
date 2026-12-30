"""WinBack against simple retrying, for the dashboard's results page.

The same engine and the same 400 made-up payments as the harness. It always
uses the scripted model, so opening the page never costs an AI call and the
numbers are the same for everyone.
"""

from __future__ import annotations

from functools import lru_cache

from backend.campaign.campaign_runner import Campaign
from backend.data.batch_generator import generate
from backend.evaluation.strategy_scoring import score
from backend.guardrails.policy_engine import PolicyEngine
from backend.llm.scripted_client import ScriptedClient
from backend.payments.gateways.fake_gateway import FakeGateway
from backend.payments.payment_executor import Executor
from backend.strategies.fixed_schedule import FixedSchedule
from backend.strategies.retry_thrice import RetryThriceImmediate
from backend.strategies.winback_agent import WinbackAgent


@lru_cache(maxsize=1)
def compare_strategies() -> dict:
    customer_list, payments = generate()
    customers = {customer.id: customer for customer in customer_list}
    contenders = [
        ("Try 3 times right away", RetryThriceImmediate()),
        ("Try on day 1, 3 and 5", FixedSchedule()),
        ("WinBack", WinbackAgent(client=ScriptedClient())),
    ]

    rows = []
    for label, strategy in contenders:
        campaign = Campaign(strategy=strategy, payments=payments, customers=customers,
                            policy=PolicyEngine(), executor=Executor(gateway=FakeGateway()))
        result = score(strategy.name, payments, campaign.run())
        rows.append({
            "name": label,
            "is_winback": strategy.name == WinbackAgent.name,
            "recovered_payments": result.recovered_count,
            "recovered_rupees": round(result.recovered_paise / 100),
            "charges_tried": result.charge_attempts,
            "charges_that_could_never_work": result.impossible_charges,
            "messages_sent": result.contacts,
        })
    return {
        "total_payments": len(payments),
        "total_rupees": round(sum(p.amount_paise for p in payments) / 100),
        "strategies": rows,
    }
