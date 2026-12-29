"""What other programs see: the published data, reports, the MCP server, the page server and the KiCad package."""
import json
import os
import re
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from helpers import ROOT, Folder, supply_board, voltage_board
from pi_pcb import engine, kicad_file, knowledge, mcp_server, report
from pi_pcb import profile as profile_module
from pi_pcb.server import ReviewServer

PLACEHOLDER = re.compile(r"{(\w+)}")
LIBRARY = ROOT / "database" / "pcb_knowledge.sqlite"


class PublishedData(unittest.TestCase):
    """checks.json, limits.json and fabs.json are what the package ships; they must agree with each other."""

    def test_both_languages_say_the_same(self):
        for check in knowledge.checks().values():
            for field in ("title", "why", "fix"):
                self.assertTrue(check[field]["en"] and check[field]["fa"], f"{check['id']} {field}")
            for variant, text in check["messages"].items():
                self.assertEqual(set(PLACEHOLDER.findall(text["en"])), set(PLACEHOLDER.findall(text["fa"])), f"{check['id']}/{variant}")

    def test_every_check_is_implemented_and_named_limits_exist(self):
        engine._load_checks()
        limits = knowledge.limits()
        for identifier, check in knowledge.checks().items():
            self.assertIn(identifier, engine.REGISTRY)
            self.assertIn(check["category"], knowledge.categories())
            for key in check["limits"]:
                self.assertIn(key, limits, identifier)

    def test_every_limit_names_its_source(self):
        for key, entry in knowledge.limits().items():
            source = entry["source"]
            self.assertTrue(source["document"] and source["locator"], key)
            self.assertIn(source["access"], ("primary, free to read", "secondary", "engineering"), key)

    def test_manufacturer_tables(self):
        for key, fab in knowledge.fabs().items():
            rows = [row["up_to_um"] for row in fab["copper"]]
            self.assertEqual(rows, sorted(rows), key)
            self.assertTrue(all(row["track"] > 0 and row["space"] > 0 for row in fab["copper"]), key)
            self.assertTrue(fab["source"] and fab["read_on"], key)


class Reports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        board = voltage_board()
        board.nets["</script><b>x</b>"] = len(board.nets)            # a hostile net name must not end the page's script
        board.two_pads("R9", 50, 35, "</script><b>x</b>", "GND", 4)
        with Folder() as folder:
            cls.board = kicad_file.load_board(board.write(folder))
        cls.review = engine.run(cls.board, profile_module.Profile())

    def test_json_for_programs(self):
        data = json.loads(report.to_json(self.review))
        self.assertEqual(data["schema"], "pi-pcb/review/1")
        self.assertEqual(len(data["checks"]), len(knowledge.checks()))
        self.assertTrue(all(set(finding["message"]) == {"en", "fa"} for finding in data["findings"]))

    def test_page_is_self_contained_and_safe(self):
        page = report.page(self.review)
        self.assertEqual(page.count("</script>"), 1)
        self.assertNotIn("__DATA__", page)
        self.assertNotIn("http://", page.split("<script>")[0])

    def test_persian_markdown_isolates_latin_runs(self):
        text = report.to_markdown(self.review, "fa")
        self.assertIn("\u2066", text)
        self.assertEqual(report.isolate("بین (H1، via +5V) است"), "بین \u2066(H1، via +5V)\u2069 است")
        self.assertEqual(report.isolate("در Board Setup."), "در \u2066Board Setup\u2069.")
        self.assertEqual(report.isolate("نزدیک‌ترین <0.001 میلی‌متر"), "نزدیک‌ترین \u2066<0.001\u2069 میلی‌متر")


def call(method, params=None, identifier=1):
    return mcp_server.handle({"jsonrpc": "2.0", "id": identifier, "method": method, "params": params or {}})


class Mcp(unittest.TestCase):
    def test_both_protocol_eras(self):
        answer = call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}})
        self.assertEqual(answer["result"]["protocolVersion"], "2025-06-18")
        modern = {"_meta": {mcp_server.VERSION_KEY: "2026-07-28"}}
        answer = call("server/discover", modern)
        self.assertIn("2026-07-28", answer["result"]["supportedVersions"])
        self.assertEqual(call("tools/list", {"_meta": {mcp_server.VERSION_KEY: "1999-01-01"}})["error"]["code"], -32022)
        self.assertIsNone(mcp_server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))

    def test_tools(self):
        names = [tool["name"] for tool in call("tools/list")["result"]["tools"]]
        for name in ("review_board", "kicad_rules", "search_knowledge", "get_rule", "get_standard", "calculate"):
            self.assertIn(name, names)
        with Folder() as folder:
            path = supply_board().write(folder)
            answer = call("tools/call", {"name": "review_board", "arguments": {"path": str(path), "profile": {"nets": {"+5V": {"current": 1.2}}}}})
        result = answer["result"]
        self.assertFalse(result["isError"])
        self.assertEqual(result["structuredContent"]["verdict"], "hold")
        self.assertIn("PWR-01", [finding["check"] for finding in result["structuredContent"]["findings"]])

    def test_errors_the_agent_can_correct(self):
        self.assertTrue(call("tools/call", {"name": "review_board", "arguments": {}})["result"]["isError"])
        self.assertTrue(call("tools/call", {"name": "review_board", "arguments": {"path": "C:/no/such.kicad_pcb"}})["result"]["isError"])
        self.assertTrue(call("tools/call", {"name": "calculate", "arguments": {"name": "nothing"}})["result"]["isError"])
        self.assertEqual(call("tools/call", {"name": "nothing"})["error"]["code"], -32602)
        self.assertEqual(call("nothing/here")["error"]["code"], -32601)

    def test_as_a_process_on_stdio(self):
        lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                 {"jsonrpc": "2.0", "method": "notifications/initialized"},
                 {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "calculate", "arguments": {"name": "creepage", "inputs": {"voltage_rms": 230}}}}]
        text = "".join(json.dumps(line) + "\n" for line in lines)
        result = subprocess.run([sys.executable, str(ROOT / "tools" / "run.py"), "mcp"], input=text.encode("utf-8"), capture_output=True, timeout=120)
        answers = [json.loads(line) for line in result.stdout.decode("utf-8").splitlines() if line.strip()]
        self.assertEqual([answer["id"] for answer in answers], [1, 2])
        self.assertEqual(answers[1]["result"]["structuredContent"]["result"], 1.0)


class PageServer(unittest.TestCase):
    def test_token_review_and_profile(self):
        with Folder() as folder:
            path = supply_board().write(folder)
            (folder / "pi-pcb.json").write_text(json.dumps({"schema": profile_module.SCHEMA, "waivers": [{"check": "ASM-02", "reason": "hand built"}]}), encoding="utf-8")
            from pi_pcb import session
            board = kicad_file.load_board(path)
            server = ReviewServer(lambda: kicad_file.load_board(path), session.load_profile(board))
            server.run_review()
            thread = threading.Thread(target=server.httpd.serve_forever, daemon=True)
            thread.start()
            try:
                def post(route, body, token=server.token):
                    request = urllib.request.Request(server.base + route, json.dumps(body).encode(), {"Content-Type": "application/json", "X-Pi-PCB-Token": token})
                    try:
                        with urllib.request.urlopen(request, timeout=60) as answer:
                            return answer.status, json.loads(answer.read())
                    except urllib.error.HTTPError as error:
                        with error:
                            return error.code, json.loads(error.read())

                with urllib.request.urlopen(f"{server.base}/{server.token}", timeout=60) as answer:
                    self.assertEqual(answer.status, 200)
                self.assertEqual(post("/review", {}, token="wrong")[0], 403)
                status, data = post("/review", {"profile": {"schema": profile_module.SCHEMA, "nets": {"+5V": {"current": 1.2}}}})
                self.assertEqual(status, 200)
                self.assertIn("PWR-01", [finding["check"] for finding in data["review"]["findings"]])
                self.assertEqual(post("/review", {"profile": {"wrong": 1}})[0], 400)
                status, data = post("/save-profile", {"profile": {"schema": profile_module.SCHEMA, "nets": {"+5V": {"current": 1.2}}}})
                saved = json.loads((folder / "pi-pcb.json").read_text(encoding="utf-8"))
                self.assertEqual(saved["waivers"][0]["reason"], "hand built")           # the page does not edit waivers, so they stay
                self.assertTrue((folder / "pi-pcb.json.bak").exists())
            finally:
                server.httpd.shutdown()
                server.httpd.server_close()


    def test_serve_takes_the_same_options_as_review(self):
        from unittest import mock
        from pi_pcb import cli
        served = []
        with Folder() as folder, mock.patch.object(ReviewServer, "serve", lambda server, open_browser=True: served.append((server, open_browser)) or 0):
            path = supply_board().write(folder)
            self.assertEqual(cli.main(["serve", str(path), "--lang", "fa", "--fab", "oshpark-2layer", "--no-browser"]), 0)
        server, opened = served[0]
        server.httpd.server_close()
        self.assertEqual((server.review.profile.language, server.review.profile.fab, opened), ("fa", "oshpark-2layer", False))


class Knowledge(unittest.TestCase):
    def test_search_without_the_library(self):
        previous = os.environ.get("PI_PCB_LIBRARY")
        os.environ["PI_PCB_LIBRARY"] = str(ROOT / "no-library-here.sqlite")
        try:
            self.assertIsNone(knowledge.library_path())
            found = knowledge.search("via in pad")
            self.assertEqual(found[0]["id"], "FAB-09")
            self.assertTrue(all(entry["kind"] == "check" for entry in found))
            self.assertEqual(knowledge.search("خازن دکوپلینگ")[0]["id"], "PWR-03")
            self.assertIsNone(knowledge.rule("P08"))
        finally:
            if previous is None:
                del os.environ["PI_PCB_LIBRARY"]
            else:
                os.environ["PI_PCB_LIBRARY"] = previous

    @unittest.skipUnless(LIBRARY.exists(), "the local library is not built (tools/build_database.py)")
    def test_search_in_the_library(self):
        self.assertEqual(knowledge.search("P08")[0]["id"], "P08")
        record = knowledge.rule("p08")
        self.assertIn("ECSS-Q-ST-70-12", [entry["standard_code"] for entry in record["compared_with_standard"]])
        self.assertIn("PWR-04", record["checks"])
        self.assertEqual(knowledge.standard("IPC-2221B")["edition"], "C")
        self.assertTrue(knowledge.clause("ECSS-Q-ST-70-12_1200041")["text"].startswith("a."))
        kinds = {entry["kind"] for entry in knowledge.search("حریم آنتن", 10)}
        self.assertIn("check", kinds)


@unittest.skipUnless(LIBRARY.exists(), "the local library is not built (tools/build_database.py)")
class Library(unittest.TestCase):
    def setUp(self):
        import sqlite3
        self.connection = sqlite3.connect(f"file:{LIBRARY.as_posix()}?mode=ro", uri=True)

    def tearDown(self):
        self.connection.close()

    def one(self, sql):
        return self.connection.execute(sql).fetchone()[0]

    def test_complete_and_consistent(self):
        self.assertEqual(self.connection.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(self.one("SELECT COUNT(*) FROM rule"), 2001)
        self.assertEqual(self.one("SELECT COUNT(*) FROM guide"), 184)
        self.assertEqual(self.one("SELECT COUNT(*) FROM failure_case"), 512)
        self.assertEqual(self.one("SELECT COUNT(*) FROM recalculation WHERE result <> 'agrees'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM alignment a WHERE NOT EXISTS (SELECT 1 FROM standard s WHERE s.code = a.standard_code)"), 0)

    def test_outdated_references_are_flagged(self):
        codes = {row[0] for row in self.connection.execute("SELECT code FROM v_outdated_reference")}
        self.assertTrue({"IPC-7351", "IEC 60950-1", "IPC-2152"} <= codes)

    def test_the_superseded_current_formula_is_recorded(self):
        self.assertEqual(self.one("SELECT result FROM alignment WHERE subject = 'trace_width'"), "differs: superseded method")


class Package(unittest.TestCase):
    def setUp(self):
        import build_package
        self.build = build_package
        self.settings = build_package.config()
        self.files = build_package.archive_files(self.settings, build_package.version())

    def test_ready_for_kicad(self):
        self.assertEqual(self.build.problems(self.settings, self.files, release=False), [])
        manifest = json.loads(self.files["plugins/plugin.json"])
        self.assertEqual(manifest["identifier"], self.settings["identifier"])
        self.assertEqual({action["entrypoint"] for action in manifest["actions"]}, {"review.py", "markers.py"})
        self.assertNotIn("download_sha256", json.dumps(json.loads(self.files["metadata.json"])))
        self.assertIn("plugins/pi_pcb/data/checks.json", self.files)
        self.assertFalse([name for name in self.files if "database" in name or name.startswith("plugins/pi_pcb/__pycache__")])

    def test_same_sources_give_the_same_archive(self):
        with Folder() as folder:
            first = self.build.write_archive(self.files, folder / "a.zip")
            second = self.build.write_archive(self.build.archive_files(self.settings, self.build.version()), folder / "b.zip")
        self.assertEqual(first, second)
        import io
        import zipfile
        with zipfile.ZipFile(io.BytesIO(first)) as archive:
            for entry in archive.infolist():                                   # nothing in it depends on the computer
                self.assertEqual((entry.compress_type, entry.create_system, entry.date_time), (zipfile.ZIP_STORED, 3, (2026, 1, 1, 0, 0, 0)))
                if entry.filename.endswith(self.build.TEXT):
                    self.assertNotIn(b"\r\n", archive.read(entry), entry.filename)

    def test_figures_of_the_entry_for_kicads_repository(self):
        """KiCad's validator downloads the archive and compares: the SHA-256, its size, and the sizes of all files in it."""
        import contextlib
        import hashlib
        import io
        import zipfile
        with Folder() as folder, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.build.main(["--output", str(folder)]), 0)
            archive = next(folder.glob("*.zip"))
            entry = json.loads(next(folder.glob("*-metadata.json")).read_text(encoding="utf-8"))["versions"][0]
            self.assertEqual(entry["download_sha256"], hashlib.sha256(archive.read_bytes()).hexdigest())
            self.assertEqual(entry["download_size"], archive.stat().st_size)
            with zipfile.ZipFile(archive) as opened:
                self.assertEqual(entry["install_size"], sum(item.file_size for item in opened.infolist()))
                self.assertNotIn("download_url", json.loads(opened.read("metadata.json"))["versions"][0])
            self.assertTrue(entry["download_url"].endswith("/" + archive.name))

    def test_schema_check_finds_mistakes(self):
        import schema_check
        schema = schema_check.kicad_schema("api.v1.schema.json")
        if schema is None:
            self.skipTest("KiCad's schemas are not installed")
        broken = {"identifier": "1bad", "name": "x", "description": "y", "runtime": {"type": "java"}}
        found = "\n".join(schema_check.errors(broken, schema))
        self.assertIn("'actions' is missing", found)
        self.assertIn("does not match", found)
        self.assertIn("is not one of", found)

    def test_schema_keywords(self):
        import schema_check
        schema = {"type": "object", "minProperties": 1, "properties": {"name": {"type": "string", "minLength": 2, "maxLength": 4}, "count": {"type": "integer", "minimum": 1, "maximum": 3},
                                                                       "list": {"type": "array", "minItems": 1, "maxItems": 2}}}
        self.assertEqual(schema_check.errors({"name": "abc", "count": 2, "list": [1]}, schema), [])
        self.assertEqual(len(schema_check.errors({"name": "a", "count": 4, "list": [1, 2, 3]}, schema)), 3)
        self.assertEqual(len(schema_check.errors({"name": "abcde", "count": 0, "list": []}, schema)), 3)
        self.assertEqual(len(schema_check.errors({}, schema)), 1)
        self.assertIn("does not know", schema_check.errors(1, {"oneOf": []})[0])        # a newer schema must not pass by accident

    @unittest.skipUnless(LIBRARY.exists(), "the local library is not built")
    def test_guard_against_quoting_the_collections(self):
        import sqlite3
        connection = sqlite3.connect(f"file:{LIBRARY.as_posix()}?mode=ro", uri=True)
        body = connection.execute("SELECT body_plain FROM rule WHERE id = 'S04'").fetchone()[0]
        connection.close()
        files = dict(self.files)
        files["plugins/notes.md"] = body.encode("utf-8")
        self.assertIn("plugins/notes.md", self.build.quoted_sentences(files))
        self.assertEqual(self.build.quoted_sentences(self.files), {})


class Repository(unittest.TestCase):
    """Pi PCB's own repository for the Plugin and Content Manager (tools/build_repository.py)."""

    def setUp(self):
        import build_package
        import build_repository
        self.tool = build_repository
        settings = build_package.config()
        self.base_url = settings["pcm_repository_url"]
        self.maintainer = {"name": settings["author"]["name"], "contact": settings["author"]["contact"]}
        self.icon = (ROOT / "packaging" / "icon.png").read_bytes()
        self.metadata = build_package.package_metadata(settings, "0.1.1")

    def release(self, number, archive=b"archive"):
        metadata = json.loads(json.dumps(self.metadata))
        metadata["versions"][0].update(version=number, download_url=f"https://example.invalid/pi-pcb-{number}-kicad.zip",
                                       download_sha256=self.tool.sha256(archive), download_size=len(archive), install_size=10)
        return metadata

    def build(self, folder, number, now, archive=b"archive"):
        return self.tool.build(self.release(number, archive), self.icon, folder, self.base_url, self.maintainer, now=now)

    def test_files_agree_with_each_other_and_with_kicads_schemas(self):
        with Folder() as folder:
            repository = self.build(folder, "0.1.1", now=1798550000)
            self.assertEqual(self.tool.problems(folder), [])
            digest = self.tool.sha256((folder / "packages.json").read_bytes())
            self.assertEqual(repository["packages"]["url"], f"{self.base_url}packages.json?sha256={digest}")
            self.assertRegex(repository["resources"]["update_time_utc"], r"^2026-12-29 \d\d:\d\d:\d\d$")

    def test_versions_add_up_and_the_time_moves_only_with_a_change(self):
        with Folder() as folder:
            self.build(folder, "0.1.1", now=1000)
            again = self.build(folder, "0.1.1", now=2000)
            self.assertEqual(again["packages"]["update_timestamp"], 1000)
            later = self.build(folder, "0.2.0", now=3000, archive=b"another archive")
            self.assertEqual((later["packages"]["update_timestamp"], later["resources"]["update_timestamp"]), (3000, 1000))
            package = json.loads((folder / "packages.json").read_text(encoding="utf-8"))["packages"][0]
            self.assertEqual([entry["version"] for entry in package["versions"]], ["0.1.1", "0.2.0"])

    def test_a_file_that_changed_afterwards_is_found(self):
        with Folder() as folder:
            self.build(folder, "0.1.1", now=1000)
            (folder / "packages.json").write_bytes(b'{"packages": []}\n')
            self.assertTrue(any("SHA-256" in line for line in self.tool.problems(folder)))


class KiCadMarkers(unittest.TestCase):
    """What the design rules window shows; found by running the plugin in KiCad 10.0.8."""

    def test_hints_go_in_as_warnings(self):
        from pi_pcb.kicad_live import marker_kind
        # KiCad files every marker that is not a warning under errors
        self.assertEqual([marker_kind(severity) for severity in ("safety", "error", "warning", "info")],
                         ["error", "error", "warning", "warning"])

    def test_hints_are_labelled(self):
        from types import SimpleNamespace
        from pi_pcb.kicad_live import marker_message
        hint = SimpleNamespace(check="SIG-03", severity="info", message=lambda language: "Return path.")
        error = SimpleNamespace(check="FAB-05", severity="error", message=lambda language: "Holes too close.")
        self.assertEqual(marker_message(hint), "Pi PCB SIG-03 (hint): Return path.")
        self.assertEqual(marker_message(error), "Pi PCB FAB-05: Holes too close.")

    def test_tiny_figures_stay_readable(self):
        self.assertEqual(engine.number(0.0005), "<0.001")
        self.assertEqual(engine.number(-0.0005), ">-0.001")
        self.assertEqual(engine.number(0.1524), "0.152")
        self.assertEqual(engine.number(12.0), "12")
        self.assertEqual(engine.number(0), "0")


if __name__ == "__main__":
    unittest.main()
