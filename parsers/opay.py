import re
from datetime import datetime
from helpers.models import Transaction, WITHDRAWAL, TRANSFER, AIRTIME, OTHERS, IGNORED
from parsers.base import StatementParser, group_by_columns, is_number, to_float

_HEADER_WORDS = ["Trans.", "Value", "Description", "Debit(₦)", "Credit(₦)",
                 "Balance", "Channel", "Transaction"]
_BAL = re.compile(r"^[\d,]+\.\d{2}$")
_ROW_HALF_HEIGHT = 22  # pt; max distance a word can sit from its row's balance cell

# ---- PROVISIONAL classification (edit this one function as you learn more) -------
def classify(direction: str, description: str, channel: str) -> str:
    d = description.lower()
    if direction == "debit":
        if any(k in d for k in ("airtime", "data", "electric", "bill")):
            return AIRTIME
        return TRANSFER if "transfer to" in d else OTHERS
    # credits: money received. Through the POS terminal = a customer cash-out.
    if channel.strip().lower() == "pos" and d.startswith("transfer from"):
        return WITHDRAWAL
    return IGNORED   # e.g. 'Mobile' app transfers: not POS business


class OPayParser(StatementParser):
    name = "opay"

    @classmethod
    def detect(cls, text):
        t = text.lower()
        return "opay" in t or "account statement" in t and "wallet account" in t

    @classmethod
    def account_name(cls, text):
        m = re.search(r"Account Name\s+Account Number\s*\n(.+?)\s+\d{8,}", text)
        return m.group(1).strip() if m else None

    def verify(self, txns, first_page_text):
        m = re.search(r"Credit Count\s+(\d+)\s+Total Credit\s+₦?\s*([\d,]+\.\d{2})", first_page_text)
        if not m:
            return []
        count, total = int(m.group(1)), to_float(m.group(2))
        credits = [t for t in txns if t.direction == "credit"]
        got = sum(t.amount for t in credits)
        if len(credits) != count or abs(got - total) > 0.01:
            return [f"The statement says {count} credits totalling ₦{total:,.2f}, but {len(credits)} "
                    f"(₦{got:,.2f}) were read. Some rows may be missing."]
        return []

    def _bounds(self, page, prev):
        xs = {}
        for w in page.extract_words():
            if w["text"] in _HEADER_WORDS and w["text"] not in xs:
                xs[w["text"]] = (w["x0"], w["top"])
        if len(xs) < len(_HEADER_WORDS):
            return prev, 0.0
        return [xs[h][0] for h in _HEADER_WORDS], max(t for _, t in xs.values())

    def parse_pdf(self, pdf):
        out, bounds = [], None
        for page in pdf.pages:
            bounds, header_top = self._bounds(page, bounds)
            if bounds is None:
                continue
            words = [w for w in page.extract_words() if w["top"] > header_top + 2]
            anchors = [w for w in words if w["x0"] >= bounds[5] - 2 and w["x0"] < bounds[6] - 2
                       and _BAL.match(w["text"])]
            groups = {id(a): [] for a in anchors}
            for w in words:
                cy = (w["top"] + w["bottom"]) / 2
                best = min(anchors, key=lambda a: abs((a["top"] + a["bottom"]) / 2 - cy), default=None)
                if best and abs((best["top"] + best["bottom"]) / 2 - cy) <= _ROW_HALF_HEIGHT:
                    groups[id(best)].append(w)
            for a in anchors:
                tx = self._row(group_by_columns(groups[id(a)], bounds))
                if tx:
                    out.append(tx)
        return out

    def _row(self, cols):
        when, _value_date, desc, debit, credit, balance, channel, ref = (c.strip() for c in cols)
        try:
            ts = datetime.strptime(when, "%d %b %Y %H:%M:%S")
        except ValueError:
            return None
        if is_number(credit.replace(",", "")) and not is_number(debit.replace(",", "")):
            direction, amt = "credit", to_float(credit)
        elif is_number(debit.replace(",", "")):
            direction, amt = "debit", to_float(debit)
        else:
            return None
        return Transaction(
            provider=self.name, timestamp=ts, reference=ref.replace(" ", ""),
            description=" ".join(desc.split()), amount=amt, direction=direction,
            balance=to_float(balance), kind=classify(direction, desc, channel), channel=channel.strip(),
        )
