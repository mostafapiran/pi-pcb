"""Checks on boards with known faults, and on their corrected versions."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

from helpers import Folder, fabrication_board, supply_board, uid, voltage_board
from pi_pcb import engine, kicad_file, knowledge, rules_export, session
from pi_pcb import profile as profile_module


def review(board_text, profile=None, only=None, name="test"):
    with Folder() as folder:
        board = kicad_file.load_board(board_text.write(folder, name))
    return engine.run(board, profile or profile_module.Profile(), only)


def declared(**nets):
    return profile_module.from_dict({"schema": profile_module.SCHEMA, "nets": nets})


def found(result, check, variant=None):
    return [finding for finding in result.active if finding.check == check and (variant is None or finding.variant == variant)]


class SupplyCurrent(unittest.TestCase):
    """PWR-01 and PWR-02 see the narrowest copper between the source and the load."""

    def test_enough_copper(self):
        result = review(supply_board(), declared(**{"+5V": {"current": 0.8}}), ["PWR-01", "PWR-02"])
        self.assertEqual(result.active, [])

    def test_the_neck_limits_the_current(self):
        result = review(supply_board(), declared(**{"+5V": {"current": 1.2}}), ["PWR-01", "PWR-02"])
        narrow = found(result, "PWR-01", "narrow")
        self.assertEqual(len(narrow), 1)
        self.assertEqual(narrow[0].items, [uid("neck-0")])
        self.assertAlmostEqual(narrow[0].value, 0.3)
        self.assertAlmostEqual(narrow[0].limit, 0.381, places=3)
        self.assertEqual(found(result, "PWR-02"), [])        # two vias carry 3 A, one via 1.5 A

    def test_a_single_via_limits_the_current(self):
        result = review(supply_board(), declared(**{"+5V": {"current": 1.6}}), ["PWR-02"])
        vias = found(result, "PWR-02", "current")
        self.assertEqual([finding.items for finding in vias], [[uid("via-3")]])
        self.assertEqual(vias[0].limit, 2)

    def test_unknown_current_stays_open(self):
        result = review(supply_board(), None, ["PWR-01"])
        self.assertEqual([(finding.variant, finding.status) for finding in result.active], [("unknown", "open")])
        self.assertEqual(result.verdict, "open")


class Voltage(unittest.TestCase):
    def test_spacing_for_dc_and_mains(self):
        profile = declared(AC_L={"voltage": 230, "mains": True}, AC_N={"voltage": 230, "mains": True})
        result = review(voltage_board(), profile, ["PWR-04"])
        copper = {frozenset(finding.nets): finding for finding in found(result, "PWR-04", "copper")}
        self.assertAlmostEqual(copper[frozenset(("+60V", "GND"))].limit, 0.3)         # IPC-2221C B4, row 51-100 V
        self.assertAlmostEqual(copper[frozenset(("AC_L", "AC_N"))].limit, 1.6)        # 325 V peak, B4
        self.assertEqual(len(found(result, "PWR-04", "mains_known")), 1)
        self.assertEqual(result.verdict, "hold")

    def test_mains_without_a_voltage_is_a_safety_question(self):
        result = review(voltage_board(), None, ["PWR-04"])
        self.assertEqual([finding.severity for finding in found(result, "PWR-04", "mains")], ["safety"])


class Pairs(unittest.TestCase):
    def test_usb_skew(self):
        result = review(voltage_board(), None, ["SIG-01"])
        skew = found(result, "SIG-01")
        self.assertEqual(len(skew), 1)
        self.assertAlmostEqual(skew[0].value, 6.0, places=2)
        self.assertAlmostEqual(skew[0].limit, 3.81)


class Fabrication(unittest.TestCase):
    def test_track_width_and_edge(self):
        result = review(fabrication_board(), profile_module.Profile(fab="jlcpcb-2layer"), ["FAB-01", "FAB-06"])
        thin = found(result, "FAB-01")
        self.assertEqual(len(thin), 1)
        self.assertIn(uid("thin-0"), thin[0].items)
        self.assertNotIn(uid("sound-0"), thin[0].items)
        edge = found(result, "FAB-06")
        self.assertTrue(edge)
        self.assertAlmostEqual(min(finding.value for finding in edge), 0.1, places=2)

    def test_without_a_manufacturer_the_closest_is_used(self):
        result = review(fabrication_board(), None, ["FAB-01"])
        self.assertFalse(result.fab_declared)
        self.assertEqual(found(result, "FAB-01")[0].severity, "warning")        # an error only against a declared manufacturer

    def test_waiver_needs_a_reason_and_hides_the_finding(self):
        with self.assertRaises(profile_module.ProfileError):
            profile_module.from_dict({"waivers": [{"check": "FAB-01"}]})
        profile = profile_module.from_dict({"fab": "jlcpcb-2layer", "waivers": [{"check": "FAB-01", "reason": "Tested by the maker"}]})
        result = review(fabrication_board(), profile, ["FAB-01"])
        self.assertEqual(found(result, "FAB-01"), [])
        self.assertEqual(result.counts()["waived"], 1)

    def test_profile_written_with_a_byte_order_mark(self):
        with Folder() as folder:
            path = folder / "pi-pcb.json"
            path.write_bytes(b"\xef\xbb\xbf" + b'{"schema": "pi-pcb/profile/1", "fab": "jlcpcb-2layer"}')
            self.assertEqual(profile_module.load(path).fab, "jlcpcb-2layer")

    def test_unknown_names_are_refused(self):
        with self.assertRaises(ValueError):
            review(fabrication_board(), None, ["NOPE-1"])
        with self.assertRaises(profile_module.ProfileError):
            review(fabrication_board(), profile_module.Profile(fab="nobody"), ["FAB-01"])


class WholeReview(unittest.TestCase):
    def test_every_check_runs_on_every_test_board(self):
        for build in (supply_board, voltage_board, fabrication_board):
            result = review(build())
            broken = [item.id for item in result.results if item.note == "failed-to-run"]
            self.assertEqual(broken, [], build.__name__)
            self.assertEqual(len(result.results), len(knowledge.checks()))

    def test_the_same_answer_every_time(self):
        """Python shuffles its sets of names in every process; neither the findings nor their keys may follow that."""
        code = """
import json, sys
sys.path.insert(0, sys.argv[1])
from test_checks import review, supply_board, voltage_board, fabrication_board
from pi_pcb import report
rails = supply_board()
rails.track([(3.5, 20), (3.5, 30)], 0.5, "VIN")
for board in (rails, voltage_board(), fabrication_board()):
    data = report.review_dict(review(board))
    print(json.dumps({key: value for key, value in data.items() if key not in ("made_at", "seconds", "board")}))
"""
        answers = []
        for seed in ("1", "2", "3"):
            result = subprocess.run([sys.executable, "-c", code, str(Path(__file__).resolve().parent)], env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True, text=True, timeout=120)
            self.assertEqual(result.returncode, 0, result.stderr)
            answers.append(result.stdout)
        self.assertEqual(answers[0], answers[1])
        self.assertEqual(answers[0], answers[2])


class KiCadRules(unittest.TestCase):
    def test_custom_rules_text(self):
        with Folder() as folder:
            path = voltage_board().write(folder)
            board = kicad_file.load_board(path)
            text = rules_export.custom_rules(board, declared(AC_L={"voltage": 230, "mains": True}, AC_N={"voltage": 230, "mains": True}))
        self.assertTrue(text.startswith("(version 1)"))
        self.assertIn("(constraint clearance (min 0.3mm))", text)
        self.assertIn("(constraint creepage (min 1mm))", text)
        self.assertIn("A.inDiffPair('/USB_D')", text)
        self.assertLess(text.index("+60V outer"), text.index("AC_L outer"))      # KiCad obeys the last matching rule: highest voltage last

    @unittest.skipUnless(session.kicad_cli(), "kicad-cli is not installed")
    def test_kicad_enforces_the_rules(self):
        import json
        import subprocess
        with Folder() as folder:
            path = voltage_board().write(folder)
            board = kicad_file.load_board(path)
            profile = declared(AC_L={"voltage": 230, "mains": True}, AC_N={"voltage": 230, "mains": True})
            path.with_suffix(".kicad_dru").write_text(rules_export.custom_rules(board, profile), encoding="utf-8")
            report = folder / "drc.json"
            subprocess.run([session.kicad_cli(), "pcb", "drc", "--format", "json", "--severity-all", "--output", str(report), str(path)],
                           capture_output=True, text=True, timeout=300)
            kinds = [item["type"] for item in json.loads(report.read_text(encoding="utf-8"))["violations"]]
        self.assertGreaterEqual(kinds.count("clearance"), 2)
        self.assertIn("creepage", kinds)
        self.assertIn("skew_out_of_range", kinds)


if __name__ == "__main__":
    unittest.main()
