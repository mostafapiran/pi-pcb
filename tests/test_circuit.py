"""The circuit checks on small boards with one fault each, and on the same board put right; and what joins copper."""
import unittest

from helpers import BoardText, Folder
from pi_pcb import classify, engine, kicad_file, netgraph
from pi_pcb import profile as profile_module
from pi_pcb.board import Footprint, Pad


def review(board, *checks, profile=None):
    with Folder() as folder:
        loaded = kicad_file.load_board(board.write(folder))
    return engine.run(loaded, profile or profile_module.Profile(), list(checks))


def found(board, *checks):
    return [(finding.check, finding.variant, finding.severity) for finding in review(board, *checks).active]


class UsbC(unittest.TestCase):
    def board(self, first="CC1", second="CC2", value="5.1k", resistors=2):
        board = BoardText(["GND", "VBUS", "CC1", "CC2"])
        board.part("J1", "Connector_USB:USB_C_Receptacle_GCT_USB4105", 10, 10, [
            board.pad("A4", 0, 0, 0.3, 1, "VBUS", name="J1-A4", pin="VBUS"), board.pad("A5", 1, 0, 0.3, 1, first, name="J1-A5", pin="CC1"),
            board.pad("B5", 2, 0, 0.3, 1, second, name="J1-B5", pin="CC2"), board.pad("A1", 3, 0, 0.3, 1, "GND", name="J1-A1", pin="GND")], "USB_C")
        for index, net in enumerate(dict.fromkeys(net for net in (first, second)[:resistors] if net)):
            board.two_pads(f"R{index + 1}", 20, 10 + 5 * index, net, "GND", value=value)
        return board

    def test_two_resistors_are_right(self):
        self.assertEqual(found(self.board(), "CIR-01"), [])

    def test_one_pin_left_open(self):
        result = review(self.board(resistors=1), "CIR-01")
        self.assertEqual([(finding.variant, finding.severity) for finding in result.active], [("bare", "error")])
        self.assertIn("CC2", result.active[0].message())
        self.assertEqual(found(self.board(second="", resistors=1), "CIR-01"), [("CIR-01", "bare", "error")])

    def test_both_pins_on_one_resistor(self):
        self.assertEqual(found(self.board(second="CC1"), "CIR-01"), [("CIR-01", "tied", "error")])

    def test_a_wrong_value(self):
        self.assertEqual(found(self.board(value="10k"), "CIR-01"), [("CIR-01", "value", "error")])
        self.assertEqual(found(self.board(value="5k1"), "CIR-01"), [])

    def test_a_port_controller_or_a_source(self):
        board = self.board(resistors=0)
        board.part("U1", "Package_DFN_QFN:QFN-14", 30, 10, [board.pad(1, 0, 0, 0.3, 1, "CC1", name="U1-1"), board.pad(2, 1, 0, 0.3, 1, "CC2", name="U1-2"),
                                                            board.pad(3, 2, 0, 0.3, 1, "GND", name="U1-3")], "FUSB302")
        self.assertEqual(found(board, "CIR-01"), [])
        source = self.board(resistors=0)
        source.two_pads("R8", 30, 20, "CC1", "VBUS", value="56k")
        source.two_pads("R9", 30, 25, "CC2", "VBUS", value="56k")
        self.assertEqual(found(source, "CIR-01"), [])

    def test_a_plug_is_not_a_receptacle(self):
        board = BoardText(["GND", "CC1"])
        board.part("J1", "Connector_USB:USB_C_Plug_Molex", 10, 10, [board.pad("A5", 0, 0, 0.3, 1, "CC1", name="J1-A5", pin="CC1"), board.pad("B5", 1, 0, 0.3, 1, "", name="J1-B5", pin="CC2")])
        self.assertEqual(found(board, "CIR-01"), [])


class I2c(unittest.TestCase):
    def board(self, pulls=(), connector=False):
        board = BoardText(["GND", "+3V3", "I2C_SDA", "I2C_SCL"])
        for number, part in enumerate(("U1", "U2")):
            board.part(part, "Package_SO:SOIC-8", 10 + 20 * number, 10, [board.pad(1, 0, 0, 0.6, 1, "I2C_SDA", name=f"{part}-1"), board.pad(2, 1.3, 0, 0.6, 1, "I2C_SCL", name=f"{part}-2"),
                                                                         board.pad(3, 2.6, 0, 0.6, 1, "+3V3", "power_in", f"{part}-3"), board.pad(4, 3.9, 0, 0.6, 1, "GND", "power_in", f"{part}-4")])
        if connector:
            board.part("J1", "Connector_JST:JST_SH_4", 50, 10, [board.pad(1, 0, 0, 0.6, 1, "I2C_SDA", name="J1-1"), board.pad(2, 1, 0, 0.6, 1, "I2C_SCL", name="J1-2")])
        for index, (net, value) in enumerate(pulls):
            board.two_pads(f"R{index + 1}", 10 + 8 * index, 25, net, "+3V3", value=value)
        return board

    def test_missing(self):
        self.assertEqual(found(self.board(), "CIR-02"), [("CIR-02", "missing", "warning")])
        self.assertEqual(found(self.board(connector=True), "CIR-02"), [("CIR-02", "missing", "info")])         # they may stand on the other board

    def test_right(self):
        self.assertEqual(found(self.board([("I2C_SDA", "4k7"), ("I2C_SCL", "4k7")]), "CIR-02"), [])

    def test_too_strong(self):
        """3.3 V: (3.3 - 0.4) / 3 mA = 967 ohm; two resistors of 1.5 k in parallel make 750."""
        result = review(self.board([("I2C_SDA", "1k5"), ("I2C_SDA", "1k5"), ("I2C_SCL", "4k7")]), "CIR-02").active
        self.assertEqual([(finding.variant, finding.nets) for finding in result], [("strong", ["I2C_SDA"])])
        self.assertAlmostEqual(result[0].value, 0.75, places=3)
        self.assertAlmostEqual(result[0].limit, 2.9 / 3, places=3)


class CrystalsLedsAndBuses(unittest.TestCase):
    def crystal(self, values):
        board = BoardText(["GND", "XIN", "XOUT"])
        board.two_pads("Y1", 10, 10, "XIN", "XOUT", library="Crystal:Crystal_SMD_3225", value="16MHz")
        board.part("U1", "Package_SO:SOIC-8", 20, 10, [board.pad(1, 0, 0, 0.6, 1, "XIN", name="U1-1"), board.pad(2, 1.3, 0, 0.6, 1, "XOUT", name="U1-2")])
        for index, (net, value) in enumerate(zip(("XIN", "XOUT"), values)):
            if value:
                board.two_pads(f"C{index + 1}", 10 + 8 * index, 20, net, "GND", library="Capacitor_SMD:C_0402", value=value)
        return board

    def test_load_capacitors(self):
        self.assertEqual(found(self.crystal(("18pF", "18pF")), "CIR-03"), [])
        self.assertEqual(found(self.crystal(("18pF", None)), "CIR-03"), [("CIR-03", "missing", "info")])
        self.assertEqual(found(self.crystal(("18pF", "33pF")), "CIR-03"), [("CIR-03", "uneven", "info")])

    def led(self, anode, cathode, resistor=None, driver="STM32"):
        board = BoardText(["GND", "+3V3", "LED", "PIN"])
        board.two_pads("D1", 10, 10, cathode, anode, library="LED_SMD:LED_0603", value="RED LED")
        board.part("U1", "Package_SO:SOIC-8", 20, 10, [board.pad(1, 0, 0, 0.6, 1, "PIN" if resistor else "LED", name="U1-1"), board.pad(2, 1.3, 0, 0.6, 1, "GND", name="U1-2")], driver)
        if resistor:
            board.two_pads("R1", 30, 10, "PIN", "LED", value=resistor)
        return board

    def test_led_resistor(self):
        self.assertEqual(found(self.led("LED", "GND", "330R"), "CIR-04"), [])
        self.assertEqual(found(self.led("LED", "GND"), "CIR-04"), [("CIR-04", "pin", "warning")])
        self.assertEqual(found(self.led("+3V3", "GND", "330R"), "CIR-04"), [("CIR-04", "rails", "error")])
        self.assertEqual(found(self.led("LED", "GND", driver="PCA9956 LED driver"), "CIR-04"), [])

    def test_supply_pin_left_open(self):
        for net, kind, expected in (("", "power_in", [("CIR-05", "open", "error")]), ("+3V3", "power_in", []), ("", "power_in+no_connect", [])):
            board = BoardText(["GND", "+3V3"])
            board.part("U1", "Package_SO:SOIC-8", 10, 10, [board.pad(1, 0, 0, 0.6, 1, "+3V3", "power_in", "U1-1", "VDD"), board.pad(2, 1.3, 0, 0.6, 1, net, kind, "U1-2", "VDDA"),
                                                           board.pad(3, 2.6, 0, 0.6, 1, "GND", "power_in", "U1-3", "VSS")])
            board.two_pads("C1", 20, 10, "+3V3", "GND", library="Capacitor_SMD:C_0402", value="100nF")
            self.assertEqual(found(board, "CIR-05"), expected, (net, kind))

    def test_can_termination(self):
        def bus(*resistors):
            board = BoardText(["GND", "CANH", "CANL", "MID"])
            for part, library in (("J1", "Connector_JST:JST_XH_2"), ("U1", "Package_SO:SOIC-8")):
                board.part(part, library, 10 if part == "J1" else 30, 10, [board.pad(1, 0, 0, 0.6, 1, "CANH", name=f"{part}-1"), board.pad(2, 2, 0, 0.6, 1, "CANL", name=f"{part}-2")])
            for index, (first, second, value) in enumerate(resistors):
                board.two_pads(f"R{index + 1}", 20, 10 + 5 * index, first, second, value=value)
            return found(board, "CIR-06")
        self.assertEqual(bus(), [("CIR-06", "none", "info")])
        self.assertEqual(bus(("CANH", "CANL", "120R")), [])
        self.assertEqual(bus(("CANH", "MID", "60R4"), ("CANL", "MID", "60R4")), [])


class SwitchingRegulators(unittest.TestCase):
    """A motor driver with a converter inside: PVDD feeds it, VDD_SPI only its logic."""

    def board(self, distance, names=("PVDD", "VDD_SPI")):
        board = BoardText(["GND", "DCBUS", "VCC", "SW", "+5V"])
        board.part("U1", "Package_SO:TSSOP-8", 20, 20, [board.pad(number, 0, 0.65 * number, 1.2, 0.4, net, name=f"U1-{number}", pin=pin) for number, net, pin in
                                                        ((1, "DCBUS", names[0]), (2, "SW", "PH"), (3, "VCC", names[1]), (4, "GND", "GND"), (5, "GND", "GND"))], "DRV8301")
        board.two_pads("L1", 26, 21.3, "SW", "+5V", library="Inductor_SMD:L_1210", value="22uH")
        board.two_pads("C1", 20 - distance - 1, 20.65, "GND", "DCBUS", library="Capacitor_SMD:C_1210", value="10uF")
        board.two_pads("C2", 40, 21.95, "VCC", "GND", library="Capacitor_SMD:C_0603", value="100nF")
        return board

    def test_the_loop_is_measured_at_the_input_of_the_converter(self):
        self.assertEqual(found(self.board(2.0), "PWR-05"), [])                      # C2 is far from VDD_SPI, which does not matter here
        far = review(self.board(9.0), "PWR-05").active
        self.assertEqual([(finding.variant, finding.objects, round(finding.value, 2)) for finding in far], [("input", ["U1", "C1"], 9.0)])

    def test_no_guess_when_no_pin_is_named_like_an_input(self):
        self.assertEqual(found(self.board(9.0, names=("VSENSE", "VDDIO")), "PWR-05"), [])
        self.assertEqual([finding.variant for finding in review(self.board(9.0, names=("", "")), "PWR-05").active], ["input"])


class Copper(unittest.TestCase):
    """What the connectivity graph has to notice; each case is a board that is fully connected."""

    def open(self, board):
        with Folder() as folder:
            return [(net, a.identifier, b.identifier) for net, a, b in netgraph.open_connections(kicad_file.load_board(board.write(folder)))]

    def test_a_thermal_spoke_away_from_the_middle(self):
        board = BoardText(["GND"])
        board.part("U1", "Package_SO:X", 10, 10, [board.pad(1, 0, 0, 2, 4, "GND", name="U1-1")])
        board.part("U2", "Package_SO:X", 30, 10, [board.pad(1, 0, 0, 2, 4, "GND", name="U2-1")])
        # poured copper 0.5 mm away from both pads, with one spoke 0.25 mm wide at a quarter of the pads' height
        board.zone("GND", "F.Cu", [(11.5, 5), (28.5, 5), (28.5, 8.9), (29, 8.9), (29, 9.15), (28.5, 9.15), (28.5, 15), (11.5, 15), (11.5, 9.15), (11, 9.15), (11, 8.9), (11.5, 8.9)])
        self.assertEqual(self.open(board), [])

    def test_neighbouring_zones_that_meet_edge_to_edge(self):
        for edge in (15.0, 15.01, 15.03, 15.04):
            board = BoardText(["GND"])
            board.part("U1", "Package_SO:X", 10, 10, [board.pad(1, 0, 0, 2, 2, "GND", name="U1-1")])
            board.part("U2", "Package_SO:X", 10, 20, [board.pad(1, 0, 0, 2, 2, "GND", name="U2-1")])
            board.zone("GND", "F.Cu", [(5, 5), (20, 5), (20, edge), (5, edge)])
            board.zone("GND", "F.Cu", [(8, edge), (12, edge), (12, 25), (8, 25)])
            self.assertEqual(self.open(board), [], edge)

    def test_a_pour_that_runs_into_the_side_of_a_track(self):
        board = BoardText(["GND"])
        board.two_pads("R1", 10, 10, "GND", "GND", gap=6)
        board.part("U2", "Package_SO:X", 30, 20, [board.pad(1, 0, 0, 2, 2, "GND", name="U2-1")])
        board.track([(7, 10), (13, 10)], 0.3, "GND")
        board.zone("GND", "F.Cu", [(9, 10.05), (11, 10.05), (11, 18), (32, 18), (32, 22), (9, 22)])
        self.assertEqual(self.open(board), [])

    def test_and_what_is_really_open_stays_open(self):
        board = BoardText(["GND"])
        board.part("U1", "Package_SO:X", 10, 10, [board.pad(1, 0, 0, 2, 2, "GND", name="U1-1")])
        board.part("U2", "Package_SO:X", 30, 10, [board.pad(1, 0, 0, 2, 2, "GND", name="U2-1")])
        board.zone("GND", "F.Cu", [(5, 5), (19.9, 5), (19.9, 15), (5, 15)])
        board.zone("GND", "F.Cu", [(20, 5), (35, 5), (35, 15), (20, 15)])
        self.assertEqual(self.open(board), [("GND", "U1.1", "U2.1")])


class PartsWithOneName(unittest.TestCase):
    """Marks and holes placed by hand all keep the reference REF**; each must be judged by its own footprint."""

    def test_kinds_do_not_mix(self):
        board = BoardText(["GND", "A"])
        for index in range(12):
            board.two_pads(f"R{index + 1}", 5 + 4 * (index % 6), 5 + 6 * (index // 6), "A", "GND")
        for x in (3, 50):
            board.part("REF**", "Fiducial:Fiducial_1mm_Mask2mm", x, 35, [board.pad("", 0, 0, 1, 1, "", name=f"fiducial-{x}")])
        board.items.append('''  (footprint "MountingHole:MountingHole_3.2mm_M3" (layer "F.Cu") (at 40 30) (property "Reference" "REF**" (at 0 0 0) (layer "F.SilkS"))
    (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))''')
        board.track([(35, 32.5), (45, 32.5)], 0.25, "A", name="near-the-screw")
        result = review(board, "ASM-02", "ASM-07")
        self.assertEqual([finding.check for finding in result.active], ["ASM-07"])          # two fiducials are there, and the hole is a hole
        self.assertIn("REF** (40, 30)", result.active[0].message())                         # named by its place, as its name is not its own

    def test_what_a_part_called_u_really_is(self):
        """Some designers call every part with many pins U; the description a distributor gives tells what it is."""
        pads = [Pad("U1", str(number), number, 0, 0.5, 0.5, 0, "rect", "smd", ("F.Cu",)) for number in range(1, 9)]
        for description, library, kind in (("MOSFET 2P-CH 20V 2.9A CHIPFET", "Lib:1206-8", "transistor"), ("CONN RCPT 20POS 0.4MM SMD GOLD", "Lib:DF40", "connector"), ("", "Lib:CON-DF17-80F", "connector"),
                                           ("MOSFET DRIVER, half bridge", "Lib:SO8", "ic"), ("IC GATE DRVR HALF-BRIDGE", "Lib:SO8", "ic"), ("", "Lib:SO8", "ic")):
            part = Footprint("U1", "X", library, 0, 0, 0, "F", description=description, pads=pads)
            self.assertEqual(classify.component_kind(part), kind, description)

    def test_chip_sizes_in_both_worlds(self):
        for name, size in (("Resistor_SMD:R_0603_1608Metric", "0603"), ("Lib:RESC1608X06L", "0603"), ("Lib:CAPC100X50X56L25N", "0402"), ("Lib:RES0402", "0402"),
                           ("Lib:C0805", "0805"), ("Lib:SOT23-5", None)):
            self.assertEqual(classify.chip_size(name), size, name)


class Vias(unittest.TestCase):
    def test_a_via_without_a_drill_takes_that_of_its_class(self):
        board = BoardText(["GND"])
        board.items.append('  (via (at 10 10) (size 0.8) (layers "F.Cu" "B.Cu") (net 1) (uuid "00000000-0000-0000-0000-000000000001"))')
        with Folder() as folder:
            loaded = kicad_file.load_board(board.write(folder))                  # the project's Default class drills 0.3 mm
        self.assertEqual(loaded.vias[0].drill, 0.3)


class Selection(unittest.TestCase):
    def test_groups_of_checks(self):
        board = BoardText(["GND"])
        self.assertEqual({result.id for result in review(board, "PWR", "fab-01").results}, {"PWR-01", "PWR-02", "PWR-03", "PWR-04", "PWR-05", "PWR-06", "FAB-01"})
        self.assertEqual(len(review(board, "circuit").results), 6)


if __name__ == "__main__":
    unittest.main()
