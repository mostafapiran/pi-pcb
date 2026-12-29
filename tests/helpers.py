"""Small KiCad boards written as text, for tests whose answer can be worked out by hand.

    run tests:  "C:/Program Files/KiCad/10.0/bin/python.exe" -m unittest discover -s tests -v
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:                 # KiCad's Python ignores PYTHONPATH
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

_NAMESPACE = uuid.UUID("5f0c4e5e-55b4-4f62-9d0a-3c7a2a1e9b10")


def uid(name):
    """A real UUID that stays the same for the same name, so tests can refer to items by name."""
    return str(uuid.uuid5(_NAMESPACE, name))


class BoardText:
    """Builds a two-layer .kicad_pcb with a rectangular outline. Lengths in mm."""

    def __init__(self, nets, size=(60.0, 40.0), thickness=1.6, stackup=None):
        """stackup: (insulation in mm, relative permittivity) between the two copper layers; None leaves it out of the file."""
        self.nets = {"": 0}
        for name in nets:
            self.nets[name] = len(self.nets)
        self.size, self.thickness, self.stackup = size, thickness, stackup
        self.items = []

    def _net(self, name):
        return f'(net {self.nets[name]} "{name}")'

    def pad(self, number, x, y, width, height, net, pin_type="passive", name="", pin=""):
        return (f'    (pad "{number}" smd rect (at {x} {y}) (size {width} {height}) (layers "F.Cu" "F.Mask" "F.Paste") '
                f'{self._net(net) if net else ""} (pinfunction "{pin}") (pintype "{pin_type}") (uuid "{uid(name or number)}"))')

    def part(self, reference, library, x, y, pads, value=""):
        self.items.append(f'''  (footprint "{library}" (layer "F.Cu") (uuid "{uid(reference)}") (at {x} {y})
    (property "Reference" "{reference}" (at 0 -2 0) (layer "F.SilkS") (uuid "{uid(reference + '-r')}") (effects (font (size 1 1) (thickness 0.15))))
    (property "Value" "{value or reference}" (at 0 2 0) (layer "F.Fab") (uuid "{uid(reference + '-v')}") (effects (font (size 1 1) (thickness 0.15))))
    (attr smd)
''' + "\n".join(pads) + "\n  )")

    def two_pads(self, reference, x, y, first, second, gap=2.0, library="Resistor_SMD:R_0805", value="1k"):
        self.part(reference, library, x, y, [self.pad(1, -gap / 2, 0, 0.8, 0.8, first, name=f"{reference}-1"),
                                             self.pad(2, gap / 2, 0, 0.8, 0.8, second, name=f"{reference}-2")], value)

    def track(self, points, width, net, layer="F.Cu", name=""):
        """A chain of segments through the points; the segments are named name-0, name-1, ..."""
        for index, (start, end) in enumerate(zip(points, points[1:])):
            self.items.append(f'  (segment (start {start[0]} {start[1]}) (end {end[0]} {end[1]}) (width {width}) (layer "{layer}") '
                              f'(net {self.nets[net]}) (uuid "{uid(f"{name or net}-{index}")}"))')

    def via(self, x, y, net, size=0.6, drill=0.3, name=""):
        self.items.append(f'  (via (at {x} {y}) (size {size}) (drill {drill}) (layers "F.Cu" "B.Cu") (net {self.nets[net]}) (uuid "{uid(name or f"via-{x}-{y}")}"))')

    def zone(self, net, layer, outline, name=""):
        """A zone filled to its outline."""
        points = " ".join(f"(xy {x} {y})" for x, y in outline)
        self.items.append(f'  (zone {self._net(net)} (net_name "{net}") (layer "{layer}") (uuid "{uid(name or f"zone-{len(self.items)}")}") (connect_pads yes (clearance 0.2)) '
                          f'(min_thickness 0.2) (fill yes) (polygon (pts {points})) (filled_polygon (layer "{layer}") (pts {points})))')

    def _stackup(self):
        if not self.stackup:
            return ""
        height, epsilon = self.stackup
        return (f'(stackup (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness {height}) (material "FR4") (epsilon_r {epsilon})) '
                f'(layer "B.Cu" (type "copper") (thickness 0.035)))')

    def text(self):
        nets = " ".join(f'(net {number} "{name}")' for name, number in self.nets.items())
        return f'''(kicad_pcb (version 20241229) (generator "pi-pcb-test") (generator_version "9.0")
  (general (thickness {self.thickness}) (legacy_teardrops no))
  (paper "A4")
  (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (25 "Edge.Cuts" user) (5 "F.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user))
  (setup {self._stackup()} (pad_to_mask_clearance 0))
  {nets}
{chr(10).join(self.items)}
  (gr_rect (start 0 0) (end {self.size[0]} {self.size[1]}) (stroke (width 0.1) (type default)) (fill no) (layer "Edge.Cuts") (uuid "{uid('outline')}"))
)
'''

    def write(self, folder, name="test", clearance=0.2):
        """Board and project files in folder; returns the board path."""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.kicad_pcb").write_text(self.text(), encoding="utf-8")
        project = {"board": {"design_settings": {"rules": {"min_clearance": 0.1}}}, "meta": {"filename": f"{name}.kicad_pro", "version": 1},
                   "net_settings": {"classes": [{"name": "Default", "clearance": clearance, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3}]}}
        import json
        (folder / f"{name}.kicad_pro").write_text(json.dumps(project), encoding="utf-8")
        return folder / f"{name}.kicad_pcb"


def supply_board():
    """+5V from inductor L1 to the supply pin of U1: 2 mm track, a 0.3 mm neck of 10 mm, two vias, B.Cu, one via back.

    By hand (IPC-2152 fit, 35 µm outer copper, 10 °C): the neck carries 1.05 A, one 0.3 mm via 1.52 A.
    """
    board = BoardText(["GND", "+5V", "VIN"])
    board.part("L1", "Inductor_SMD:L_1210", 5, 20, [board.pad(1, -1.5, 0, 1, 2, "VIN", name="L1-1"), board.pad(2, 1.5, 0, 1, 2, "+5V", name="L1-2")], "4u7")
    board.part("U1", "Package_SO:SOIC-8", 50, 20, [board.pad(8, 0, 0, 1, 2, "+5V", "power_in", "U1-8"), board.pad(4, 3, 0, 1, 2, "GND", "power_in", "U1-4")], "LOAD")
    board.track([(6.5, 20), (20, 20)], 2.0, "+5V", name="wide-1")
    board.track([(20, 20), (30, 20)], 0.3, "+5V", name="neck")
    board.track([(30, 20), (40, 20)], 2.0, "+5V", name="wide-2")
    board.via(40, 20, "+5V", name="via-1")
    board.via(40, 21, "+5V", name="via-2")
    board.track([(40, 20), (40, 21)], 2.0, "+5V", name="join-front")
    board.track([(40, 20), (40, 21)], 2.0, "+5V", layer="B.Cu", name="join-back")
    board.track([(40, 20), (45, 20)], 2.0, "+5V", layer="B.Cu", name="back")
    board.via(45, 20, "+5V", name="via-3")
    board.track([(45, 20), (50, 20)], 2.0, "+5V", name="wide-3")
    return board


def voltage_board():
    """+60V beside GND and mains AC_L beside AC_N at 0.2 to 0.5 mm, and a USB pair whose halves differ by 6 mm."""
    board = BoardText(["GND", "+60V", "AC_L", "AC_N", "/USB_D+", "/USB_D-"])
    board.two_pads("R1", 10, 10, "+60V", "GND", 8)
    board.two_pads("R2", 30, 10, "GND", "+60V", 8)                  # mirrored, so the two paths nest instead of crossing
    board.track([(6, 10), (6, 5), (34, 5), (34, 10)], 0.3, "+60V", name="hv")
    board.track([(14, 10), (14, 5.5), (26, 5.5), (26, 10)], 0.3, "GND", name="gnd")      # 0.2 mm from +60V
    board.two_pads("R3", 10, 30, "AC_L", "AC_N", 8)
    board.two_pads("R4", 40, 30, "AC_N", "AC_L", 8)
    board.track([(6, 30), (6, 25), (44, 25), (44, 30)], 0.3, "AC_L", name="line")
    board.track([(14, 30), (14, 25.8), (36, 25.8), (36, 30)], 0.3, "AC_N", name="neutral")    # 0.5 mm from AC_L
    board.part("J1", "Connector_USB:USB", 5, 15, [board.pad(1, 0, 0, 0.6, 0.4, "/USB_D+", name="J1-1"), board.pad(2, 0, 1, 0.6, 0.4, "/USB_D-", name="J1-2")], "USB")
    board.part("U1", "Package_SO:SOIC-8", 45, 15, [board.pad(1, 0, 0, 0.6, 0.4, "/USB_D+", name="U1-1"), board.pad(2, 0, 1, 0.6, 0.4, "/USB_D-", name="U1-2")], "PHY")
    board.track([(5, 15), (45, 15)], 0.2, "/USB_D+", name="dp")
    board.track([(5, 16), (20, 16), (20, 19), (23, 19), (23, 16), (45, 16)], 0.2, "/USB_D-", name="dn")
    return board


def fabrication_board():
    """A 0.08 mm track (too thin for JLCPCB), a 0.15 mm track 0.1 mm from the edge, and a sound 0.25 mm track."""
    board = BoardText(["GND", "A", "B", "C"])
    board.two_pads("R1", 10, 20, "A", "GND", 4)
    board.two_pads("R2", 30, 20, "A", "GND", 4)
    board.track([(8, 20), (28, 20)], 0.08, "A", name="thin")
    board.two_pads("R3", 10, 30, "B", "GND", 4)
    board.track([(8, 30), (8, 39.825), (12, 39.825)], 0.15, "B", name="edge")
    board.two_pads("R4", 10, 10, "C", "GND", 4)
    board.two_pads("R5", 30, 10, "C", "GND", 4)
    board.track([(8, 10), (28, 10)], 0.25, "C", name="sound")
    return board


class Folder:
    """A temporary folder that is removed afterwards."""

    def __enter__(self):
        self.path = Path(tempfile.mkdtemp(prefix="pi-pcb-test-"))
        return self.path

    def __exit__(self, *exception):
        shutil.rmtree(self.path, ignore_errors=True)
