import re
from helpers.models import Transaction

# Matches the start of descriptions that name a counterparty:
#   PalmPay  'Send - NAME'      OPay  'Transfer to NAME | ...'  /  'Transfer from NAME | ...'
_PREFIX = re.compile(r"^(send\s*-|transfer to|transfer from)\s*", re.I)


def _tokens(name: str) -> frozenset[str]:
    return frozenset(re.sub(r"[^A-Z ]", " ", name.upper()).split())


def counterparty(tx: Transaction) -> str | None:
    m = _PREFIX.match(tx.description)
    if not m:
        return None
    return re.split(r"\s*\|", tx.description[m.end():])[0].strip() or None


def _same_party(name: str, own: str) -> bool:
    a, b = _tokens(name), _tokens(own)
    if not a or not b:
        return False
    # equal word sets ('JOHN DOE' == 'DOE JOHN'), or a longer legal name that contains
    # a >=3-word own name ('PATTLE BUSINESS VENTURE - Legendary Ventures').
    return a == b or (len(b) >= 3 and b <= a)


def is_self_transfer(tx: Transaction, own_names: list[str]) -> bool:
    """True if the other side of this transfer is the account owner (or another of
    their own accounts): money moving between her own pockets, not a customer."""
    who = counterparty(tx)
    return bool(who) and any(_same_party(who, n) for n in own_names if n)


def split_self_transfers(txns, own_names):
    kept, removed = [], []
    for t in txns:
        (removed if is_self_transfer(t, own_names) else kept).append(t)
    return kept, removed
