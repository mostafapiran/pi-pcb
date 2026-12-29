"""Action "Pi PCB markers": review the board open in KiCad and add the findings to the design rules checker."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pi_pcb.plugin_entry import markers  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(markers())
