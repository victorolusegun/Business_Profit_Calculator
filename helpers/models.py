from dataclasses import dataclass
from datetime import datetime

WITHDRAWAL, TRANSFER, AIRTIME, OTHERS = "Withdrawal", "Transfer", "Airtime", "Others"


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
    kind: str              # one of WITHDRAWAL / TRANSFER / AIRTIME / OTHERS

    @property
    def signed_amount(self) -> float:
        return self.amount if self.direction == "credit" else -self.amount
