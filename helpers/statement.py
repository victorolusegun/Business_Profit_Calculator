from dataclasses import dataclass, field
import pdfplumber
from helpers.checks import balance_breaks  # noqa: F401  (re-exported)
from helpers.models import Transaction, TerminalSummary
from parsers import REGISTRY


class UnknownProviderError(ValueError):
    pass


@dataclass
class Statement:
    provider: str
    account_name: str | None
    transactions: list[Transaction]
    warnings: list[str] = field(default_factory=list)
    summary: TerminalSummary | None = None   # only for totals-only providers (Moniepoint)


def parse_statement(path, provider: str | None = None) -> list[Transaction]:
    return parse_statement_full(path, provider).transactions


def parse_statement_full(path, provider: str | None = None) -> Statement:
    """Parse a statement PDF. path may be a file path or a file-like object.
    provider: optional explicit name; otherwise auto-detected from the first page."""
    with pdfplumber.open(path) as pdf:
        text = (pdf.pages[0].extract_text() or "") if pdf.pages else ""
        if provider:
            cls = next((p for p in REGISTRY if p.name == provider.lower()), None)
        else:
            cls = next((p for p in REGISTRY if p.detect(text)), None)
        if cls is None:
            raise UnknownProviderError(
                "Couldn't recognise this statement. Supported: " + ", ".join(p.name for p in REGISTRY))
        parser = cls()
        txns = parser.parse_pdf(pdf)
        summary = parser.parse_summary(pdf)
    # Statements may list newest-first. Reverse first, then stable-sort, so rows that
    # share a timestamp (e.g. a debit and its refund) keep their true order.
    if txns and txns[0].timestamp > txns[-1].timestamp:
        txns.reverse()
    txns = sorted(txns, key=lambda t: t.timestamp)
    return Statement(cls.name, cls.account_name(text), txns, parser.verify(txns, text), summary)
