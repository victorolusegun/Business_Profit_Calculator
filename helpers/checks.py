from helpers.models import Transaction


def balance_breaks(txns: list[Transaction]) -> list[tuple[Transaction, Transaction]]:
    """Consecutive (oldest-first) pairs whose balances don't reconcile. Only meaningful
    for statements that list every movement (PalmPay), not credits-only ones (OPay)."""
    return [(a, b) for a, b in zip(txns, txns[1:])
            if abs(a.balance + b.signed_amount - b.balance) > 0.01]
