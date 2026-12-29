"""The reader, the geometry, the names and the formulas, against values worked out by hand or printed in a standard."""
import math
import unittest

import helpers  # noqa: F401  (puts src on the path)
from pi_pcb import classify, formulas, geometry, sexpr


class Sexpr(unittest.TestCase):
    def test_nodes_strings_and_escapes(self):
        self.assertEqual(sexpr.parse('(a (b "x y") (c 1 2))'), ["a", ["b", "x y"], ["c", "1", "2"]])
        self.assertEqual(sexpr.parse(r'(a "say \"hi\"\n")'), ["a", 'say "hi"\n'])

    def test_point_runs_become_one_flat_list(self):
        node = sexpr.parse("(polygon (pts (xy 1 2) (xy 3.5 -4) (xy 1e1 0)))")
        points = sexpr.child(node, "pts")[1]
        self.assertIsInstance(points, sexpr.Points)
        self.assertEqual(points, [1.0, 2.0, 3.5, -4.0, 10.0, 0.0])
        self.assertEqual(points.pairs()[1], (3.5, -4.0))

    def test_unread_subtrees_are_skipped(self):
        node = sexpr.parse('(footprint (model "x.step" (offset (xyz 0 0 0))) (at 1 2))')
        self.assertIsNone(sexpr.child(node, "model"))
        self.assertEqual(sexpr.point(node, "at"), (1.0, 2.0))

    def test_flags(self):
        node = sexpr.parse("(zone (filled yes) (locked no) keepout)")
        self.assertTrue(sexpr.flag(node, "filled"))
        self.assertFalse(sexpr.flag(node, "locked"))
        self.assertTrue(sexpr.flag(node, "keepout"))

    def test_broken_text_is_refused(self):
        for text in ("(a (b)", "(a))", ""):
            with self.assertRaises(sexpr.SexprError):
                sexpr.parse(text)


class Geometry(unittest.TestCase):
    def test_segment_distance_and_crossing(self):
        gap, _, _ = geometry.segment_distance((0, 0), (10, 0), (0, 3), (10, 3))
        self.assertAlmostEqual(gap, 3.0)
        self.assertTrue(geometry.segments_cross((0, 0), (10, 10), (0, 10), (10, 0)))
        self.assertFalse(geometry.segments_cross((0, 0), (10, 0), (0, 1), (10, 1)))

    def test_areas_and_hull(self):
        square = [(0, 0), (4, 0), (4, 4), (0, 4)]
        self.assertAlmostEqual(abs(geometry.polygon_area(square)), 16.0)
        self.assertTrue(geometry.point_in_polygon(2, 2, square))
        self.assertFalse(geometry.point_in_polygon(5, 2, square))
        self.assertEqual(len(geometry.convex_hull(square + [(2, 2), (1, 3)])), 4)

    def test_spanning_tree_length(self):
        edges = geometry.minimum_spanning_tree([(0, 0), (3, 0), (3, 4)])
        self.assertAlmostEqual(sum(edge[2] for edge in edges), 7.0)


class Names(unittest.TestCase):
    def test_roles_and_voltages(self):
        self.assertTrue(classify.is_ground("GND"))
        self.assertTrue(classify.is_ground("/power/AGND"))
        self.assertFalse(classify.is_ground("GND_EN"))
        self.assertTrue(classify.is_supply_name("+3V3"))
        self.assertFalse(classify.is_supply_name("VCC_EN"))
        self.assertEqual(classify.voltage_from_name("+3V3"), 3.3)
        self.assertEqual(classify.voltage_from_name("+12V"), 12.0)
        self.assertEqual(classify.voltage_from_name("VBUS"), 5.0)
        self.assertEqual(classify.voltage_from_name("-5V"), -5.0)
        self.assertTrue(classify.is_mains("AC_L"))

    def test_values_of_parts(self):
        self.assertAlmostEqual(classify.farads("100nF"), 1e-7)
        self.assertAlmostEqual(classify.farads("4u7"), 4.7e-6)
        self.assertEqual(classify.ohms("4k7"), 4700.0)
        self.assertEqual(classify.ohms("R010"), 0.01)
        self.assertEqual(classify.ohms("0R"), 0.0)
        self.assertIsNone(classify.ohms("DNP"))

    def test_interfaces_and_pairs(self):
        self.assertEqual(classify.interface_of("/USB_D+").key, "usb2")
        self.assertEqual(classify.interface_of("PCIE_TX0_P").key, "pcie")
        self.assertIn("/USB_D-", list(classify.pair_partner("/USB_D+")))
        self.assertIn("LVDS_CLK_N", list(classify.pair_partner("LVDS_CLK_P")))


class Formulas(unittest.TestCase):
    def test_ecss_annex_d_example(self):
        # ECSS-Q-ST-70-12C Rev.1, D.1.3: 925 µm x 25 µm carries 1 A at 5 °C in vacuum
        current = formulas.track_current(0.925, 0.025, 5.0, model="ipc-2152-vacuum")
        self.assertAlmostEqual(current, 1.0, delta=0.01)

    def test_ipc_2152_and_the_older_chart(self):
        self.assertAlmostEqual(formulas.track_current(2.0, 0.035, 10.0), 3.11, delta=0.02)
        self.assertAlmostEqual(formulas.track_current(2.0, 0.035, 10.0, model="ipc-2221"), 3.95, delta=0.02)
        width = formulas.track_width(3.0)
        self.assertAlmostEqual(formulas.track_current(width), 3.0, places=4)

    def test_via_is_a_track_of_equal_section(self):
        area = math.pi * 0.02 * (0.3 + 0.02)
        self.assertAlmostEqual(formulas.via_current(0.3), formulas.track_current(area / 0.035), places=9)

    def test_resistance(self):
        # 50 mm x 1 mm x 35 µm at 20 °C: 1.724e-8 * 0.05 / 3.5e-8 = 24.6 mohm
        self.assertAlmostEqual(formulas.track_resistance(50, 1.0), 0.02463, places=4)

    def test_ipc_2221c_spacing(self):
        self.assertEqual(formulas.spacing(15, "B4"), 0.075)
        self.assertEqual(formulas.spacing(48, "B4"), 0.3)
        self.assertEqual(formulas.spacing(230, "B2"), 1.25)
        self.assertAlmostEqual(formulas.spacing(600, "B4"), 1.6 + 100 * 0.00305)
        with self.assertRaises(ValueError):
            formulas.spacing(10, "Z9")

    def test_iec_60664_creepage_takes_the_next_row(self):
        self.assertEqual(formulas.creepage(63), 0.063)          # the row a manufacturer's table misprints as 0.63
        self.assertEqual(formulas.creepage(64), 0.1)            # no interpolation
        self.assertEqual(formulas.creepage(230), 1.0)
        with self.assertRaises(ValueError):
            formulas.creepage(1001)

    def test_lines(self):
        impedance = formulas.microstrip_impedance(0.3, 0.2, 4.2)
        self.assertTrue(40 < impedance < 60)
        self.assertLess(formulas.microstrip_impedance(0.5, 0.2, 4.2), impedance)
        self.assertAlmostEqual(formulas.critical_length_mm(1.0, 3.2), 1000 / 6 / (math.sqrt(3.2) / 0.299792458), places=6)

    def test_calculator_interface(self):
        result = formulas.calculate("track_width", {"current_a": 2})
        self.assertEqual(result["unit"], "mm")
        self.assertIn("copper_mm", result["defaults_used"])
        self.assertEqual(result["source"]["access"], "secondary")
        with self.assertRaises(ValueError):
            formulas.calculate("nothing")
        with self.assertRaises(ValueError):
            formulas.calculate("track_width", {"amps": 2})


if __name__ == "__main__":
    unittest.main()
