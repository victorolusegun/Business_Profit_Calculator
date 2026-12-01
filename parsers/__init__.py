from parsers.base import StatementParser
from parsers.palmpay import PalmPayParser
from parsers.opay import OPayParser
from parsers.moniepoint import MoniepointParser

# To add a provider: subclass StatementParser, implement detect() + parse_pdf(), add here.
REGISTRY: list[type[StatementParser]] = [PalmPayParser, OPayParser, MoniepointParser]
