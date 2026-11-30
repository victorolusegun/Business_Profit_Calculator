from dataclasses import dataclass
import pdfplumber
from helpers.models import Transaction
from parsers import REGISTRY


class UnknownProviderError(ValueError):
    pass


@dataclass
class Statement:
    provider: str
    account_name: str | None
    transactions: list[Transaction]


def parse_statement(path, provider: str | None = None) -> list[Transaction]:
    return parse_statement_full(path, provider).transactions


def parse_statement_full(path, provider: str | None = None) -> Statement:
    """Parse a statement PDF into provider-agnostic Transactions (oldest first).
    provider: optional explicit name ('palmpay', 'opay'); otherwise auto-detected."""
    with pdfplumber.open(path) as pdf:
        text = (pdf.pages[0].extract_text() or "") if pdf.pages else ""
        if provider:
            cls = next((p for p in REGISTRY if p.name == provider.lower()), None)
        else:
            cls = next((p for p in REGISTRY if p.detect(text)), None)
        if cls is None:
            raise UnknownProviderError(
                "Couldn't recognise this statement. Supported: " + ", ".join(p.name for p in REGISTRY))
        txns = cls().parse_pdf(pdf)
        owner = cls.account_name(text)
    # Statements may list newest-first. Reverse first, then stable-sort, so rows that
    # share a timestamp (e.g. a debit and its refund) keep their true order.
    if txns and txns[0].timestamp > txns[-1].timestamp:
        txns.reverse()
    return Statement(cls.name, owner, sorted(txns, key=lambda t: t.timestamp))


def balance_breaks(txns: list[Transaction]) -> list[tuple[Transaction, Transaction]]:
    """Pairs of consecutive transactions whose balances don't reconcile.
    A non-empty result means the parser missed or misread rows."""
    return [(a, b) for a, b in zip(txns, txns[1:])
            if abs(a.balance + b.signed_amount - b.balance) > 0.01]
