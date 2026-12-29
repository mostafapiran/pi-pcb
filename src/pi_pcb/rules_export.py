"""Hand the limits to KiCad's own checker.

Two outputs, because KiCad keeps them in two places:

* The manufacturer's minima belong in Board Setup, Constraints (the .kicad_pro). They are floors
  there. As custom rules they would *replace* the net classes, so a rule "clearance 0.1 mm" for all
  copper would silently loosen a class that asks for 0.2 mm.
* What depends on the net (spacing by voltage, creepage of mains, skew of a pair) becomes a custom
  rule in a .kicad_dru file. A voltage rule is never written looser than the net's own class.
"""
from __future__ import annotations

import json
import re

from . import __version__, classify, formulas, knowledge
from .engine import Context, number

_CONSTRAINTS = (("min_through_hole_diameter", "via_drill"), ("min_via_diameter", "via_diameter"), ("min_via_annular_width", "via_ring"),
                ("min_hole_to_hole", "hole_to_hole_via"), ("min_copper_edge_clearance", "copper_to_edge"),
                ("min_text_height", "silk_height"), ("min_text_thickness", "silk_line"))


def board_constraints(board, fab):
    """{constraint: (value now, value for this manufacturer)} for the entries that have to be raised."""
    track, space, _ = knowledge.fab_copper(fab, board.copper_thickness("F.Cu"))
    wanted = {"min_track_width": track, "min_clearance": space}
    wanted.update({key: fab.get(source) for key, source in _CONSTRAINTS})
    return {key: (board.rules.get(key), value) for key, value in wanted.items()
            if value is not None and (board.rules.get(key) is None or board.rules[key] < value - 0.0005)}


def patched_project(project_text, constraints):
    """The .kicad_pro text with the constraints raised; everything else stays as it was."""
    project = json.loads(project_text)
    rules = project.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {})
    for key, (_, value) in constraints.items():
        rules[key] = value
    return json.dumps(project, indent=2, ensure_ascii=False) + "\n"


def _quote(name):
    return name.replace("\\", "\\\\").replace("'", "\\'")


def _rule(name, constraint, condition="", layer="", comment=""):
    lines = [f"# {comment}"] if comment else []
    lines.append(f'(rule "{name}"')
    if layer:
        lines.append(f"\t(layer {layer})")
    if condition:
        lines.append(f'\t(condition "{condition}")')
    lines.append(f"\t(constraint {constraint}))")
    return "\n".join(lines)


def custom_rules(board, profile):
    """The text of a .kicad_dru file for this board, or "" when nothing on it needs one."""
    from .checks.power import _volts, peak_voltage, spacing_column
    context = Context(board, profile)
    rules = []
    for net, info in sorted(context.nets.items(), key=lambda pair: (peak_voltage(pair[1]), pair[0])):      # KiCad obeys the last rule that fits: highest voltage last
        volts = peak_voltage(info)
        if info.role == "ground" or volts <= 30:
            continue
        own = board.clearance_of(net)
        condition = f"A.NetName == '{_quote(net)}'"
        for layer, copper in (("outer", "F.Cu"), ("inner", "In1.Cu")):
            if layer == "inner" and len(board.copper_layers) < 3:
                continue
            limit = max(own, formulas.spacing(volts, spacing_column(context, copper)))
            rules.append(_rule(f"Pi PCB {_volts(volts)} V {classify.leaf(net)} {layer}", f"clearance (min {number(limit)}mm)", condition, layer,
                               f"IPC-2221C table 6-1 for {_volts(volts)} V{' peak' if info.mains else ''}; not under the net class ({number(own)} mm)"))
        if info.mains and abs(info.voltage) <= 1000:
            column = "pcb_pd1" if profile.pollution_degree == 1 else "pcb_pd2" if profile.pollution_degree == 2 else "pd3_iiia"
            rules.append(_rule(f"Pi PCB creepage {classify.leaf(net)}", f"creepage (min {number(formulas.creepage(info.voltage, column))}mm)", condition, "",
                               "IEC 60664-1, functional insulation only. Safety insulation follows the product standard and is larger"))
    table = knowledge.limit("pair.skew")["interfaces"]
    for pair in context.pairs:
        key = pair.interface.key if pair.interface else None
        base = _pair_base(pair)
        if key in table and base:
            rules.append(_rule(f"Pi PCB skew {base[1]}", f"skew (max {number(table[key]['max'])}mm)", f"A.inDiffPair('{_quote(base[0])}')", "",
                               f"{table[key]['basis']}"))
    if not rules:
        return ""
    head = ["(version 1)", f"# Written by Pi PCB {__version__} for {board.name}. Read before use; later rules win over earlier ones."]
    return "\n".join(head) + "\n\n" + "\n\n".join(rules) + "\n"


def _pair_base(pair):
    """(name for inDiffPair, short name) when KiCad itself recognises the two nets as a pair: +/- or P/N endings."""
    match = re.match(r"^(.*?)(\+|_?P)$", pair.positive)
    if not match or pair.negative not in (match.group(1) + "-", match.group(1) + "N", match.group(1) + "_N"):
        return None
    return match.group(1), classify.leaf(match.group(1)) or match.group(1)
