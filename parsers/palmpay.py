import re
from datetime import datetime
from helpers.models import Transaction, WITHDRAWAL, TRANSFER, AIRTIME, OTHERS
from parsers.base import StatementParser, group_by_columns, is_number, to_float

_ROW_START = re.compile(r"^\d{4}/\d{2}$")          # '2026/10' (date wrapped across lines)
_DAY_SUMMARY = re.compile(r"^\d{4}/\d{2}/\d{2}$")  # '2026/10/03 In:NGN ...' lines
_HEADERS = ["Date", "Transaction", "Reference", "Amount", "Balance"]
_DEFAULT_BOUNDS = [0, 90, 280, 450, 495]           # measured on the Oct 2026 layout

_SUFFIX_KIND = {"12201": WITHDRAWAL, "16101": AIRTIME, "04101": TRANSFER}


def classify(reference: str) -> str:
    return _SUFFIX_KIND.get(reference[-5:], OTHERS)


class PalmPayParser(StatementParser):
    name = "palmpay"

    @classmethod
    def detect(cls, text):
        return "palmpay" in text.lower()

    @classmethod
    def account_name(cls, text):
        m = re.search(r"Account Name:\s*(.+?)\s+Account Number", text)
        return m.group(1).strip() if m else None

    def _bounds(self, page):
        found = {}
        for w in page.extract_words():
            for h in _HEADERS:
                if w["text"] == h and h not in found and w["top"] < 200:
                    found[h] = w["x0"]
        return [found[h] for h in _HEADERS] if len(found) == len(_HEADERS) else _DEFAULT_BOUNDS

    def parse_pdf(self, pdf):
        out, bounds, prev_cols = [], _DEFAULT_BOUNDS, None
        for page in pdf.pages:
            bounds = self._bounds(page)
            words = sorted(page.extract_words(), key=lambda w: (round(w["top"]), w["x0"]))
            starts = [i for i, w in enumerate(words) if w["x0"] < bounds[1]
                      and (_ROW_START.match(w["text"]) or _DAY_SUMMARY.match(w["text"]))]
            # A row can be split by a page break: its trailing 'mm:ss' lands at the top
            # of the next page, before the first row start. Re-attach it.
            if prev_cols is not None:
                orphan = [w["text"] for w in words[: starts[0] if starts else len(words)]
                          if w["x0"] < bounds[1] and re.fullmatch(r"\d{2}:\d{2}", w["text"])]
                if orphan:
                    prev_cols[0] += " " + orphan[0]
            if prev_cols is not None:
                self._emit(prev_cols, out)
                prev_cols = None
            for k, (a, b) in enumerate(zip(starts, starts[1:] + [len(words)])):
                if _DAY_SUMMARY.match(words[a]["text"]):
                    continue
                cols = group_by_columns(words[a:b], bounds)
                if k == len(starts) - 1:
                    prev_cols = cols   # hold: may be completed by the next page
                else:
                    self._emit(cols, out)
        if prev_cols is not None:
            self._emit(prev_cols, out)
        return out

    def _emit(self, cols, out):
        tx = self._row(cols)
        if tx:
            out.append(tx)

    def _row(self, cols):
        date_col, desc, ref, amount, balance = (c.strip() for c in cols)
        # date_col looks like '2026/10 /03 07: 59:34' once re-joined by position
        m = re.search(r"(\d{4})/(\d{2})\s*/(\d{2})\s+(\d{2}):\s*(\d{2}):(\d{2})", date_col)
        if not (m and ref and is_number(amount.split()[0] if amount else "")
                and is_number(balance.split()[0] if balance else "")):
            return None
        ts = datetime(*map(int, m.groups()))
        ref = ref.replace(" ", "")
        amt = to_float(amount.split()[0])
        return Transaction(
            provider=self.name, timestamp=ts, reference=ref, description=desc,
            amount=abs(amt), direction="credit" if amt >= 0 else "debit",
            balance=to_float(balance.split()[0]), kind=classify(ref),
        )
