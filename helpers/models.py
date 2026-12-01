from dataclasses import dataclass
from datetime import datetime

WITHDRAWAL, TRANSFER, AIRTIME, OTHERS = "Withdrawal", "Transfer", "Airtime", "Others"
IGNORED = "Ignored"   # not a POS customer transaction; carries no fees


@dataclass(frozen=True)
class Transaction:
    """Provider-agnostic row. Every parser must produce exactly this."""
    provider: str
    timestamp: datetime
    reference: str
    description: str
    amount: float          # always positive
    direction: str         # "credit" (money in) or "debit" (money out)
    balance: float         # balance after this transaction
    kind: str              # WITHDRAWAL / TRANSFER / AIRTIME / OTHERS / IGNORED
    channel: str = ""      # provider-specific (e.g. OPay "POS" / "Mobile"); may be empty

    @property
    def signed_amount(self) -> float:
        return self.amount if self.direction == "credit" else -self.amount


@dataclass(frozen=True)
class TerminalSummary:
    """Totals-only report (Moniepoint). No per-transaction rows exist in these."""
    payment_value: float
    payment_charge: float       # operator's fee on customer payments
    net_payment_value: float
    payment_volume: int
    transfer_value: float
    transfer_charge: float      # fee for moving money out of the terminal wallet
    transfer_value_incl_fees: float
    transfer_volume: int
