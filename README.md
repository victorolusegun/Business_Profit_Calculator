# POS Profit Calculator
Run from the project root: `pip install -r requirements.txt && streamlit run app.py`
Tests: `python -m pytest tests` (sample PDFs go in tests/fixtures/)

Layout
- app.py                 Streamlit UI
- parsers/               one class per provider (PalmPay [2 layouts, tried in turn], OPay, Moniepoint [totals only]); register new ones in parsers/__init__.py
- helpers/models.py      Transaction dataclass (what every parser must produce)
- helpers/fees.py        all fee rules
- helpers/filters.py     removes transfers to/from the owner's own accounts (names in own_names.txt)
- helpers/checks.py      balance_breaks() reconciliation check
- helpers/settings.py    loads own_names.txt
- helpers/statement.py   parse_statement_full(): picks the parser, returns sorted transactions
- helpers/service.py     DataFrame for the UI + totals
Dependency direction: app -> helpers.statement -> parsers -> helpers.models (parsers never import statement.py).
