"""Glue between parsing, fees and the UI. No Streamlit imports, so it's testable."""
import pandas as pd
from helpers.fees import agent_charge, service_charge
from helpers.models import Transaction

COLUMNS = ["Charged", "Date", "Time", "Type", "Description", "Direction",
           "Amount", "Balance", "Reference ID"]


def to_frame(txns: list[Transaction]) -> pd.DataFrame:
    return pd.DataFrame({
        "Charged": True,
        "Date": [t.timestamp.date() for t in txns],
        "Time": [t.timestamp.time() for t in txns],
        "Type": [t.kind for t in txns],
        "Description": [t.description for t in txns],
        "Direction": [t.direction for t in txns],
        "Amount": [t.amount for t in txns],
        "Balance": [t.balance for t in txns],
        "Reference ID": [t.reference for t in txns],
    }, columns=COLUMNS)


def summarise(df: pd.DataFrame):
    """Returns (agent_total, operator_total, net, per-type breakdown).
    Rows with Charged == False (uncharged to the customer) are dropped first,
    matching the old 'uncharged transactions' step."""
    d = df[df["Charged"]].copy()
    d["Agent fee"] = [agent_charge(k, a) for k, a in zip(d["Type"], d["Amount"])]
    d["Operator fee"] = [service_charge(k, a) for k, a in zip(d["Type"], d["Amount"])]
    by_type = d.groupby("Type").agg(Count=("Amount", "size"), Agent=("Agent fee", "sum"),
                                    Operator=("Operator fee", "sum"))
    by_type["Net"] = by_type["Agent"] - by_type["Operator"]
    a, o = d["Agent fee"].sum(), d["Operator fee"].sum()
    return a, o, a - o, by_type
