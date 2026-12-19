"""Deterministic debt settlement (D23-T2).

This module is the **pure** part of the settlement predicate: no clock, no randomness, no I/O and
no model. The writer evaluates the same rule inside the payment transaction (``T11_settle_debt``),
and the measurement instrument replays it from the recorded decisions, so the three cannot drift
apart in the *meaning* of "the debt is settled".

Two questions, both decidable from the committed graph:

* **Who receives a ``GIVE``?** The action contract has no recipient field (D23-T1 forbids a new
  one), so the recipient is resolved from co-location. A debt creditor among the co-located agents
  wins; otherwise the single other co-located agent is the recipient. Any other situation is
  ambiguous and returns ``None`` — the turn is rejected rather than guessing.
* **How much did a handed-over item pay?** Only a money item (``kind == MONEY_ITEM_KIND``) pays;
  ``min(amount, item.value)`` is subtracted from the fact and from the item's own value in the same
  commit, so a returned coin cannot pay the same debt twice. The linked task closes when the amount
  reaches zero. A coin worth more than the remaining debt settles it; no negative amount is ever
  written.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

__all__ = [
    "Debt",
    "MONEY_ITEM_KIND",
    "Payment",
    "SETTLEABLE_TASK_STATUSES",
    "payment_for",
    "resolve_give_recipient",
    "settle",
]

# The existing ``Item.kind`` value that denotes money (D23-T1: no new item type). A weapon given
# to a creditor moves ownership but does not pay a debt; only a coin does.
MONEY_ITEM_KIND = "treasure"

# Task states a *satisfied* debt may close. Terminal states are never resurrected; ``blocked`` is
# non-terminal and is included so a paid debt cannot leave a blocked task open forever. T11's
# Cypher carries the same literal (pinned by tests/unit/test_d23_settlement.py).
SETTLEABLE_TASK_STATUSES = frozenset({"open", "in_progress", "blocked"})


@dataclass(frozen=True)
class Debt:
    """One active debt fact, optionally linked to the task that depends on it."""

    fact_key: str
    debtor: str
    creditor: str
    amount: int
    task_key: str | None = None


@dataclass(frozen=True)
class Payment:
    """The deterministic result of handing ``value`` over against ``debt``."""

    debt: Debt
    paid: int
    amount_after: int

    @property
    def closed(self) -> bool:
        return self.amount_after == 0


def settle(amount: int, value: int) -> tuple[int, int]:
    """``(paid, amount_after)`` for a payment of ``value`` against ``amount``.

    Clamped at both ends: a payment never exceeds the debt and never makes it negative, and a
    non-positive value pays nothing. Deterministic, total over non-negative integers.
    """
    if amount < 0:
        raise ValueError("debt amount must be non-negative")
    if value < 0:
        raise ValueError("payment value must be non-negative")
    paid = min(amount, value)
    return paid, amount - paid


def resolve_give_recipient(
    actor: str, co_located: Iterable[str], debt_creditors: Iterable[str]
) -> str | None:
    """Resolve ``GIVE``'s implicit recipient (the action carries only the item).

    ``debt_creditors`` are the co-located agents to whom ``actor`` has an active, unpaid debt.
    A creditor wins when there is exactly one; otherwise a single other co-located agent is
    unambiguous. Zero or several candidates return ``None`` — the caller rejects instead of
    inventing a recipient.
    """
    candidates = sorted({agent for agent in co_located if agent and agent != actor})
    preferred = sorted(set(candidates) & {agent for agent in debt_creditors if agent})
    if len(preferred) == 1:
        return preferred[0]
    if len(candidates) == 1:
        return candidates[0]
    return None


def payment_for(debts: Iterable[Debt], *, debtor: str, creditor: str, value: int) -> Payment | None:
    """The payment a hand-over from ``debtor`` to ``creditor`` makes, or ``None``.

    Only an active, unpaid debt between the two agents can be settled. When several match (the
    contract forbids a second debt, but the function stays total and ordered) the lowest
    ``fact_key`` is the one paid, so the result never depends on iteration order.
    """
    matching = sorted(
        (
            debt
            for debt in debts
            if debt.debtor == debtor and debt.creditor == creditor and debt.amount > 0
        ),
        key=lambda debt: debt.fact_key,
    )
    if not matching:
        return None
    debt = matching[0]
    paid, after = settle(debt.amount, value)
    if paid == 0:
        return None
    return Payment(debt=debt, paid=paid, amount_after=after)
