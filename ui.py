import streamlit as st
from parsers import REGISTRY
from helpers.statement import parse_statement_full, balance_breaks, UnknownProviderError
from helpers.filters import split_self_transfers
from helpers.service import to_frame, summarise

st.set_page_config(page_title="POS Profit Calculator", page_icon=":money_with_wings:")
st.write("# Agent Profit Calc")


@st.cache_data(show_spinner="Reading statement...")
def load(file_bytes: bytes, provider: str | None):
    import io
    return parse_statement_full(io.BytesIO(file_bytes), provider)


with st.sidebar:
    st.header("Options")
    choice = st.selectbox("Statement provider", ["Auto-detect"] + [p.name for p in REGISTRY])
    extra = st.text_area("Other names of yours (one per line)",
                         help="Transfers to these names are treated as moving your own money, not customer transactions.")

upload = st.file_uploader("Upload your account statement (PDF only)", type="pdf")
if upload is None:
    st.info("Upload a statement to begin.")
    st.stop()

try:
    stmt = load(upload.getvalue(), None if choice == "Auto-detect" else choice)
except UnknownProviderError as e:
    st.error(str(e)); st.stop()
except Exception as e:  # corrupt / scanned / unexpected layout
    st.error(f"Couldn't read this PDF ({type(e).__name__}). Is it the original statement?"); st.stop()

if not stmt.transactions:
    st.warning("No transactions were found in this statement."); st.stop()

own = [stmt.account_name or ""] + [n.strip() for n in extra.splitlines() if n.strip()]
txns, self_tx = split_self_transfers(stmt.transactions, own)

st.caption(f"{stmt.provider.title()} statement for {stmt.account_name or 'unknown account'} "
           f"· {len(txns)} transactions")
if self_tx:
    st.caption(f"{len(self_tx)} transfer(s) to yourself (₦{sum(t.amount for t in self_tx):,.2f}) were left out.")
if balance_breaks(stmt.transactions):
    st.warning("Some balances don't add up, so a few rows may have been misread. "
               "Check the table before trusting the totals.")

st.write("### Uncharged transactions")
st.caption("Untick *Charged* for any transaction you didn't charge the customer for.")
edited = st.data_editor(
    to_frame(txns), hide_index=True, use_container_width=True,
    disabled=[c for c in to_frame(txns).columns if c != "Charged"],
    column_config={"Amount": st.column_config.NumberColumn(format="₦%.2f"),
                   "Balance": st.column_config.NumberColumn(format="₦%.2f")},
    key=f"editor-{upload.file_id}-{choice}-{len(extra)}")

agent, operator, net, by_type = summarise(edited)
st.write("### Calculations")
c1, c2, c3 = st.columns(3)
c1.metric("Agent fees", f"₦{agent:,.2f}")
c2.metric("Operator fees", f"₦{operator:,.2f}")
c3.metric("Net profit", f"₦{net:,.2f}")
st.dataframe(by_type, use_container_width=True)
