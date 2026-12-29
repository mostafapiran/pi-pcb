"""Write the example boards and their reports again (after the checks change).

    "C:/Program Files/KiCad/10.0/bin/python.exe" examples/make_examples.py

The boards are drawn by tests/helpers.py, so every number in the reports can be checked by hand.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests"))

from helpers import supply_board, voltage_board  # noqa: E402  (also puts src on the path)
from pi_pcb import engine, kicad_file, report, rules_export, session  # noqa: E402

EXAMPLES = {
    "supply": (supply_board, {"fab": "jlcpcb-2layer", "nets": {"+5V": {"current": 1.6, "voltage": 5}}},
               "A 5 V rail for 1.6 A with a 0.3 mm neck and a single via."),
    "voltage": (voltage_board, {"fab": "jlcpcb-2layer", "nets": {"AC_L": {"voltage": 230, "mains": True}, "AC_N": {"voltage": 230, "mains": True}},
                                "waivers": [{"check": "ASM-02", "reason": "Hand-assembled prototype", "approved_by": "example"}]},
                "60 V and mains next to their neighbours, and a USB pair whose halves differ by 6 mm."),
}


def main():
    for name, (build, profile, about) in EXAMPLES.items():
        folder = HERE / name
        path = build().write(folder, "demo")
        (folder / "pi-pcb.json").write_text(json.dumps({"schema": "pi-pcb/profile/1", "note": about, **profile}, indent=2) + "\n", encoding="utf-8")
        board = kicad_file.load_board(path)
        review = engine.run(board, session.load_profile(board))
        (folder / "review.json").write_text(report.to_json(review, with_metrics=False) + "\n", encoding="utf-8")
        for language in ("en", "fa"):
            (folder / f"report.{language}.md").write_text(report.to_markdown(review, language), encoding="utf-8")
        rules = rules_export.custom_rules(board, review.profile)
        if rules:
            (folder / "demo.kicad_dru").write_text(rules, encoding="utf-8")
        print(f"{folder}: {review.verdict}, {review.counts()}")


if __name__ == "__main__":
    main()
