import re
from helpers.models import Transaction, TRANSFER

# Text before the recipient's name, per provider description style.
_PREFIX = re.compile(r"^(send\s*-|transfer to)\s*", re.I)


def _tokens(name: str) -> frozenset[str]:
    return frozenset(re.sub(r"[^A-Z ]", " ", name.upper()).split())


def recipient(tx: Transaction) -> str | None:
    if tx.kind != TRANSFER or tx.direction != "debit":
        return None
    m = _PREFIX.match(tx.description)
    return re.split(r"\s*\|", tx.description[m.end():])[0].strip() if m else None


def is_self_transfer(tx: Transaction, own_names: list[str]) -> bool:
    """True if this is a transfer to one of the account owner's own names.
    Compared as sets of words, so 'JOHN DOE' matches 'DOE JOHN'."""
    r = recipient(tx)
    return bool(r) and _tokens(r) in {_tokens(n) for n in own_names if n}


def split_self_transfers(txns, own_names):
    kept, removed = [], []
    for t in txns:
        (removed if is_self_transfer(t, own_names) else kept).append(t)
    return kept, removed
