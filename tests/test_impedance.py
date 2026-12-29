"""The field solution behind SIG-07, against exact formulas, an independent solution, and boards with a known pair."""
import math
import unittest

from helpers import BoardText, Folder
from pi_pcb import engine, formulas, impedance, kicad_file, sections
from pi_pcb import profile as profile_module


def elliptic(k):
    """Complete elliptic integral of the first kind by the arithmetic-geometric mean."""
    a, b = 1.0, math.sqrt(1.0 - k * k)
    while abs(a - b) > 1e-15:
        a, b = (a + b) / 2, math.sqrt(a * b)
    return math.pi / (2 * a)


class CrossSections(unittest.TestCase):
    def test_single_track_over_a_plane(self):
        """Hammerstad and Jensen's formula for copper without thickness, good to about 0.2 %."""
        for width, height, epsilon in ((0.3, 0.2, 4.2), (3.0, 1.5, 4.5), (0.2, 1.5, 4.5)):
            u = width / height
            shape = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
            empty = 376.73 / (2 * math.pi) * math.log(shape / u + math.sqrt(1 + (2 / u) ** 2))
            a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
            b = 0.564 * ((epsilon - 0.9) / (epsilon + 3)) ** 0.053
            effective = (epsilon + 1) / 2 + (epsilon - 1) / 2 * (1 + 10 / u) ** (-a * b)
            value, found = impedance.cross_section(width, None, None, 1e-4, height, epsilon)
            self.assertAlmostEqual(value, empty / math.sqrt(effective), delta=0.005 * value)
            self.assertAlmostEqual(found, effective, delta=0.005 * effective)

    def test_pair_between_two_planes(self):
        """Exact by conformal mapping for thin copper midway between the planes."""
        for width, gap, space, epsilon in ((0.2, 0.2, 0.5, 4.2), (0.12, 0.15, 0.6, 4.0)):
            k = math.tanh(math.pi * width / (2 * space)) / math.tanh(math.pi * (width + gap) / (2 * space))
            exact = 60 * math.pi / math.sqrt(epsilon) * elliptic(math.sqrt(1 - k * k)) / elliptic(k)
            self.assertAlmostEqual(impedance.pair_impedance(width, gap, space / 2, epsilon, 1e-4, 0, space / 2), exact, delta=0.01 * exact)

    def test_against_finite_differences(self):
        """Cases without a formula: thick copper, ground beside the pair, unequal planes. The reference values come from
        a finite volume solution on a graded grid, refined to 1.5 um beside the copper and still rising by 0.2 %."""
        for case, reference in (((0.2, 0.15, 0.2104, 4.4, 0.035, 0, 0), 102.9), ((0.8, 0.15, 1.51, 4.5, 0.035, 0.15, 0), 71.9),
                                ((0.3, 0.127, 0.2, 4.2, 0.035, 0.2, 0), 82.6), ((0.12, 0.15, 0.2, 4.1, 0.0175, 0, 0.55), 102.4)):
            self.assertAlmostEqual(impedance.pair_impedance(*case), reference, delta=0.02 * reference, msg=str(case))

    def test_width_for_a_target(self):
        width = impedance.width_for(90, 0.15, None, 0.035, 0.2104, 4.4)
        self.assertAlmostEqual(impedance.pair_impedance(width, 0.15, 0.2104, 4.4), 90, delta=1.0)
        self.assertIsNone(impedance.width_for(20, 0.15, None, 0.035, 1.5, 4.4))

    def test_calculators_and_wrong_input(self):
        self.assertAlmostEqual(formulas.calculate("track_impedance", {"width_mm": 0.35, "height_mm": 0.2, "epsilon_r": 4.4})["result"], 50.3, delta=0.5)
        self.assertEqual(formulas.calculate("pair_impedance", {})["unit"], "ohm")
        for bad in ((0, 0.1, 0.2), (0.2, -0.1, 0.2), (0.2, 0.1, 0)):
            with self.assertRaises(ValueError):
                impedance.pair_impedance(*bad)


def usb_board(width, height=0.21, stackup=True, beside=None):
    """A USB pair 40 mm long, 0.15 mm apart, over a ground plane on the other side of the insulation."""
    board = BoardText(["GND", "/USB_D+", "/USB_D-"], stackup=(height, 4.4) if stackup else None)
    middle = 20 + (width + 0.15) / 2, 20 - (width + 0.15) / 2
    board.part("J1", "Connector_USB:USB_Micro-B", 5, 20, [board.pad(1, 0, middle[0] - 20, 0.3, 0.2, "/USB_D+", name="J1-1"), board.pad(2, 0, middle[1] - 20, 0.3, 0.2, "/USB_D-", name="J1-2")])
    board.part("U1", "Package_SO:SOIC-8", 45, 20, [board.pad(1, 0, middle[0] - 20, 0.3, 0.2, "/USB_D+", name="U1-1"), board.pad(2, 0, middle[1] - 20, 0.3, 0.2, "/USB_D-", name="U1-2")])
    board.track([(5, middle[0]), (45, middle[0])], width, "/USB_D+", name="dp")
    board.track([(5, middle[1]), (45, middle[1])], width, "/USB_D-", name="dn")
    board.zone("GND", "B.Cu", [(1, 1), (59, 1), (59, 39), (1, 39)])
    if beside:
        edge = width + 0.075 + beside
        board.zone("GND", "F.Cu", [(1, 20 + edge), (59, 20 + edge), (59, 39), (1, 39)])
        board.zone("GND", "F.Cu", [(1, 1), (59, 1), (59, 20 - edge), (1, 20 - edge)])
    return board


class OnBoards(unittest.TestCase):
    def review(self, board):
        with Folder() as folder:
            loaded = kicad_file.load_board(board.write(folder))
        return loaded, engine.run(loaded, profile_module.Profile(), ["SIG-07"])

    def test_a_pair_near_its_target_passes(self):
        _, review = self.review(usb_board(0.28))
        self.assertEqual((review.active, review.results[0].status, review.results[0].examined), ([], "pass", 1))

    def test_a_narrow_pair_far_from_its_plane(self):
        _, review = self.review(usb_board(0.15, height=0.8))
        finding = review.active[0]
        self.assertEqual((finding.variant, finding.severity), ("pair", "info"))          # 40 mm of USB 2.0 is short: a hint
        self.assertAlmostEqual(finding.value, impedance.pair_impedance(0.15, 0.15, 0.8, 4.4), delta=1.0)
        self.assertIn("76.5 to 103.5 ohm", finding.message())
        self.assertIn("would give 90 ohm", finding.message())

    def test_ground_beside_the_pair_counts(self):
        loaded, review = self.review(usb_board(0.8, height=1.5, beside=0.2))
        found = sections.along(engine.Context(loaded, profile_module.Profile()), "/USB_D+", "/USB_D-")
        section = max(found, key=found.get)
        self.assertEqual((section.sides, round(section.ground_gap, 2), section.gap), (2, 0.2, 0.15))
        self.assertAlmostEqual(section.impedance(), impedance.pair_impedance(0.8, 0.15, 1.5, 4.4, 0.035, 0.2), places=1)
        self.assertLess(section.impedance(), impedance.pair_impedance(0.8, 0.15, 1.5, 4.4) - 5)

    def test_without_a_stackup_there_is_no_verdict(self):
        _, review = self.review(usb_board(0.28, stackup=False))
        self.assertEqual((review.results[0].status, review.results[0].note), ("open", "no-stackup"))


if __name__ == "__main__":
    unittest.main()
