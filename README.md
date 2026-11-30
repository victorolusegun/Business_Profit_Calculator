# POS Profit Calculator
Run from the project root: `pip install -r requirements.txt && streamlit run app.py`
Tests: `python -m pytest tests` (sample PDFs go in tests/fixtures/)

Layout
- app.py                 Streamlit UI
- parsers/               one class per provider (PalmPay, OPay); register new ones in parsers/__init__.py
- helpers/models.py      Transaction dataclass (what every parser must produce)
- helpers/fees.py        all fee rules
- helpers/filters.py     self-transfer removal
- helpers/statement.py   parse_statement_full(): picks the parser, returns sorted transactions
- helpers/service.py     DataFrame for the UI + totals
Dependency direction: app -> helpers.statement -> parsers -> helpers.models (parsers never import statement.py).
