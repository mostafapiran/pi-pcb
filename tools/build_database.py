"""Build the local knowledge library from the two source collections, the free standards and Pi PCB's own data.

    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/build_database.py

Reads   sources/PCB-Design-Rules-main, sources/untangler-main, sources/standards/*-clauses.json,
        database/curated/*.json and src/pi_pcb/data/*.json
Writes  database/pcb_knowledge.sqlite, database/export/*.jsonl and *.csv, database/standards-alignment.md

The result quotes the collections, which carry no licence: it stays on this computer.
Standard library only, Python 3.9 or later.
"""
from __future__ import annotations

import ast
import csv
import hashlib
import importlib.util
import json
import math
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import alignment_report  # noqa: E402
import library_text  # noqa: E402
import standards_list  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "sources" / "PCB-Design-Rules-main"
UNTANGLER = ROOT / "sources" / "untangler-main"
STANDARDS = ROOT / "sources" / "standards"
DATABASE = ROOT / "database"
CURATED = DATABASE / "curated"
DATA = ROOT / "src" / "pi_pcb" / "data"
SCHEMA_VERSION = "1"

RULE_HEADING = re.compile(r"^### ([A-Z]{1,4}\d{2,3}) · (.+)$", re.M)
RULE_ID = re.compile(r"\b([A-Z]{1,4}\d{2,3})\b")
NO_LICENCE = "none stated in the repository; ask the author before publishing any of it"


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


def read_json(path):
    return json.loads(read(path))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def language(text):
    return "fa" if re.search(r"[\u0600-\u06ff]", text) else "en"


def persian(text):
    """One form of the Persian letters and no half spaces, as the search expects (see pi_pcb.knowledge.normal)."""
    return text.replace("\u064a", "\u06cc").replace("\u0643", "\u06a9").replace("\u200c", " ")


class Library:
    """Rows collected per table, written in one go."""

    def __init__(self):
        self.tables = {}

    def add(self, table, **row):
        self.tables.setdefault(table, []).append(row)

    def rows(self, table):
        return self.tables.get(table, [])

    def write(self, connection):
        for table, rows in self.tables.items():
            columns = list(rows[0])
            for row in rows:
                if list(row) != columns:
                    raise ValueError(f"{table}: a row has other columns: {sorted(set(row) ^ set(columns))}")
            sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})"
            connection.executemany(sql, [tuple(row.values()) for row in rows])


# ---- PCB-Design-Rules -----------------------------------------------------------------------------

def guide_rules(text):
    """[(rule id, title, body)] of one guide."""
    headings = list(RULE_HEADING.finditer(text))
    found = []
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        body = text[heading.end():end]
        cut = re.search(r"^## ", body, re.M)
        found.append((heading.group(1), heading.group(2).strip(), (body[:cut.start()] if cut else body).strip()))
    return found


def add_guides(library):
    """Guides, rules and the words that lead to them. Returns {rule id: guide id}, {guide id: text}."""
    catalog = read_json(RULES / "catalog.json")
    vocabulary = read_json(RULES / "vocabulary.json")["tasks"]
    index = {row["Rule"]: row for row in csv.DictReader(read(RULES / "Reference" / "Rule-Index.csv").splitlines())}
    names_fa = read_json(CURATED / "groups.json")["groups"]
    groups = {}
    texts = {}
    copies = {}
    for guide in catalog["guides"]:
        if guide["group"] not in groups:
            groups[guide["group"]] = len(groups) + 1
            library.add("task_group", id=groups[guide["group"]], name=guide["group"], name_fa=names_fa[guide["group"]])
        text = texts[guide["id"]] = read(RULES / guide["path"])
        documents = re.search(r"\*\*Applicable references:\*\*\s*(.+)", text)
        library.add("guide", id=guide["id"], slug=guide["slug"], title=guide["title"], title_fa=guide["quick_fa"]["target"], group_id=groups[guide["group"]], level=guide["level"],
                    use_when=guide["use"], inputs=guide["inputs"], output=guide["output"], check_fa=guide["quick_fa"]["check"],
                    reference_documents=library_text.plain(documents.group(1)) if documents else "", path=guide["path"], sha256=digest(RULES / guide["path"]))
        for rule_id, title, body in guide_rules(text):
            copies.setdefault(rule_id, []).append((guide["id"], title, body))
    for guide in catalog["guides"]:
        terms = {(term, "keyword") for term in guide["keywords"]}
        terms |= {(term, "phrase") for term in vocabulary[guide["id"]]["phrases"]}
        terms |= {(term, "hint") for term in vocabulary[guide["id"]]["hints"]}
        for term, kind in sorted(terms):
            library.add("guide_term", guide_id=guide["id"], term=term, language=language(term), kind=kind)
        for related in guide["related"]:
            library.add("guide_related", guide_id=guide["id"], related_id=related)

    if set(copies) != set(index):
        raise ValueError(f"Rule headings and Rule-Index.csv differ: {sorted(set(copies) ^ set(index))[:10]}")
    owner = {}
    positions = {}
    notes = {}
    for rule_id, found in copies.items():
        entry = index[rule_id]
        home = entry["Home"].zfill(2)
        own = next(((title, body) for guide_id, title, body in found if guide_id == home), found[0][1:])
        title, body = own
        bodies = [text for _, _, text in found]
        shared = max(set(bodies), key=bodies.count)
        if any(not text.startswith(shared) for text in bodies):
            raise ValueError(f"{rule_id} has different texts in guides {[guide_id for guide_id, _, _ in found]}")
        if len(set(bodies)) > 1:                                 # guides 00-43 put their source notes after the last rule
            body = shared
            for guide_id, _, text in found:
                notes[guide_id] = library_text.plain(text[len(shared):])
        plain = library_text.plain(body)
        miss = re.search(r"\*\*Typical miss:\*\*\s*(.+?)(?:\n|$)", body)
        owner[rule_id] = home
        positions[home] = positions.get(home, 0) + 1
        library.add("rule", id=rule_id, guide_id=home, position=positions[home], title=title, body=body, body_plain=plain,
                    typical_miss=library_text.plain(miss.group(1)) if miss else "", method_class=entry["Method class"], severity=entry["Severity screen"],
                    basis=entry["Basis"], sha256=entry["Canonical SHA256"])
        for guide_id in sorted({guide_id for guide_id, _, _ in found}):
            library.add("rule_use", rule_id=rule_id, guide_id=guide_id)
    for guide in library.rows("guide"):
        guide["source_notes"] = notes.get(guide["id"], "")
    return owner, texts


def add_failure_cases(library, owner):
    text = read(RULES / "Reference" / "Anti-Patterns.md")
    for cells in library_text.table_rows(text):
        named = re.match(r"(AP\d{3}) · \[([A-Z]{1,4}\d{2,3})\]\(\.\./English/(?:[^/)]+/)?(\d{2,3})-", cells[0])
        if not named or len(cells) != 5:
            continue
        case, rule_id, guide_id = named.groups()
        if rule_id not in owner:
            raise ValueError(f"{case} names the unknown rule {rule_id}")
        library.add("failure_case", id=case, rule_id=rule_id, guide_id=guide_id, risk=library_text.plain(cells[1]), reason=library_text.plain(cells[2]),
                    challenge=library_text.plain(cells[3]), acceptance=library_text.plain(cells[4]))


def add_sources(library, owner, texts):
    """The publisher register and the evidence tables of the guides. Returns {source id: title}."""
    sources = {}
    links = set()

    def source(publisher, title, url, kind="", access="", decision=""):
        if url not in sources:
            sources[url] = {"id": len(sources) + 1, "publisher": publisher, "title": title, "url": url, "kind": kind, "access": access, "decision": decision}
        elif kind and not sources[url]["kind"]:
            sources[url].update(kind=kind, access=access, decision=decision)
        return sources[url]["id"]

    register = read(RULES / "VENDOR-SOURCES.md")
    register = register[register.index("## Source register"):register.index("## Coverage limits")]
    for section in re.split(r"^### ", register, flags=re.M)[1:]:
        publisher = section.splitlines()[0].strip()
        for cells in library_text.table_rows(section):
            link = library_text.LINK.search(cells[0])
            _, _, details = cells[0].partition("<br>")
            kind, _, access = details.partition(" · ")
            identifier = source(publisher, link.group(1), link.group(2), kind.strip(), access.replace("`", "").strip(), library_text.plain(cells[2]))
            for rule_id in RULE_ID.findall(library_text.without_links(cells[3])):
                if rule_id in owner:
                    links.add((rule_id, identifier, library_text.plain(cells[1])))
    for guide_id, text in texts.items():
        start = text.find("## Vendor evidence for this task")
        if start < 0:
            continue
        for cells in library_text.table_rows(text[start:]):
            link = library_text.LINK.search(cells[1]) if len(cells) == 3 else None
            if not link:
                continue
            publisher, _, title = link.group(1).partition(" — ")
            identifier = source(publisher, title or publisher, link.group(2))
            for rule_id in RULE_ID.findall(cells[0]):
                if rule_id in owner and not any(entry[:2] == (rule_id, identifier) for entry in links):
                    links.add((rule_id, identifier, library_text.plain(cells[2])))
    for row in sources.values():
        library.add("source", **row)
    for rule_id, identifier, locator in sorted(links):
        library.add("rule_source", rule_id=rule_id, source_id=identifier, locator=locator)
    return {row["id"]: row for row in sources.values()}


def add_standards(library, sources):
    """The registry of standards and every place where a guide, a rule or its evidence names one."""
    records, status_links = standards_list.read(read(RULES / "Reference" / "Standards-Status.md"), {})
    for record in records.values():
        library.add("standard", **record)

    links = {}
    for guide_id, code, as_written in status_links:
        links.setdefault((guide_id, code, "status list of the collection"), as_written)
    for guide in library.rows("guide"):
        for code, _, as_written in library_text.standards(guide["reference_documents"]):
            links.setdefault((guide["id"], code, "applicable references of the guide"), as_written)
    for (guide_id, code, basis), as_written in sorted(links.items()):
        if code not in records:
            raise ValueError(f"Guide {guide_id} names {code}, which tools/standards_list.py does not know")
        library.add("guide_standard", guide_id=guide_id, standard_code=code, as_written=as_written, basis=basis)

    named = {}
    for rule in library.rows("rule"):
        for code, edition, as_written in library_text.standards(rule["title"] + "\n" + rule["body_plain"]):
            named.setdefault((rule["id"], code, "named in the rule"), []).append((edition, as_written))
    for link in library.rows("rule_source"):
        entry = sources[link["source_id"]]
        for code, edition, as_written in library_text.standards(entry["title"] + " · " + link["locator"]):
            named.setdefault((link["rule_id"], code, "evidence of the rule"), []).append((edition, as_written))
    for (rule_id, code, basis), citations in sorted(named.items()):
        if code not in records:
            raise ValueError(f"{rule_id} names {code}, which tools/standards_list.py does not know")
        edition, as_written = max(citations)                     # the dated citation, when there is one
        library.add("rule_standard", rule_id=rule_id, standard_code=code, basis=basis, as_written=as_written, cited_edition=edition,
                    edition_state=standards_list.edition_state(records[code], edition))
    return records


def add_clauses(library, records):
    known = set()
    for path in sorted(STANDARDS.glob("*-clauses.json")):
        for entry in read_json(path):
            code = entry["id"].rsplit("_", 1)[0]
            if code not in records:
                raise ValueError(f"{path.name}: {code} is not in the list of standards")
            if entry["id"] in known:
                continue
            known.add(entry["id"])
            library.add("standard_clause", id=entry["id"], standard_code=code, clause=entry["clause"], letter=entry["letter"], heading=entry["heading"], kind=entry["kind"],
                        modality=entry["modality"], page=entry["page"], text=entry["text"])
    return known


def add_alignment(library, records, clause_ids):
    document = read_json(CURATED / "alignment.json")
    for number, entry in enumerate(document["entries"], 1):
        code = entry["standard"]
        if code not in records:
            raise ValueError(f"alignment.json: {code} is not in the list of standards")
        library.add("alignment", id=number, subject_kind=entry["subject_kind"], subject=entry["subject"], standard_code=code, edition=entry["edition"], clause=entry["clause"],
                    topic_en=entry["topic"]["en"], topic_fa=entry["topic"]["fa"], collection_says=entry["collection_says"], standard_says=entry["standard_says"], result=entry["result"],
                    access=entry["access"], url=entry["url"], note_en=entry["note"]["en"], note_fa=entry["note"]["fa"], checked_on=document["checked_on"])
        for identifier in entry["requirement_ids"]:
            if clause_ids and identifier not in clause_ids:
                raise ValueError(f"alignment.json: unknown requirement {identifier}")
            if clause_ids:
                library.add("alignment_clause", alignment_id=number, clause_id=identifier)


_ARITHMETIC = {"pi": math.pi, "sqrt": math.sqrt, "log": math.log, "log10": math.log10, "cos": math.cos, "radians": math.radians, "exp": math.exp}


def arithmetic(expression):
    """Value of an arithmetic expression; names other than the listed functions are refused."""
    tree = ast.parse(expression, mode="eval")
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Constant, ast.Name, ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub)
    for node in ast.walk(tree):
        if not isinstance(node, allowed) or (isinstance(node, ast.Name) and node.id not in _ARITHMETIC):
            raise ValueError(f"Not plain arithmetic: {expression}")
    return eval(compile(tree, "worked example", "eval"), {"__builtins__": {}}, _ARITHMETIC)


def add_recalculations(library, owner):
    for number, example in enumerate(read_json(CURATED / "worked_examples.json")["examples"], 1):
        if example["rule"] not in owner:
            raise ValueError(f"worked_examples.json: unknown rule {example['rule']}")
        computed = arithmetic(example["expression"])
        deviation = (computed - example["stated"]) / abs(example["stated"]) * 100
        library.add("recalculation", id=number, rule_id=example["rule"], description=example["case"], stated=example["stated"], computed=float(f"{computed:.6g}"), unit=example["unit"],
                    expression=example["expression"], deviation_percent=round(deviation, 2), result="agrees" if abs(deviation) <= 10 else "differs")


def add_values(library):
    """Every figure in a rule, with what is known about it."""
    compared = {}
    for entry in library.rows("alignment"):
        if entry["subject_kind"] == "rule" and entry["result"].startswith("agrees"):
            compared[entry["subject"]] = f"{entry['standard_code']} {entry['edition']}, {entry['clause']}".rstrip(", ")
    recalculated = {}
    for entry in library.rows("recalculation"):
        unit = entry["unit"]
        if entry["result"] == "agrees" and unit in library_text.UNITS:
            factor = library_text.UNITS[unit][2]
            recalculated.setdefault(entry["rule_id"], {})[float(f"{entry['stated'] * factor:.9g}")] = entry["description"]
    family = re.compile(r"ECSS|IEC|NASA|IPC|ITU|NAMUR|ISO |G\.65")
    for rule in library.rows("rule"):
        for position, value in enumerate(library_text.values(rule["body_plain"]), 1):
            status, reference = "stated", ""
            if value["low"] in recalculated.get(rule["id"], {}):
                status, reference = "recalculated", recalculated[rule["id"]][value["low"]]
            elif rule["id"] in compared and family.search(value["context"]):
                status, reference = "compared with a standard", compared[rule["id"]]
            elif re.search(r"\bexample\b|\bfor instance\b", value["context"], re.I):
                status = "example"
            library.add("rule_value", rule_id=rule["id"], position=position, quantity=value["quantity"], bound=value["bound"], low=value["low"], high=value["high"],
                        base_unit=value["base_unit"], unit=value["unit"], value_text=value["value_text"], context=value["context"], status=status, reference=reference)


def add_calculators(library):
    """The collection's calculators with their own example worked out."""
    specification = importlib.util.spec_from_file_location("collection_calculators", RULES / "calculators.py")
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    for name, (function, guides, scope, equation, example) in module.TOOLS.items():
        library.add("calculator", name=name, scope=scope, equation=equation, example_input=compact(example), example_result=compact(function(**example)))
        for guide_id in guides:
            library.add("guide_calculator", guide_id=str(guide_id).zfill(2), calculator=name)


def json_lines(path):
    return [json.loads(line) for line in read(path).splitlines() if line.strip()]


def add_examples(library):
    for entry in json_lines(RULES / "Reference" / "boards.jsonl"):
        audit = entry["audit"]
        library.add("example_board", id=entry["id"], guide_id=entry["task"], repository=entry["repo"], commit_id=entry["commit"], board_url=entry["brd_url"], schematic_url=entry["sch_url"],
                    net=audit.get("net", ""), vias=audit.get("vias"), widths_mm=compact(audit.get("widths", [])), drills_mm=compact([float(value) for value in audit.get("drills", [])]),
                    question=entry["question"])
    for entry in json_lines(RULES / "Reference" / "Land-Studies.jsonl"):
        library.add("example_footprint", url=entry["url"], library=entry["library"], pads=entry["land_records"], terminals=entry["unique_terminal_labels"],
                    smallest_side_mm=entry["smallest_declared_side_mm"], shapes=compact(entry["shapes"]), types=compact(entry["types"]))
    for number, entry in enumerate(json_lines(RULES / "Evaluations" / "cases.jsonl"), 1):
        details = entry["input"]
        library.add("evaluation_case", id=f"C{number:04d}", kind="decision", guide_ids=compact([details["task"]]), rule_id=details["rule"], question=compact(details), expected=entry["expected"])
    for entry in json_lines(RULES / "Evaluations" / "routing.jsonl"):
        library.add("evaluation_case", id=entry["case"], kind="routing", guide_ids=compact(entry["required"]), rule_id="", question=entry["brief"],
                    expected=compact({"required": entry["required"], "exclude": entry.get("exclude", [])}))
    for entry in json_lines(RULES / "Evaluations" / "natural-briefs.jsonl"):
        library.add("evaluation_case", id=entry["case"], kind="brief", guide_ids=compact(sorted({guide for group in entry["accept"] for guide in group})), rule_id="", question=entry["brief"],
                    expected=compact({"accept": entry["accept"]}))


# ---- Untangler ------------------------------------------------------------------------------------

def add_untangler(library):
    curated = read_json(CURATED / "untangler.json")
    for entry in curated["features"]:
        library.add("tool_feature", id=entry["id"], area=entry["area"], name_en=entry["name"]["en"], name_fa=entry["name"]["fa"], what=entry["what"], reference=entry["reference"],
                    in_pi_pcb=entry["in_pi_pcb"], note=entry["note"])
    for entry in curated["metrics"]:
        library.add("routing_metric", id=entry["id"], category=entry["group"], name_en=entry["name"]["en"], name_fa=entry["name"]["fa"], definition=entry["definition"], use=entry["use"],
                    in_pi_pcb=entry["in_pi_pcb"], place=entry["where"], literature=entry["literature"])

    tree = ast.parse(read(UNTANGLER / "view" / "control.py"))
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    table = next(node.value for node in tree.body if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "COMMANDS")
    for key, value in zip(table.keys, table.values):
        function = functions[value.elts[0].id]
        library.add("tool_command", name=key.value, changes_design=int(bool(value.elts[1].value)), arguments=compact([argument.arg for argument in function.args.args[1:]]),
                    help=re.sub(r"\s+", " ", ast.get_docstring(function) or "").strip())

    constants = {}
    for node in ast.parse(read(UNTANGLER / "model" / "session.py")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                constants[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                continue
    via, tune = constants["DEFAULT_VIA"], constants["DEFAULT_TUNE"]
    for name, value, unit, note in (
            ("track_width", constants["DEFAULT_TRACK_WIDTH"], "mm", "draft width"), ("via_diameter", via[0], "mm", ""), ("via_drill", via[1], "mm", ""), ("via_clearance", via[2], "mm", ""),
            ("meander_amplitude", tune[0], "mm", "full height"), ("meander_spacing", tune[1], "mm", "leg to leg"), ("meander_corner", tune[2], "%", "round to square"),
            ("pair_gap", constants["DEFAULT_DP_GAP"], "mm", "edge to edge"), ("pair_tolerance", constants["DEFAULT_DP_TOLERANCE"], "mm", "for a coupled run"),
            ("corner_radius", constants["DEFAULT_CORNER_RADIUS"], "mm", "")):
        library.add("tool_default", name=name, value=compact(value), unit=unit, note=note)


# ---- Pi PCB ---------------------------------------------------------------------------------------

def add_checks(library, owner):
    limits = read_json(DATA / "limits.json")["limits"]
    for key, entry in limits.items():
        source = entry["source"]
        figures = {name: value for name, value in entry.items() if name not in ("quantity", "unit", "source")}
        library.add("design_limit", key=key, quantity=entry["quantity"], unit=entry.get("unit", ""), data=compact(figures), document=source["document"], edition=source["edition"],
                    locator=source["locator"], access=source["access"], url=source.get("url", ""))
    for entry in read_json(DATA / "checks.json")["checks"]:
        library.add("board_check", id=entry["id"], category=entry["category"], severity=entry["severity"], title_en=entry["title"]["en"], title_fa=entry["title"]["fa"],
                    why_en=entry["why"]["en"], why_fa=entry["why"]["fa"], fix_en=entry["fix"]["en"], fix_fa=entry["fix"]["fa"])
        for rule_id in entry["rules"]:
            if rule_id not in owner:
                raise ValueError(f"{entry['id']} names the unknown rule {rule_id}")
            library.add("check_rule", check_id=entry["id"], rule_id=rule_id)
        for key in entry["limits"]:
            library.add("check_limit", check_id=entry["id"], limit_key=key)
    for key, entry in read_json(DATA / "fabs.json")["fabs"].items():
        library.add("manufacturer", key=key, name=entry["name"], kind=entry["kind"], layers_min=entry["layers"][0], layers_max=entry["layers"][1], source=entry["source"], read_on=entry["read_on"])
        for row in entry["copper"]:
            for quantity in ("track", "space"):
                library.add("manufacturer_limit", manufacturer=key, quantity=quantity, condition=f"copper up to {row['up_to_um']} um", value_mm=row[quantity])
        for quantity, value in entry.items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                library.add("manufacturer_limit", manufacturer=key, quantity=quantity, condition="", value_mm=value)


def add_collections(library):
    archives = ROOT / "sources" / "archives"           # the two downloads as received; ignored by git like the rest of sources/
    rules_archive, untangler_archive = archives / "PCB-Design-Rules-main.zip", archives / "untangler-main.zip"
    edition = str(read_json(RULES / "catalog.json")["edition"])
    library.add("collection", id="pcb-design-rules", title="PCB-Design-Rules", edition=f"Edition {edition}", origin=rules_archive.name, sha256=digest(rules_archive) if rules_archive.exists() else "",
                licence=NO_LICENCE, note="184 guides with numbered rules, failure cases, sources, calculators and test questions. Its status page was written on " + standards_list.READ_ON + ".")
    library.add("collection", id="untangler", title="Untangler", edition="main branch as downloaded", origin=untangler_archive.name, sha256=digest(untangler_archive) if untangler_archive.exists() else "",
                licence=NO_LICENCE, note="Interactive topology editor for KiCad boards; its ideas on routing quality are described in this project's own words.")
    library.add("collection", id="ecss", title="ECSS standards", edition="as named in the standard table", origin="https://ecss.nl", sha256="",
                licence="copyright ESA for the members of ECSS; free to download and read", note="Numbered requirements of the standards in sources/standards.")
    library.add("collection", id="pi-pcb", title="Pi PCB", edition="this repository", origin="src/pi_pcb/data, database/curated", sha256="",
                licence="the licence of this repository", note="Checks, limits with their sources, manufacturer figures and the comparison with standards.")


def add_search(connection):
    """Fill the full-text index from the tables."""
    statements = (
        """SELECT 'rule', r.id, r.title, r.body_plain || ' ' || g.title || ' ' || g.title_fa FROM rule r JOIN guide g ON g.id = r.guide_id""",
        """SELECT 'guide', g.id, g.title || ' · ' || g.title_fa, g.use_when || ' ' || g.output || ' ' || g.check_fa || ' ' ||
                  (SELECT group_concat(term, ', ') FROM guide_term WHERE guide_id = g.id) FROM guide g""",
        """SELECT 'failure_case', id, risk, reason || ' ' || challenge || ' ' || acceptance || ' (' || rule_id || ')' FROM failure_case""",
        """SELECT 'standard', code, code || ' · ' || title, publisher || ' ' || edition || ' ' || published || ' ' || status || ' ' || replaced_by || ' ' || note FROM standard""",
        """SELECT 'clause', id, standard_code || ' ' || clause || letter || ' · ' || heading, text FROM standard_clause WHERE kind <> 'deleted'""",
        """SELECT 'source', id, title, publisher || ' ' || kind || ' ' || decision FROM source""",
        """SELECT 'check', id, title_en || ' · ' || title_fa, why_en || ' ' || fix_en || ' ' || why_fa || ' ' || fix_fa FROM board_check""",
        """SELECT 'metric', id, name_en || ' · ' || name_fa, definition || ' ' || use || ' ' || literature FROM routing_metric""",
    )
    for statement in statements:
        rows = [(kind, str(ref), persian(title), persian(body)) for kind, ref, title, body in connection.execute(statement).fetchall()]
        connection.executemany("INSERT INTO library_search (kind, ref, title, body) VALUES (?, ?, ?, ?)", rows)


# ---- output ---------------------------------------------------------------------------------------

CSV_TABLES = ("v_rule", "v_rule_standard", "v_outdated_reference", "v_coverage", "standard", "alignment", "recalculation", "rule_value", "failure_case", "board_check", "design_limit",
              "manufacturer_limit", "routing_metric", "tool_feature")


def export(connection, folder):
    """One JSON Lines file per table for programs, and CSV files (with BOM, for Excel) of what people read."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in list(folder.glob("*.jsonl")) + list(folder.glob("*.csv")):
        old.unlink()
    tables = [name for name, in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'library_search%' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for table in tables:
        cursor = connection.execute(f"SELECT * FROM {table}")
        columns = [column[0] for column in cursor.description]
        with open(folder / f"{table}.jsonl", "w", encoding="utf-8", newline="\n") as handle:
            for row in cursor:
                handle.write(json.dumps(dict(zip(columns, row)), ensure_ascii=False) + "\n")
    for table in CSV_TABLES:
        cursor = connection.execute(f"SELECT * FROM {table}")
        with open(folder / f"{table.removeprefix('v_')}.csv", "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow([column[0] for column in cursor.description])
            writer.writerows(cursor)
    return tables


def verify(connection):
    """Facts that must hold for a complete library; raises when one does not."""
    problems = connection.execute("PRAGMA foreign_key_check").fetchall()
    if problems:
        raise ValueError(f"Broken references: {problems[:5]}")
    if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("The database file is damaged")
    expected = {"guide": 184, "rule": 2001, "failure_case": 512, "calculator": 100, "example_board": 520, "example_footprint": 800}
    counts = {table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in expected}
    different = {table: (counts[table], number) for table, number in expected.items() if counts[table] != number}
    if different:
        print(f"note: counts differ from edition 24 (found, expected): {different}")


def build(target=None):
    for folder in (RULES, UNTANGLER):
        if not folder.exists():
            raise SystemExit(f"{folder} is missing: unpack the two archives into {ROOT / 'sources'} first")
    target = Path(target or DATABASE / "pcb_knowledge.sqlite")
    library = Library()
    add_collections(library)
    owner, texts = add_guides(library)
    add_failure_cases(library, owner)
    sources = add_sources(library, owner, texts)
    records = add_standards(library, sources)
    clause_ids = add_clauses(library, records)
    add_alignment(library, records, clause_ids)
    add_recalculations(library, owner)
    add_values(library)
    add_calculators(library)
    add_examples(library)
    add_untangler(library)
    add_checks(library, owner)
    library.add("meta", key="schema", value=SCHEMA_VERSION)
    library.add("meta", key="standards_status_read_on", value=standards_list.READ_ON)
    library.add("meta", key="use", value="Local study library. Quotes collections without a licence; do not publish.")

    temporary = target.with_suffix(".building")
    temporary.unlink(missing_ok=True)
    connection = sqlite3.connect(temporary)
    try:
        connection.executescript(read(DATABASE / "schema.sql"))
        connection.execute("PRAGMA foreign_keys = OFF")          # rows arrive table by table; checked as a whole below
        with connection:
            library.write(connection)
            add_search(connection)
        verify(connection)
        connection.execute("INSERT INTO library_search(library_search) VALUES ('optimize')")
        connection.commit()
        connection.execute("ANALYZE")
        connection.execute("VACUUM")
    finally:
        connection.close()
    try:
        temporary.replace(target)
    except PermissionError:
        raise SystemExit(f"{target} is open in another program. Close it and run this again; the new library waits as {temporary.name}.") from None
    return target, library


def main():
    target, library = build()
    connection = sqlite3.connect(f"file:{target.as_posix()}?mode=ro", uri=True)
    try:
        export(connection, DATABASE / "export")
        report = DATABASE / "standards-alignment.md"
        report.write_text(alignment_report.markdown(connection), encoding="utf-8")
    finally:
        connection.close()
    print(f"{target}: {target.stat().st_size / 1e6:.1f} MB")
    for table, rows in library.tables.items():
        print(f"  {table:20s} {len(rows):6d}")
    print(f"{report}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
