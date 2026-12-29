"""Run Pi PCB from this folder without installing it, with any Python 3.9 or later.

    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/run.py review board.kicad_pcb
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/run.py mcp

KiCad's own Python works; it ignores PYTHONPATH, which is why this file adds the folder itself.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from pi_pcb.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
