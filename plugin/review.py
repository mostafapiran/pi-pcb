"""Toolbar action "Pi PCB review": review the board open in KiCad and show the page in the browser.

KiCad runs this file with the Python environment it made for the plugin (see requirements.txt).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pi_pcb.plugin_entry import review  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(review())
