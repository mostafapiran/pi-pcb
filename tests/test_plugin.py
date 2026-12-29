"""The two buttons of the KiCad plugin with a stand-in for KiCad: what they read, select and mark.

The stand-in (a small kipy module) hands over the text of a test board as KiCad's IPC API does; it checks the plugin's own
code, not KiCad.
"""
import contextlib
import io
import os
import sys
import types
import unittest
from unittest import mock

from helpers import Folder, supply_board, uid
from pi_pcb import plugin_entry
from pi_pcb.server import ReviewServer


class Message(types.SimpleNamespace):
    """As much of a protobuf message as the plugin uses: fields appear when they are touched."""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value = Items() if name == "items" else Message()
        setattr(self, name, value)
        return value

    def CopyFrom(self, other):
        self.copied = other


class Items(list):
    def add(self):
        self.append(Message())
        return self[-1]


class FakeKiCad:
    """The open editor: one board with unsaved changes."""

    def __init__(self, path, text):
        self.sent, self.selected, self.actions = [], [], []
        outer = self

        class Client:
            def send(self, command, response):
                outer.sent.append(command)

        class Board:
            document = types.SimpleNamespace(board_filename=path.name)
            client = Client()

            def get_as_string(self):
                return text

            def get_project(self):
                return types.SimpleNamespace(path=str(path.parent))

            def get_items_by_id(self, wanted):
                return [item.value for item in wanted if item.value in text]

            def clear_selection(self):
                outer.selected = []

            def add_to_selection(self, items):
                outer.selected += items

        self.board = Board()

    def modules(self):
        kicad = self

        class KiCad:
            def __init__(self, **options):
                pass

            def get_version(self):
                return "10.0.8"

            def get_board(self):
                return kicad.board

            def run_action(self, name):
                kicad.actions.append(name)

        commands = types.ModuleType("kipy.proto.board.board_commands_pb2")
        commands.DRS_ERROR, commands.DRS_WARNING, commands.InjectDrcError, commands.InjectDrcErrorResponse = "error", "warning", Message, object
        base = types.ModuleType("kipy.proto.common.types.base_types_pb2")
        base.KIID = Message
        table = {name: types.ModuleType(name) for name in ("kipy", "kipy.proto", "kipy.proto.board", "kipy.proto.common", "kipy.proto.common.types")}
        table["kipy"].KiCad = KiCad
        table["kipy.proto.board"].board_commands_pb2 = commands
        table["kipy.proto.common.types"].base_types_pb2 = base
        return {**table, commands.__name__: commands, base.__name__: base}


class Buttons(unittest.TestCase):
    @contextlib.contextmanager
    def editor(self):
        """KiCad with the supply board open; its +5V has a 0.3 mm neck and is declared for 1.6 A."""
        with Folder() as folder:
            board = supply_board()
            path = board.write(folder, "demo")
            (folder / "pi-pcb.json").write_text('{"schema": "pi-pcb/profile/1", "fab": "jlcpcb-2layer", "nets": {"+5V": {"current": 1.6}}}', encoding="utf-8")
            board.two_pads("R9", 20, 5, "+5V", "GND")                             # not saved yet
            kicad = FakeKiCad(path, board.text())
            with mock.patch.dict(sys.modules, kicad.modules()), mock.patch.dict(os.environ, {"PI_PCB_NO_BROWSER": "1"}), contextlib.redirect_stdout(io.StringIO()):
                yield kicad

    def test_markers(self):
        with self.editor() as kicad:
            self.assertEqual(plugin_entry.markers(), 0)
        by_text = {command.message: command for command in kicad.sent}
        narrow = next(command for text, command in by_text.items() if "PWR-01" in text)
        self.assertEqual(narrow.severity, "error")
        self.assertEqual((narrow.position.x_nm, narrow.position.y_nm), (20_000_000, 20_000_000))
        self.assertIn(uid("neck-0"), [item.value for item in narrow.items])
        self.assertTrue(all(command.severity == "warning" for text, command in by_text.items() if "(hint)" in text))

    def test_review_and_what_the_page_can_ask(self):
        servers = []
        with self.editor() as kicad, mock.patch.object(ReviewServer, "serve", lambda server, open_browser=True: servers.append((server, open_browser)) or 0):
            self.assertEqual(plugin_entry.review(), 0)
            server, opened = servers[0]
            self.assertFalse(opened)
            board = server.review.board
            self.assertEqual((board.name, board.source, board.editor, board.has_project), ("demo", "live: demo.kicad_pcb", "kicad", True))
            self.assertIn("R9", board.footprint_by_reference)                      # the change that is not in the file
            self.assertTrue(server.live_info()["kicad"])
            finding = next(finding for finding in server.review.active if finding.check == "PWR-01")
            self.assertEqual(server.answer("/select", {"items": finding.items}), {"selected": 1})
            self.assertEqual((kicad.selected, kicad.actions), ([uid("neck-0")], ["common.Control.zoomFitSelection"]))
            self.assertGreaterEqual(server.answer("/mark", {})["markers"], 2)
            again = server.answer("/review", {"profile": {"schema": "pi-pcb/profile/1", "nets": {"+5V": {"current": 0.5}}}})
            self.assertNotIn("PWR-01", [entry["check"] for entry in again["review"]["findings"]])
            server.httpd.server_close()

    def test_without_an_open_board(self):
        errors = io.StringIO()
        with Folder() as place, self.editor(), contextlib.redirect_stderr(errors):
            with mock.patch.object(sys.modules["kipy"].KiCad, "get_board", side_effect=RuntimeError("no board")), mock.patch("tempfile.gettempdir", return_value=str(place)):
                self.assertEqual(plugin_entry.review(), 1)
            self.assertIn("No board is open", (place / "pi-pcb-error.html").read_text(encoding="utf-8"))
        self.assertIn("No board is open", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
