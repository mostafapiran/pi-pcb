"""Print what CHANGELOG.md says about a version, for the text of its release: tools/release_notes.py v0.2.0"""
import re
import sys
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"


def notes(version, text):
    """The section "## <version> ..." without its heading."""
    found = re.search(rf"^## {re.escape(version)}\b[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not found or not found.group(1).strip():
        raise SystemExit(f"CHANGELOG.md has no section for {version}")
    return found.group(1).strip()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(notes(sys.argv[1].lstrip("v"), CHANGELOG.read_text(encoding="utf-8")))
