import re
from helpers.models import TerminalSummary
from parsers.base import StatementParser, to_float

_N = r"([\d,]+\.\d{2})"
_TOTAL = re.compile(rf"^Total\s+{_N}\s+{_N}\s+{_N}\s+(\d+)\s+{_N}\s+{_N}\s+{_N}\s+(\d+)\s*$", re.M)


class MoniepointParser(StatementParser):
    """Moniepoint's 'Business Owner Terminal Transactions' report is a TOTALS table
    (one row per terminal). It has no per-transaction rows, so parse_pdf() is empty
    and the data comes from parse_summary()."""
    name = "moniepoint"

    @classmethod
    def detect(cls, text):
        return "moniepoint" in text.lower() or "business owner terminal transactions" in text.lower()

    def parse_pdf(self, pdf):
        return []

    def parse_summary(self, pdf):
        found = None
        for page in pdf.pages:
            for m in _TOTAL.finditer(page.extract_text() or ""):
                found = m
        if not found:
            return None
        g = found.groups()
        return TerminalSummary(to_float(g[0]), to_float(g[1]), to_float(g[2]), int(g[3]),
                               to_float(g[4]), to_float(g[5]), to_float(g[6]), int(g[7]))
