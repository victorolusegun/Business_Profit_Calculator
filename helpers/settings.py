from pathlib import Path

OWN_NAMES_FILE = Path(__file__).resolve().parent.parent / "own_names.txt"


def load_own_names() -> list[str]:
    """Names (one per line) that identify the owner's own accounts. Edit own_names.txt."""
    if not OWN_NAMES_FILE.exists():
        return []
    return [l.strip() for l in OWN_NAMES_FILE.read_text().splitlines()
            if l.strip() and not l.startswith("#")]
