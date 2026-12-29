"""Altium boards and projects, on files written by altium_helpers.py whose content is known."""
import contextlib
import io
import math
import os
import subprocess
import unittest
from dataclasses import replace

from altium_helpers import BOTTOM, MULTI, PLANE1, TOP, AltiumBoard, compound_file, project, schematic
from helpers import Folder, supply_board
from pi_pcb import altium_file, altium_project, cfb, engine, kicad_file, netgraph, report, rules_export, session
from pi_pcb import profile as profile_module
from pi_pcb.altium_rules import Rules, Scopes, Subject, matches, millimetres, overbar


def load(board, folder=None):
    if folder is not None:
        return session.load_board(board.write(folder))
    with Folder() as place:
        return session.load_board(board.write(place))


def declared(**nets):
    return profile_module.from_dict({"schema": profile_module.SCHEMA, "nets": nets})


class CompoundFiles(unittest.TestCase):
    def test_short_and_long_streams_in_folders(self):
        long = bytes(range(256)) * 60
        data = compound_file({"FileHeader": b"head", "Nets6/Data": b"n" * 700, "Board6/Data": long, "Board6/Header": b"\1\0\0\0"})
        container = cfb.CompoundFile(data)
        self.assertEqual(container.paths, ["Board6/Data", "Board6/Header", "FileHeader", "Nets6/Data"])
        self.assertEqual(container.read("board6/DATA"), long)                  # names ignore case
        self.assertEqual(container.read("Nets6/Data"), b"n" * 700)
        self.assertEqual(container.read("Rules6/Data", b"none"), b"none")
        with self.assertRaises(cfb.CompoundFileError):
            container.read("Rules6/Data")

    def test_other_and_damaged_files_are_refused(self):
        with self.assertRaises(cfb.CompoundFileError):
            cfb.CompoundFile(b"PK\3\4" + bytes(600))
        data = compound_file({"Board6/Data": b"x" * 9000})
        with self.assertRaises(cfb.CompoundFileError):
            cfb.CompoundFile(data[:2000]).read("Board6/Data")

    def test_a_board_that_is_none(self):
        with Folder() as folder:
            (folder / "library.PcbDoc").write_bytes(compound_file({"Library/Data": b"x"}))
            (folder / "ascii.PcbDoc").write_bytes(b"|RECORD=Board|KIND=Protel_Advanced_PCB|\r\n")
            for name, words in (("library", "no Board6"), ("ascii", "ASCII"), ("missing", "No such board")):
                with self.assertRaisesRegex(kicad_file.BoardReadError, words):
                    session.load_board(folder / f"{name}.PcbDoc")


class Reader(unittest.TestCase):
    """Positions come out in mm from the board's origin with Y down; layers get KiCad's names in stack order."""

    @classmethod
    def setUpClass(cls):
        board = AltiumBoard(["GND", "R\\E\\S\\E\\T\\", "VCC"], planes=True)
        chip = board.part("U1", "SOIC-8", 10, 10, value="74HC00", description="Quad NAND")
        board.pad(chip, 1, 10, 10, 0.6, 1.5, "VCC")
        board.pad(chip, 2, 12, 10, 0.6, 1.5, "GND", angle=90.0)
        head = board.part("J1", "HDR", 30, 20, layer=BOTTOM)
        board.pad(head, 1, 30, 20, 1.8, 1.8, "GND", MULTI, hole=1.0, shape=1)
        board.pad(head, 2, 33, 20, 3.0, 1.8, "VCC", MULTI, hole=0.8, slot=2.0, shape=1)
        board.pad(head, 3, 36, 20, 2.0, 1.0, "VCC", BOTTOM, radius=50)
        board.pad(None, "0", 5, 35, 3.2, 3.2, "", MULTI, hole=3.2, plated=False, shape=1)
        board.track([(10, 10), (20, 10)], 0.25, "VCC")
        board.track([(20, 10), (20, 15)], 0.25, "R\\E\\S\\E\\T\\", BOTTOM)
        board.track([(1, 1), (2, 2)], 0.25, layer=TOP, keepout=True)
        board.arc(40, 10, 5, 0, 90, 0.3, "GND")
        board.via(20, 10, "GND")
        board.via(22, 10, "GND", 0.4, 0.15, first=TOP, last=PLANE1)
        board.fill(50, 5, 54, 7, "GND")
        board.region([(45, 30), (47, 30), (47, 32), (45, 32)], ISBOARDCUTOUT="TRUE")
        board.polygon("GND", [(2, 2), (8, 2), (8, 6), (2, 6)])
        board.polygon("GND", [(2, 22), (8, 22), (8, 26), (2, 26)], poured=False)
        board.text("REV A", 5, 5, height=0.8, stroke=0.1)
        cls.board = load(board)

    def test_outline_layers_and_thickness(self):
        self.assertEqual(self.board.copper_layers, ["F.Cu", "In1.Cu", "B.Cu"])
        self.assertEqual([self.board.layer_title(name) for name in self.board.copper_layers], ["Top Layer", "Ground", "Bottom Layer"])
        self.assertEqual([round(value, 3) for value in self.board.bounds], [0.0, -40.0, 60.0, 0.0])
        self.assertAlmostEqual(self.board.area, 60 * 40 - 2 * 2, places=2)       # less the cutout
        self.assertAlmostEqual(self.board.thickness, 3 * 0.035 + 2 * 1.5 + 2 * 0.01, places=3)
        self.assertAlmostEqual(self.board.dielectric_to("F.Cu", "In1.Cu"), 1.5, places=3)
        self.assertEqual(self.board.editor, "altium")
        self.assertEqual(self.board.shown_at(20, -10), (20, 10))                 # a message shows what Altium's status bar shows

    def test_pads(self):
        pads = {pad.identifier: pad for pad in self.board.pads}
        self.assertAlmostEqual(pads["U1.1"].x, 10, places=4)
        self.assertAlmostEqual(pads["U1.1"].y, -10, places=4)
        self.assertEqual((pads["U1.1"].kind, pads["U1.1"].layers, pads["U1.1"].net), ("smd", ("F.Cu",), "VCC"))
        x0, y0, x1, y1 = pads["U1.2"].bounds
        self.assertAlmostEqual(x1 - x0, 1.5, places=3)                           # turned by 90 degrees
        self.assertEqual((pads["J1.1"].kind, pads["J1.1"].shape, len(pads["J1.1"].layers)), ("thru_hole", "circle", 3))
        self.assertEqual([round(value, 3) for value in pads["J1.2"].drill], [2.0, 0.8])
        self.assertEqual((pads["J1.3"].shape, pads["J1.3"].layers, pads["J1.3"].corner_ratio), ("roundrect", ("B.Cu",), 0.25))
        hole = pads["Free.0"]
        self.assertEqual((hole.kind, engine.classify.component_kind(hole.part)), ("np_thru_hole", "mounting_hole"))

    def test_parts_and_texts(self):
        chip = self.board.footprint_by_reference["U1"]
        self.assertEqual((chip.value, chip.library_id, chip.side, chip.description), ("74HC00", "Test:SOIC-8", "F", "Quad NAND"))
        self.assertEqual(self.board.footprint_by_reference["J1"].side, "B")
        texts = {text.text: text for text in self.board.texts}
        self.assertAlmostEqual(texts["REV A"].height, 0.8, places=3)
        self.assertAlmostEqual(texts["REV A"].thickness, 0.1, places=3)
        self.assertTrue(texts["74HC00"].hidden)                                  # the comment is switched off
        self.assertFalse(texts["U1"].hidden)

    def test_tracks_vias_and_areas(self):
        lengths = {(track.net, track.layer): round(track.length, 3) for track in self.board.tracks}
        self.assertEqual(lengths[("VCC", "F.Cu")], 10.0)
        self.assertEqual(lengths[("~{RESET}", "B.Cu")], 5.0)
        self.assertAlmostEqual(lengths[("GND", "F.Cu")], 5 * math.pi / 2, places=2)
        self.assertEqual(len(self.board.tracks), 3)                              # the keepout line is no copper
        self.assertEqual([(via.kind, len(via.layers)) for via in self.board.vias], [("through", 3), ("micro", 2)])
        fills = [zone for zone in self.board.zones if zone.kind == "graphic"]
        self.assertAlmostEqual(fills[0].fills[0].area, 8.0, places=3)
        poured = [zone for zone in self.board.zones if zone.kind == "zone" and zone.uuid.startswith("polygon")]
        self.assertEqual([round(sum(fill.area for fill in zone.fills), 3) for zone in poured], [24.0, 0.0])
        self.assertEqual([zone.uuid for zone in self.board.has_unfilled_zones], ["polygon-1"])


class Planes(unittest.TestCase):
    """Internal planes are stored inverted: their copper is worked out from the outline, the holes and the rules."""

    def build(self, **rules):
        board = AltiumBoard(["GND", "VCC"], size=(20.0, 20.0), planes=True)
        board.polygon("GND", [(0.5, 0.5), (19.5, 0.5), (19.5, 19.5), (0.5, 19.5)], layer="PLANE1", poured=False, kind="Split Plane")
        board.rule("PlaneClearance", "PlaneClearance", CLEARANCE="10mil")
        board.rule("PlaneConnect", "PlaneConnect", PLANECONNECTSTYLE=rules.get("style", "Direct"), RELIEFEXPANSION="20mil", RELIEFENTRIES=4, RELIEFCONDUCTORWIDTH="10mil", RELIEFAIRGAP="10mil")
        return board

    def test_gaps_around_foreign_holes(self):
        board = self.build()
        for x, y, net in ((5, 5, "VCC"), (10, 10, "VCC"), (10.5, 10, "VCC"), (15, 15, "GND")):
            board.via(x, y, net, 0.6, 0.3)
        plane = next(zone for zone in load(board).zones if zone.uuid.startswith("plane"))
        radius = 0.15 + 0.254
        half = math.acos(0.25 / radius)
        lens = 2 * radius * radius * half - 0.5 * 2 * 0.25 * 2 * math.sqrt(radius * radius - 0.25 * 0.25)
        expected = 19.0 * 19.0 - 3 * math.pi * radius * radius + lens             # two gaps overlap: their common part counts once
        self.assertAlmostEqual(plane.fills[0].area, expected, delta=0.03)
        fill = altium_file.geometry.RowFill(0.02)
        fill.add(plane.fills[0].points)
        self.assertFalse(fill.contains(5, -5))
        self.assertFalse(fill.contains(10.25, -10))
        self.assertTrue(fill.contains(15, -15))                                   # its own via stands in solid copper

    def test_a_gap_over_the_edge_ends_there(self):
        board = self.build()
        board.via(0.6, 10, "VCC", 0.6, 0.3)
        plane = next(zone for zone in load(board).zones if zone.uuid.startswith("plane"))
        x0, _, x1, _ = altium_file.geometry.bounds_of(list(zip(plane.fills[0].points[0::2], plane.fills[0].points[1::2])))
        self.assertAlmostEqual(x0, 0.5, places=3)
        self.assertLess(plane.fills[0].area, 361.0 - 0.2)

    def test_thermal_relief(self):
        for style, connect in (("Relief", 1), ("Direct", 2)):
            board = self.build(style=style)
            part = board.part("J1", "HDR", 10, 10)
            board.pad(part, 1, 10, 10, 1.6, 1.6, "GND", MULTI, hole=1.0, shape=1)
            loaded = load(board)
            plane = next(zone for zone in loaded.zones if zone.uuid.startswith("plane"))
            self.assertEqual(plane.connect, connect)
            review = engine.run(loaded, profile_module.Profile(), ["ASM-01"])
            self.assertEqual(bool(review.active), style == "Direct")

    def test_a_plane_named_only_in_the_settings(self):
        board = AltiumBoard(["GND"], size=(20.0, 20.0), planes=True)
        original = board.stack
        board.stack = lambda: {**original(), "PLANE1NETNAME": "GND", "PLANE1PULLBACK": "20mil"}
        loaded = load(board)
        plane = next(zone for zone in loaded.zones if zone.uuid.startswith("plane"))
        self.assertEqual(plane.net, "GND")
        self.assertAlmostEqual(plane.fills[0].area, (20 - 2 * 0.508) ** 2, places=2)

    def test_hatched_polygon(self):
        board = AltiumBoard(["GND"], size=(20.0, 20.0))
        number = board.polygon("GND", [(5, 5), (15, 5), (15, 15), (5, 15)], poured=False)
        for step in range(0, 11, 2):
            board.track([(5, 5 + step), (15, 5 + step)], 0.5, "GND", polygon=number)
            board.track([(5 + step, 5), (5 + step, 15)], 0.5, "GND", polygon=number)
        loaded = load(board)
        self.assertEqual(loaded.tracks, [])                                       # the hatching is copper of the polygon, not routing
        zone = loaded.zones[0]
        self.assertEqual(len(zone.fills), 1)                                      # and all of it hangs together
        exact = 2 * 6 * (10 * 0.5 + math.pi * 0.0625) - 36 * 0.25                 # bars with round ends less the crossings counted twice
        self.assertAlmostEqual(zone.fills[0].area, exact, delta=0.05 * exact)


class DesignRules(unittest.TestCase):
    def test_lengths_and_names(self):
        self.assertAlmostEqual(millimetres("10mil"), 0.254)
        self.assertAlmostEqual(millimetres("0.2mm"), 0.2)
        self.assertIsNone(millimetres("Relief"))
        self.assertEqual(overbar("R\\E\\S\\E\\T\\"), "~{RESET}")
        self.assertEqual(overbar("R\\D\\/W\\R"), "~{RD}/~{W}R")
        self.assertEqual(overbar("GND"), "GND")

    def test_queries(self):
        scopes = Scopes(net_classes={"pwr": {"5V", "3V3"}}, pair_classes={"all differential pairs": {"D_P", "D_N"}}, component_classes={"direct": {"U1"}},
                        pad_classes={"powerpads": {"U1-9"}}, pairs={"usb": ("D_P", "D_N")})
        pad = Subject("5V", "pad", "U1", "QFN", "F.Cu", "Top Layer", "9")
        for query, answer in (("All", True), ("", True), ("InNet('5V')", True), ("InNet('5*')", True), ("InNetClass('PWR') and not IsVia", True), ("InNetClass('pwr') And IsVia", False),
                              ("(InNet('GND') OR InNet('5V')) AND IsPad", True), ("InDifferentialPair('USB')", False), ("InComponentClass('Direct') or IsVia", True),
                              ("InPadClass('PowerPads')", True), ("OnLayer('Top Layer')", True), ("OnBottomLayer", False), ("HasFootprint('qfn')", True), ("Not InAnyComponent", False),
                              ("WithinRoom('A')", None), ("WithinRoom('A') and IsVia", False), ("WithinRoom('A') or IsPad", True), ("PadIsPlated = 'False'", None), ("InNet('5V'", None)):
            self.assertIs(matches(query, pad, scopes), answer, query)
        self.assertIsNone(matches("IsVia", Subject("5V"), scopes))                # asked about a net, it depends on the object

    def test_the_most_important_rule_wins(self):
        rules = Rules([{"RULEKIND": "Width", "NAME": "general", "PRIORITY": "2", "MINLIMIT": "6mil", "PREFEREDWIDTH": "8mil", "SCOPE1EXPRESSION": "All"},
                       {"RULEKIND": "Width", "NAME": "power", "PRIORITY": "1", "MINLIMIT": "10mil", "PREFEREDWIDTH": "20mil", "SCOPE1EXPRESSION": "InNet('5V')"},
                       {"RULEKIND": "Width", "NAME": "off", "PRIORITY": "0", "MINLIMIT": "1mil", "ENABLED": "FALSE"}], Scopes())
        self.assertAlmostEqual(rules.for_net("5V")["track_width"], 0.508)
        self.assertAlmostEqual(rules.for_net("GND")["track_width"], 0.2032)
        self.assertAlmostEqual(rules.floors()["min_track_width"], 0.1524)

    def test_classes_and_constraints_of_a_board(self):
        board = AltiumBoard(["GND", "5V", "A"])
        board.net_class("PWR", "5V")
        board.rule("Clearance", "Clearance", priority=2, GAP="6mil", GENERICCLEARANCE="6mil")
        board.rule("Clearance", "Power", first="InNetClass('PWR')", priority=1, GAP="12mil", GENERICCLEARANCE="12mil")
        board.rule("HoleSize", "HoleSize", ABSOLUTEVALUES="TRUE", MINLIMIT="1mil", MAXLIMIT="100mil")
        board.rule("SolderMaskExpansion", "Mask", EXPANSION="4mil")
        loaded = load(board)
        self.assertEqual(loaded.net_class_of, {"5V": "PWR"})
        self.assertAlmostEqual(loaded.clearance_of("5V"), 0.3048, places=4)
        self.assertAlmostEqual(loaded.clearance_of("A"), 0.1524, places=4)
        self.assertAlmostEqual(loaded.rules["min_through_hole_diameter"], 0.0254, places=4)
        self.assertAlmostEqual(loaded.mask_margin, 0.1016, places=4)
        finding = engine.run(loaded, profile_module.Profile(fab="jlcpcb-2layer"), ["CFG-01"]).active[0]
        self.assertTrue(finding.message().startswith("The design rules allow"))   # worded for Altium, not for KiCad's Board Setup
        self.assertIn("Design > Rules", finding.fix())

    def test_rules_file(self):
        board = AltiumBoard(["GND", "AC_L", "USB_DP", "USB_DM"])
        board.pair("USB", "USB_DP", "USB_DM")
        loaded = load(board)
        text = rules_export.altium_rules(loaded, profile_module.from_dict({"fab": "jlcpcb-2layer", "nets": {"AC_L": {"voltage": 230, "mains": True}}}))
        records = [altium_file.properties(record.strip().encode("cp1252")) for record in text.split("\u00b6") if record.strip()]
        by_name = {record["NAME"]: record for record in records}
        self.assertTrue(text.endswith("\u00b6\r\n"))
        self.assertEqual(len(by_name), len(records))
        self.assertAlmostEqual(millimetres(by_name["PiPCB_maker_width"]["MINLIMIT"]), 0.1, places=4)
        self.assertAlmostEqual(millimetres(by_name["PiPCB_maker_edge"]["GAP"]), 0.2, places=4)
        mains = by_name["PiPCB_325V_AC_L"]                                       # 230 V rms is 325 V peak: 1.6 mm in IPC-2221C, B4
        self.assertEqual((mains["SCOPE1EXPRESSION"], mains["PRIORITY"]), ("InNet('AC_L')", "1"))
        self.assertAlmostEqual(millimetres(mains["GAP"]), 1.6, places=4)
        self.assertEqual(by_name["PiPCB_skew_USB"]["SCOPE1EXPRESSION"], "InDifferentialPair('USB')")
        self.assertTrue(all(int(record["PRIORITY"]) == 50 for name, record in by_name.items() if name.startswith("PiPCB_maker")))
        reread = Rules(records, Scopes())                                        # the reader understands what the writer wrote
        self.assertAlmostEqual(reread.for_net("AC_L")["clearance"], 1.6, places=4)
        self.assertAlmostEqual(reread.for_net("GND")["clearance"], 0.1, places=4)


class SameAnswers(unittest.TestCase):
    """One circuit drawn in both programs gives the same findings."""

    @staticmethod
    def altium_supply_board():
        """The board of helpers.supply_board(): a 0.3 mm neck and a single via between L1 and U1. Y turned over."""
        board = AltiumBoard(["GND", "+5V", "VIN"])
        coil = board.part("L1", "L_1210", 5, 20, value="4u7", unique="COIL")
        board.pad(coil, 1, 3.5, 20, 1, 2, "VIN")
        board.pad(coil, 2, 6.5, 20, 1, 2, "+5V")
        chip = board.part("U1", "SOIC-8", 50, 20, value="LOAD", unique="CHIP")
        board.pad(chip, 8, 50, 20, 1, 2, "+5V")
        board.pad(chip, 4, 53, 20, 1, 2, "GND")
        board.track([(6.5, 20), (20, 20)], 2.0, "+5V")
        board.track([(20, 20), (30, 20)], 0.3, "+5V")
        board.track([(30, 20), (40, 20)], 2.0, "+5V")
        board.via(40, 20, "+5V")
        board.via(40, 19, "+5V")
        board.track([(40, 20), (40, 19)], 2.0, "+5V")
        board.track([(40, 20), (40, 19)], 2.0, "+5V", BOTTOM)
        board.track([(40, 20), (45, 20)], 2.0, "+5V", BOTTOM)
        board.via(45, 20, "+5V")
        board.track([(45, 20), (50, 20)], 2.0, "+5V")
        return board

    def test_supply_current(self):
        with Folder() as folder:
            theirs = session.load_board(supply_board().write(folder / "kicad"))
            path = self.altium_supply_board().write(folder / "altium")
            (folder / "altium" / "main.SchDoc").write_bytes(schematic([("COIL", "L1", "4u7", {}, {"1": ("1", 4), "2": ("2", 4)}), ("CHIP", "U1", "LOAD", {}, {"8": ("VDD", 7), "4": ("GND", 7)})]))
            project(folder / "altium", ["test.PcbDoc", "main.SchDoc"])
            ours = session.load_board(path)
        self.assertEqual(ours.warnings, [])
        for current, expected in ((0.8, set()), (1.2, {"narrow"}), (1.6, {"narrow", "current"})):
            results = []
            for board in (theirs, ours):
                review = engine.run(board, declared(**{"+5V": {"current": current}}), ["PWR-01", "PWR-02"])
                results.append(sorted((finding.check, finding.variant, round(finding.value, 3), round(finding.limit, 2)) for finding in review.active))
            self.assertEqual(results[0], results[1])
            self.assertEqual({variant for _, variant, _, _ in results[1]}, expected)

    def test_messages_use_altium_words_and_places(self):
        board = load(self.altium_supply_board())
        review = engine.run(board, declared(**{"+5V": {"current": 1.6}}), ["PWR-02"])
        self.assertIn("(45, 20)", review.active[0].message())                    # Y as Altium counts it
        narrow = engine.run(board, declared(**{"+5V": {"current": 1.6}}), ["PWR-01"]).active[0]
        self.assertIn("on Top Layer", narrow.message())
        data = report.review_dict(review)
        self.assertEqual(data["board"]["editor"], "altium")
        self.assertEqual(data["board"]["origin_mm"], [25.4, 25.4])
        self.assertIn("schematics were not found", data["remarks"][0]["en"])
        self.assertEqual(report.drawing(board)["titles"]["B.Cu"], "Bottom Layer")


class MessagesPanel(unittest.TestCase):
    """What the script in Altium reads: one line per finding with the rectangle to show, in Altium's own units."""

    def read(self, text):
        self.assertTrue(text.endswith("\r\n"))
        head, *lines = [line.split("\t") for line in text.split("\r\n")[:-1]]
        self.assertEqual((head[0], head[1], len(head)), ("PiPCB", "1", 6))
        self.assertTrue(all(len(line) == 7 for line in lines), lines)
        return head, lines

    def test_places_and_order(self):
        board = load(SameAnswers.altium_supply_board())
        profile = profile_module.from_dict({"schema": profile_module.SCHEMA, "fab": "jlcpcb-2layer", "nets": {"+5V": {"current": 1.6}}})
        review = engine.run(board, profile, ["PWR-01", "PWR-02", "EMC-02"])
        head, lines = self.read(report.to_altium(review, "C:\\pages\\last.html"))
        self.assertEqual(head[4:], ["C:\\pages\\last.html", board.path])
        self.assertIn("warning", head[3])
        by_check = {line[1]: line for line in lines}
        left, low, right, high = (int(value) for value in by_check["PWR-02"][2:6])
        self.assertAlmostEqual((left + right) / 2 * 2.54e-6, 25.4 + 45, places=4)     # the via at (45, 20) from the origin at (25.4, 25.4)
        self.assertAlmostEqual((low + high) / 2 * 2.54e-6, 25.4 + 20, places=4)
        self.assertAlmostEqual((right - left) * 2.54e-6, 6.0, places=4)
        self.assertEqual(by_check["PWR-02"][6], next(finding for finding in review.active if finding.check == "PWR-02").message("en"))
        self.assertEqual(by_check["EMC-02"][2:6], ["0", "0", "0", "0"])                # about the board, not about a place
        order = [("Safety", "Error", "Warning", "Hint", "Open").index(line[0]) for line in lines]
        self.assertEqual(order, sorted(order))
        unknown = engine.run(board, profile_module.Profile(), ["PWR", "EMC-02"])      # without a current: a fact is missing, listed last
        self.assertEqual([line[0] for line in self.read(report.to_altium(unknown))[1]], ["Hint", "Hint", "Open"])

    def test_what_altium_cannot_read_is_replaced(self):
        """Tabs and line ends of a name would break the columns; only ASCII reads alike in every code page."""
        board = load(SameAnswers.altium_supply_board())
        board.layers = [replace(layer, user_name="Top\tLayer\r\n\u0645\u0633 5 \u00b5\u00e9") if layer.name == "F.Cu" else layer for layer in board.layers]
        review = engine.run(board, declared(**{"+5V": {"current": 1.6}}), ["PWR-01"])
        head, lines = self.read(report.to_altium(review))
        self.assertEqual(head[4], "")
        self.assertIn("on Top Layer ?? 5 ue", lines[0][6])

    def test_file_names_keep_every_letter(self):
        for name in ("C:\\boards\\main.PcbDoc", "D:\\\u0628\u0631\u062f 100%\\\U0001f4a1.PcbDoc", "%37;"):
            written = report.spelled_out(name)
            self.assertTrue(written.isascii())
            self.assertEqual(report.read_out(written), name)
        self.assertEqual(report.spelled_out("5% \u00b5"), "5%37; %181;")

    def test_from_the_command_line(self):
        from pi_pcb import cli
        with Folder() as folder:
            path = SameAnswers.altium_supply_board().write(folder / "board")
            said = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                self.assertEqual(cli.main(["review", str(path), "--quiet", "--altium", str(folder / "out" / "messages.txt"), "--html", str(folder / "out" / "review.html")]), 0)
            head, lines = self.read((folder / "out" / "messages.txt").read_bytes().decode("ascii"))
            self.assertEqual(report.read_out(head[4]), os.path.abspath(folder / "out" / "review.html"))
            self.assertTrue(lines)


class Projects(unittest.TestCase):
    def make(self, folder):
        board = AltiumBoard(["GND", "3V3", "OUT"])
        chip = board.part("U1", "SOT23-5", 10, 10, value="LDO", unique="AAAA")
        for number, net in (("1", "3V3"), ("2", "GND"), ("5", "OUT")):
            board.pad(chip, number, 10 + int(number), 10, 0.6, 1.0, net)
        cap = board.part("C1", "CAPC1608X09L", 15, 10, value="GRM188", unique="SHEET\\BBBB")
        board.pad(cap, "1", 15, 10, 0.8, 0.8, "OUT")
        board.pad(cap, "2", 16.5, 10, 0.8, 0.8, "GND")
        path = board.write(folder / "pcb", "main")
        (folder / "sch").mkdir()
        (folder / "sch" / "Power.SchDoc").write_bytes(schematic([
            ("AAAA", "U1", "LDO", {}, {"1": ("VIN", 7), "2": ("GND", 7), "5": ("VOUT", 7)}),
            ("BBBB", "C1", "=Value", {"Value": "4.7uF"}, {"1": ("1", 4), "2": ("2", 4)})]))
        return path, project(folder, ["pcb\\main.PcbDoc", "sch\\POWER.SchDoc"], {"Lite": ["C1"]})

    def test_pins_and_values_come_from_the_schematics(self):
        with Folder() as folder:
            path, project_file = self.make(folder)
            for source in (path, project_file):                                  # the board finds its project two folders up
                board = session.load_board(source)
                pads = {pad.identifier: pad for pad in board.pads}
                self.assertEqual([(pads[name].pin_name, pads[name].pin_type) for name in ("U1.1", "U1.5", "C1.1")], [("VIN", "power_in"), ("VOUT", "power_out+by_name"), ("1", "passive")])
                self.assertEqual(board.footprint_by_reference["C1"].value, "4.7uF")
                self.assertEqual(board.warnings, [])
            profile = profile_module.Profile()
            self.assertEqual(engine.classify.net_table(board, profile)["OUT"].role, "supply")      # known by its pin, not by its name

    def test_pins_known_by_their_names_only(self):
        """Many libraries leave every pin passive. The names then say which nets are supplies, with less certainty."""
        board = AltiumBoard(["GND", "MOTOR", "RESULT"])
        chip = board.part("U1", "SOIC-8", 10, 10, value="AMP", unique="AAAA")
        for number, net in (("1", "MOTOR"), ("2", "GND"), ("3", ""), ("4", "RESULT")):
            board.pad(chip, number, 10 + int(number), 10, 0.6, 1.0, net)
        socket = board.part("U2", "CON-DF17-80F", 30, 10, value="CON-DF17-80F")
        for number, net in enumerate(("MOTOR", "GND", "RESULT"), 1):
            board.pad(socket, number, 30 + number, 10, 0.3, 1.0, net)
        for description, output in (("Current sense amplifier", "signal"), ("Step-down regulator", "supply")):
            with Folder() as folder:
                path = board.write(folder)
                (folder / "main.SchDoc").write_bytes(schematic([("AAAA", "U1", "AMP", {"Description": description}, {"1": ("PVDD", 4), "2": ("GND", 4), "3": ("VDD_SPI", 4), "4": ("VOUT", 4)})]))
                project(folder, ["test.PcbDoc", "main.SchDoc"])
                loaded = session.load_board(path)
            table = engine.classify.net_table(loaded, profile_module.Profile())
            self.assertEqual([table[net].role for net in ("GND", "MOTOR", "RESULT")], ["ground", "supply", output])
            self.assertEqual(engine.classify.component_kind(loaded.footprint_by_reference["U2"]), "connector")
            finding = engine.run(loaded, profile_module.Profile(), ["CIR-05"]).active[0]
            self.assertEqual((finding.severity, finding.objects), ("warning", ["U1", "U1.3"]))

    def test_pins_left_open_on_purpose(self):
        """A No ERC cross on the end of a pin says so, whichever way the pin points."""
        names = ("VDD1", "VDD2", "VDD3", "VDD4", "VDD5")
        for crossed in range(5):
            pins = {str(number): (name, 7, True) if number == crossed + 1 else (name, 7) for number, name in enumerate(names, 1)}
            with Folder() as folder:
                (folder / "main.SchDoc").write_bytes(schematic([("AAAA", "U1", "CHIP", {}, pins)]))
                found = altium_project.schematic_parts(folder / "main.SchDoc")[0].pins
            self.assertEqual([number for number, (_, electrical) in found.items() if electrical == "power_in+no_connect"], [str(crossed + 1)])
            self.assertEqual(sum(electrical == "power_in" for _, electrical in found.values()), 4)
        board = AltiumBoard(["3V3", "GND"])
        chip = board.part("U1", "SOIC-8", 10, 10, value="CHIP", unique="AAAA")
        for number, net in (("1", "3V3"), ("2", "GND"), ("3", ""), ("4", "")):
            board.pad(chip, number, 10 + int(number), 10, 0.6, 1.0, net)
        power = board.part("J1", "HDR", 30, 10)
        board.pad(power, 1, 30, 10, 1, 1, "3V3")
        board.pad(power, 2, 33, 10, 1, 1, "GND")
        for electrical in (7, 4):                                                # typed as supply, and known by its name only
            with Folder() as folder:
                path = board.write(folder)
                (folder / "main.SchDoc").write_bytes(schematic([("AAAA", "U1", "CHIP", {}, {"1": ("VDD", electrical), "2": ("GND", electrical), "3": ("VDDA", electrical, True), "4": ("VDDIO", electrical)})]))
                project(folder, ["test.PcbDoc", "main.SchDoc"])
                review = engine.run(session.load_board(path), profile_module.Profile(), ["CIR-05"])
            self.assertEqual([(finding.severity, finding.objects) for finding in review.active], [("error" if electrical == 7 else "warning", ["U1", "U1.4"])])

    def test_variants(self):
        with Folder() as folder:
            _, project_file = self.make(folder)
            board = session.load_board(project_file, "lite")
            self.assertEqual({footprint.reference for footprint in board.footprints if footprint.dnp}, {"C1"})
            with self.assertRaisesRegex(kicad_file.BoardReadError, "Lite"):
                session.load_board(project_file, "Pro")

    def test_a_path_stays_as_it_was_given(self):
        """A mapped drive or a linked folder must not turn into its target: the script in Altium compares the names."""
        with Folder() as folder:
            self.make(folder / "real")
            link = folder / "link"
            if os.name == "nt":
                subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(folder / "real")], check=True, capture_output=True)
            else:
                link.symlink_to(folder / "real", target_is_directory=True)
            try:
                board = session.load_board(link / "pcb" / "main.PcbDoc")
                self.assertEqual(board.path, os.path.abspath(link / "pcb" / "main.PcbDoc"))
                self.assertEqual(board.warnings, [])                            # its project is found all the same
            finally:
                if os.name == "nt":
                    os.rmdir(link)                                              # the junction, not what it points to
                else:
                    link.unlink()

    def test_what_a_project_may_lack(self):
        with Folder() as folder:
            board = AltiumBoard(["GND"])
            board.write(folder, "one")
            board.write(folder, "two")
            both = project(folder, ["one.PcbDoc", "two.PcbDoc"])
            with self.assertRaisesRegex(kicad_file.BoardReadError, "holds 2 boards"):
                altium_project.load(both)
            none = project(folder, ["gone.PcbDoc"], name="none")
            with self.assertRaisesRegex(kicad_file.BoardReadError, "no board"):
                altium_project.load(none)
        with self.assertRaisesRegex(kicad_file.BoardReadError, "not a board"):
            session.load_board("board.brd")

    def test_from_the_outside(self):
        """The command line and the agent tools take an Altium project like a KiCad board."""
        from pi_pcb import cli, mcp_server
        with Folder() as folder:
            _, project_file = self.make(folder)
            target = folder / "review.json"
            said = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                self.assertEqual(cli.main(["review", str(project_file), "--quiet", "--json", str(target), "--only", "PWR"]), 0)
                self.assertEqual(cli.main(["rules", str(project_file), "--output", str(folder / "rules")]), 0)
            self.assertTrue(target.exists())
            self.assertTrue((folder / "rules" / "main.RUL").read_bytes().endswith(b"\xb6\r\n"))
            answer = mcp_server.call_tool("review_board", {"path": str(project_file), "only": ["PWR"]})
            self.assertFalse(answer["isError"])
            self.assertEqual(answer["structuredContent"]["board"]["editor"], "altium")
            self.assertIn("PiPCB_maker_width", mcp_server.call_tool("altium_rules", {"path": str(project_file)})["structuredContent"]["rul"])
            self.assertTrue(mcp_server.call_tool("kicad_rules", {"path": str(project_file)})["isError"])
            self.assertTrue(mcp_server.call_tool("run_kicad_drc", {"path": str(project_file)})["isError"])


class DeclaredPairs(unittest.TestCase):
    def test_a_pair_is_what_altium_says_it_is(self):
        board = AltiumBoard(["LINE_A", "LINE_B", "GND"])
        board.pair("LINK", "LINE_A", "LINE_B")
        loaded = load(board)
        pairs = engine.classify.differential_pairs(loaded)
        self.assertEqual([(pair.positive, pair.negative) for pair in pairs], [("LINE_A", "LINE_B")])
        self.assertEqual(netgraph.open_connections(loaded), [])


if __name__ == "__main__":
    unittest.main()
