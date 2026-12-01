"""Fee logic. Knows nothing about providers or PDFs: (kind, amount) in, naira out."""
from decimal import Decimal, ROUND_HALF_UP
from helpers.models import Transaction, WITHDRAWAL, TRANSFER, AIRTIME, IGNORED


def _round_half_up(x: float) -> int:
    # Python's round() is banker's rounding: round(2.5) == 2. We want 2.5 -> 3.
    return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def agent_charge(kind: str, amount: float) -> float:
    if kind == WITHDRAWAL:
        x = 5000
        if amount < x + 1000:
            return 100
        return _round_half_up(amount / x) * 100
    if kind == TRANSFER:
        x = 10000
        if amount <= x:
            return 100
        return _round_half_up(amount / x) * 100
    if kind in (AIRTIME, IGNORED):
        return 0
    return 50  # OTHERS and anything unrecognised


def service_charge(kind: str, amount: float) -> float:
    if kind == WITHDRAWAL:
        if amount >= 20000:
            return 100.0
        return round((round(amount, -2) * 0.5) / 100, 2)
    if kind == TRANSFER:
        cost = 20
        if amount >= 10000:
            cost += 50
        return float(cost)
    return 0.0


def charges(tx: Transaction) -> tuple[float, float]:
    return agent_charge(tx.kind, tx.amount), service_charge(tx.kind, tx.amount)
