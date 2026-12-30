"""A very simple pretend bank for the live demo.

It approves a charge from a given day on, for example once the salary has
arrived. The recovery code never sees that day; it has to find out by asking
the customer or by trying. The 400-payment comparison does not use this. It
uses the frozen simulator.
"""

from __future__ import annotations

from collections.abc import Callable

from simulation.simulator import AttemptContext, Outcome


def demo_bank_for(works_from_day: int | None) -> Callable[[AttemptContext], Outcome]:
    def decide(attempt: AttemptContext) -> Outcome:
        approved = (works_from_day is not None
                    and attempt.days_since_failure >= works_from_day)
        return Outcome(success=approved, probability=1.0 if approved else 0.0, draw=0.0,
                       explanation="demo bank")

    return decide
