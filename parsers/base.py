import re
from abc import ABC, abstractmethod
from typing import ClassVar
import pdfplumber
from helpers.models import Transaction

_NUM = re.compile(r"^-?[\d,]+(\.\d+)?$")


def to_float(text: str) -> float:
    """'4,075.00' -> 4075.0 ; '-1000.0' -> -1000.0"""
    return float(text.replace(",", "").replace("₦", ""))


def is_number(text: str) -> bool:
    return bool(_NUM.match(text))


def group_by_columns(words, bounds):
    """Split words into columns by x0. bounds = left edges, ascending; col i is
    [bounds[i], bounds[i+1]). Within a column words are in reading order."""
    cols = [[] for _ in bounds]
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        idx = max((i for i, b in enumerate(bounds) if w["x0"] >= b - 2), default=0)
        cols[idx].append(w["text"])
    return [" ".join(c) for c in cols]


class StatementParser(ABC):
    name: ClassVar[str]

    @classmethod
    @abstractmethod
    def detect(cls, first_page_text: str) -> bool: ...

    @classmethod
    def account_name(cls, first_page_text: str) -> str | None:
        return None

    def verify(self, txns: list[Transaction], first_page_text: str) -> list[str]:
        """Return human-readable warnings if the parse looks incomplete. txns is oldest-first."""
        return []

    def parse_summary(self, pdf):
        """Totals-only providers override this (see MoniepointParser)."""
        return None

    @abstractmethod
    def parse_pdf(self, pdf: "pdfplumber.PDF") -> list[Transaction]: ...
