import pytest
from pathlib import Path
from helpers.checks import balance_breaks
from helpers.statement import parse_statement, parse_statement_full, UnknownProviderError
from helpers.fees import agent_charge, service_charge

FIX = Path(__file__).parent / "fixtures"
PALM = FIX / "Monthly_Palmpay_0.pdf"
OPAY = FIX / "Daily_Opay_0.pdf"
OLD_PALM = FIX / "Daily_Palmpay_0.pdf"
OPAY_MULTI = FIX / "Monthly_Opay_0.pdf"
MONIE = FIX / "Daily_Moniepoint_0.pdf"
pytestmark = pytest.mark.skipif(not (PALM.exists() and OPAY.exists()), reason="put sample PDFs in tests/fixtures/")


def test_palmpay_reconciles():
    t = parse_statement(PALM)
    assert len(t) == 1272
    assert balance_breaks(t) == []   # every balance follows from the previous row


def test_opay_single_row():
    (t,) = parse_statement(OPAY)
    assert (t.amount, t.direction, t.balance) == (4075.0, "credit", 6164.5)
    assert t.reference == "260823010201136471601011"


def test_forced_provider_and_unknown(tmp_path):
    assert parse_statement(PALM, provider="palmpay")
    with pytest.raises(UnknownProviderError):
        parse_statement(PALM, provider="nope")


def test_fee_rounding_half_up():
    assert agent_charge("Withdrawal", 12500) == 300   # was 200 with banker's rounding
    assert agent_charge("Transfer", 25000) == 300
    assert agent_charge("Whatever", 100) == 50        # no UnboundLocalError
    assert service_charge("Withdrawal", 25000) == 100.0
    assert service_charge("Transfer", 10000) == 70.0


def test_self_transfers_removed():
    from helpers.filters import split_self_transfers
    s = parse_statement_full(PALM)
    kept, removed = split_self_transfers(s.transactions, [s.account_name])
    assert len(removed) == 73 and len(kept) == 1199
    assert all("PATIENCE" in t.description for t in removed)
    assert s.account_name == "PATIENCE OSHUWA OLUSEGUN"


def test_legacy_single_line_palmpay():
    s = parse_statement_full(OLD_PALM)
    assert len(s.transactions) == 84 and s.warnings == []


def test_opay_multipage_gets_every_credit():
    s = parse_statement_full(OPAY_MULTI)
    assert len(s.transactions) == 31
    assert round(sum(t.amount for t in s.transactions), 2) == 707805.00
    assert s.warnings == []   # header count/total reconcile


def test_opay_own_name_credits_removed():
    from helpers.filters import split_self_transfers
    s = parse_statement_full(OPAY_MULTI)
    own = [s.account_name, "PATIENCE OSHUWA OLUSEGUN"]
    kept, removed = split_self_transfers(s.transactions, own)
    assert len(removed) == 18 and len(kept) == 13


def test_moniepoint_summary():
    s = parse_statement_full(MONIE)
    assert s.transactions == [] and s.summary.payment_charge == 250.0
    assert (s.summary.payment_value, s.summary.payment_volume) == (118400.0, 5)
