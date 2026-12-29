"""Small Altium files written from scratch, for tests whose answer can be worked out by hand.

compound_file() packs streams into an OLE compound file; AltiumBoard fills the streams of a .PcbDoc, schematic()
those of a .SchDoc. Lengths are given in mm with Y up, as in Altium.
"""
from __future__ import annotations

import math
import struct

import helpers  # noqa: F401  (puts src on the path)

NONE = 0xFFFF
TOP, BOTTOM, MULTI, TOP_OVERLAY, PLANE1 = 1, 32, 74, 33, 39


def units(millimetres):
    return round(millimetres / 2.54e-6)


def mil(millimetres):
    return f"{millimetres / 0.0254:.4f}mil"


def compound_file(streams):
    """{path: bytes} as a version 3 compound file with 512-byte sectors; streams under 4096 bytes go to the mini stream."""
    free, end, table_mark = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD
    entries = [{"name": "Root Entry", "kind": 5, "children": []}]
    folders = {"": 0}
    for path in streams:
        parts = path.split("/")
        for depth in range(1, len(parts)):
            folder = "/".join(parts[:depth])
            if folder not in folders:
                folders[folder] = len(entries)
                entries.append({"name": parts[depth - 1], "kind": 1, "children": []})
                entries[folders["/".join(parts[:depth - 1])]]["children"].append(folders[folder])
        entries.append({"name": parts[-1], "kind": 2, "children": [], "data": streams[path]})
        entries[folders["/".join(parts[:-1])]]["children"].append(len(entries) - 1)

    sectors, table = [], []

    def add(data):
        """Sectors for a stream; returns the first one."""
        first = len(sectors)
        count = max(1, math.ceil(len(data) / 512))
        for index in range(count):
            sectors.append(data[index * 512:(index + 1) * 512].ljust(512, b"\0"))
            table.append(first + index + 1 if index < count - 1 else end)
        return first

    mini, mini_table = b"", []
    for entry in entries:
        data = entry.get("data")
        if data is None or not data:
            continue
        if len(data) >= 4096:
            entry["first"] = add(data)
            continue
        entry["first"] = len(mini) // 64
        count = math.ceil(len(data) / 64)
        mini_table += [entry["first"] + index + 1 if index < count - 1 else end for index in range(count)]
        mini += data.ljust(count * 64, b"\0")
    if mini:
        entries[0]["first"], entries[0]["data"] = add(mini), mini
    mini_first = add(struct.pack(f"<{len(mini_table)}I", *mini_table).ljust(math.ceil(len(mini_table) / 128) * 512, b"\xff")) if mini_table else end
    directory = b""
    for entry in entries:                       # siblings hang in a plain chain to the right, which is a valid (if lopsided) tree
        entry.setdefault("right", free)
        for here, following in zip(entry["children"], entry["children"][1:]):
            entries[here]["right"] = following
    for entry in entries:
        name = entry["name"].encode("utf-16-le")
        directory += name.ljust(64, b"\0") + struct.pack("<HBBIII", len(name) + 2, entry["kind"], 1, free, entry["right"], entry["children"][0] if entry["children"] else free)
        directory += bytes(16) + struct.pack("<I", 0) + bytes(16) + struct.pack("<IQ", entry.get("first", end if entry["kind"] != 1 else 0), len(entry.get("data") or b""))
    directory_first = add(directory.ljust(math.ceil(len(directory) / 512) * 512, b"\0"))
    table_sectors = 1
    while (len(sectors) + table_sectors) > table_sectors * 128:
        table_sectors += 1
    first_table = len(sectors)
    table += [table_mark] * table_sectors
    packed = struct.pack(f"<{len(table)}I", *table).ljust(table_sectors * 512, b"\xff")
    sectors += [packed[index * 512:(index + 1) * 512] for index in range(table_sectors)]
    header = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(16) + struct.pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6) + bytes(6)
    header += struct.pack("<IIIIIIIII", 0, table_sectors, directory_first, 0, 4096, mini_first, math.ceil(len(mini_table) / 128), end, 0)
    header += struct.pack("<109I", *[first_table + index if index < table_sectors else free for index in range(109)])
    return header + b"".join(sectors)


def fields(**values):
    """A property text such as |NAME=GND|VISIBLE=TRUE. Double underscores stand for dots, which some names contain."""
    return ("".join(f"|{key.replace('__', '.')}={value}" for key, value in values.items()) + "\0").encode("cp1252")


def texts(records, prefix=b""):
    return b"".join(prefix + struct.pack("<I", len(record)) + record for record in records)


def corners(points):
    """KIND0, VX0, VY0, ... of a polygon. A corner (x, y, cx, cy, radius, first angle, last angle) begins an arc."""
    values = {}
    for index, point in enumerate(points):
        arc = len(point) > 2
        x, y, cx, cy, radius, first, last = point if arc else (*point, 0, 0, 0, 0, 0)
        values.update({f"KIND{index}": int(arc), f"VX{index}": mil(x), f"VY{index}": mil(y), f"CX{index}": mil(cx), f"CY{index}": mil(cy),
                       f"SA{index}": f" {first:.14E}", f"EA{index}": f" {last:.14E}", f"R{index}": mil(radius)})
    return values


class AltiumBoard:
    """A .PcbDoc with a rectangular board. ``planes`` adds one internal plane between the outer layers."""

    def __init__(self, nets, size=(60.0, 40.0), planes=False, origin=(25.4, 25.4), insulation=1.5):
        self.net_names, self.size, self.planes, self.origin, self.insulation = list(nets), size, planes, origin, insulation
        self.streams = {name: [] for name in ("Components6", "Pads6", "Tracks6", "Vias6", "Arcs6", "Fills6", "Regions6", "Polygons6", "Texts6", "Rules6", "Classes6", "DifferentialPairs6")}
        self.parts, self.wide = [], []

    def at(self, x, y):
        return units(x + self.origin[0]), units(y + self.origin[1])

    def net(self, name):
        return self.net_names.index(name) if name else NONE

    # ---- objects ------------------------------------------------------------------------------

    def part(self, reference, footprint, x, y, layer=TOP, value="", unique="", library="Test.PcbLib", description="", show_value=False):
        index = len(self.parts)
        self.parts.append(reference)
        self.streams["Components6"].append(fields(LAYER="BOTTOM" if layer == BOTTOM else "TOP", X=mil(x + self.origin[0]), Y=mil(y + self.origin[1]), PATTERN=footprint, NAMEON="TRUE",
                                                  COMMENTON="TRUE" if show_value else "FALSE", ROTATION=" 0.00000000000000E+0000", SOURCEDESIGNATOR=reference, SOURCEUNIQUEID=f"\\{unique}" if unique else "",
                                                  SOURCEFOOTPRINTLIBRARY=library, SOURCELIBREFERENCE=value or footprint, SOURCEDESCRIPTION=description, UNIQUEID=f"PCB{index:05d}"))
        self.text(reference, x, y + 2, component=index, reference=True)
        self.text(value, x, y - 2, component=index, comment=True)
        return index

    def pad(self, part, number, x, y, width, height, net="", layer=TOP, hole=0.0, plated=True, shape=2, angle=0.0, slot=0.0, radius=None):
        """shape: 1 round, 2 rectangle, 3 octagon; radius (percent) makes it a rounded rectangle, slot is the length of a slotted hole."""
        body = struct.pack("<BBBH2xH4x", layer, 0x0C, 0, self.net(net), NONE if part is None else part)
        body += struct.pack("<2i", *self.at(x, y)) + struct.pack("<6i", *(units(value) for value in (width, height) * 3)) + struct.pack("<i", units(hole))
        body += bytes([shape] * 3) + struct.pack("<dBxB", angle, plated, 0) + bytes(23) + struct.pack("<2i", 0, 0) + bytes(7) + bytes([1, 1]) + bytes(3) + struct.pack("<d", 0.0)
        assert len(body) == 114
        detail = b""
        if slot or radius is not None:
            detail = bytes(232) + bytes(29) + b"\0" + bytes([2 if slot else 0]) + struct.pack("<id", units(slot), 0.0) + bytes(256) + b"\0"
            detail += bytes([9 if radius is not None else shape] * 32) + bytes([radius or 0] * 32)
            assert len(detail) == 596
        name = str(number).encode("cp1252")
        parts = [bytes([len(name)]) + name, b"\0", b"\0", b"\0", body, detail]
        self.streams["Pads6"].append(b"\x02" + b"".join(struct.pack("<I", len(piece)) + piece for piece in parts))

    def track(self, points, width, net="", layer=TOP, polygon=NONE, part=None, keepout=False):
        for start, end in zip(points, points[1:]):
            body = struct.pack("<BBB3H4x", layer, 0x0C, 2 if keepout else 0, self.net(net), polygon, NONE if part is None else part)
            body += struct.pack("<5i", *self.at(*start), *self.at(*end), units(width)) + struct.pack("<H", NONE) + bytes(6)
            self.streams["Tracks6"].append(b"\x04" + struct.pack("<I", len(body)) + body)

    def arc(self, x, y, radius, first, last, width, net="", layer=TOP):
        body = struct.pack("<BBB3H4x", layer, 0x0C, 0, self.net(net), NONE, NONE)
        body += struct.pack("<2iI2di", *self.at(x, y), units(radius), first, last, units(width)) + struct.pack("<H", NONE) + bytes(5)
        self.streams["Arcs6"].append(b"\x01" + struct.pack("<I", len(body)) + body)

    def via(self, x, y, net, size=0.6, drill=0.3, first=TOP, last=BOTTOM):
        body = struct.pack("<BBBH8x", MULTI, 0x0C, 0, self.net(net)) + struct.pack("<4i", *self.at(x, y), units(size), units(drill)) + bytes([first, last])
        body = body.ljust(203, b"\0")
        self.streams["Vias6"].append(b"\x03" + struct.pack("<I", len(body)) + body)

    def fill(self, x0, y0, x1, y1, net="", layer=TOP, angle=0.0):
        body = struct.pack("<BBBH2xH4x", layer, 0x0C, 0, self.net(net), NONE) + struct.pack("<4id", *self.at(x0, y0), *self.at(x1, y1), angle) + bytes(5)
        self.streams["Fills6"].append(b"\x06" + struct.pack("<I", len(body)) + body)

    def region(self, outline, net="", layer=TOP, polygon=NONE, holes=(), part=None, **more):
        text = fields(V7_LAYER="TOP" if layer == TOP else "BOTTOM", KIND=0, **more)
        body = struct.pack("<BBB3H5xH2xI", layer, 0x0C, 0, self.net(net), polygon, NONE if part is None else part, len(holes), len(text)) + text
        for loop in (outline, *holes):
            body += struct.pack("<I", len(loop)) + b"".join(struct.pack("<2d", *map(float, self.at(x, y))) for x, y in loop)
        self.streams["Regions6"].append(b"\x0b" + struct.pack("<I", len(body)) + body)

    def polygon(self, net, outline, layer="TOP", poured=True, kind="Polygon", **more):
        """A polygon pour filled to its outline; with poured=False only the outline. Returns its number."""
        index = len(self.streams["Polygons6"])
        shape = [(x + self.origin[0], y + self.origin[1]) for x, y in outline]
        self.streams["Polygons6"].append(fields(LAYER=layer, POLYGONTYPE=kind, HATCHSTYLE="Solid", TRACKWIDTH="8mil", **corners(shape + [shape[0]]), POURINDEX=index, NAME="", NET=self.net(net), **more))
        if poured:
            self.region(outline, net, TOP if layer == "TOP" else BOTTOM, polygon=index)
        return index

    def text(self, text, x, y, height=1.0, stroke=0.15, layer=TOP_OVERLAY, component=None, reference=False, comment=False):
        body = struct.pack("<B6xH4x", layer, NONE if component is None else component) + struct.pack("<3i", *self.at(x, y), units(height)) + struct.pack("<HdBi", 1, 0.0, 0, units(stroke))
        body += bytes([comment, reference, 0, 0, 0, 0]) + bytes(64) + b"\0" + struct.pack("<iI", 0, len(self.wide)) + bytes(4)
        assert len(body) == 123
        self.wide.append(text)
        plain = text.encode("cp1252", errors="replace")[:255]
        self.streams["Texts6"].append(b"\x05" + struct.pack("<I", len(body)) + body + struct.pack("<I", len(plain) + 1) + bytes([len(plain)]) + plain)

    def rule(self, kind, name, first="All", second="All", priority=1, **values):
        self.streams["Rules6"].append(fields(RULEKIND=kind, NAME=name, ENABLED="TRUE", PRIORITY=priority, SCOPE1EXPRESSION=first, SCOPE2EXPRESSION=second, **values))

    def net_class(self, name, *nets):
        self.streams["Classes6"].append(fields(NAME=name, KIND=0, SUPERCLASS="FALSE", **{f"M{index}": net for index, net in enumerate(nets)}))

    def pair(self, name, positive, negative):
        self.streams["DifferentialPairs6"].append(fields(NAME=name, POSITIVENETNAME=positive, NEGATIVENETNAME=negative))

    # ---- the file -----------------------------------------------------------------------------

    def stack(self):
        """Top, insulation, (plane, insulation,) bottom, with solder mask outside, as V9_STACK_LAYER entries."""
        layers = [("Top Solder", 0x0103000A, dict(DIELTYPE=3, DIELHEIGHT=mil(0.01), DIELCONST="3.500")), ("Top Layer", 0x01000001, dict(COPTHICK=mil(0.035)))]
        if self.planes:
            layers += [("Dielectric 1", 0x01040001, dict(DIELTYPE=2, DIELHEIGHT=mil(self.insulation), DIELCONST="4.300", DIELMATERIAL="FR-4")), ("Ground", 0x01010001, dict(COPTHICK=mil(0.035)))]
        layers += [("Dielectric 2", 0x01040002, dict(DIELTYPE=1, DIELHEIGHT=mil(self.insulation), DIELCONST="4.300", DIELMATERIAL="FR-4")), ("Bottom Layer", 0x0100FFFF, dict(COPTHICK=mil(0.035))),
                   ("Bottom Solder", 0x0103000B, dict(DIELTYPE=3, DIELHEIGHT=mil(0.01), DIELCONST="3.500"))]
        values = {}
        for index, (name, code, more) in enumerate(layers):
            values.update({f"V9_STACK_LAYER{index}_NAME": name, f"V9_STACK_LAYER{index}_LAYERID": code})
            values.update({f"V9_STACK_LAYER{index}_{key}": value for key, value in more.items()})
        return values

    def data(self):
        width, height = self.size
        outline = [(self.origin[0] + x, self.origin[1] + y) for x, y in ((0, 0), (width, 0), (width, height), (0, height), (0, 0))]
        settings = fields(KIND="Protel_Advanced_PCB", VERSION="5.01", DATE="1/1/2026", ORIGINX=mil(self.origin[0]), ORIGINY=mil(self.origin[1]), **corners(outline), **self.stack())
        streams = {"FileHeader": struct.pack("<I", 21) + "PCB 6.0 Binary File".encode("cp1252"), "Board6/Data": texts([settings]),
                   "Nets6/Data": texts([fields(NAME=name) for name in self.net_names])}
        for name, records in self.streams.items():
            prefixed = name in ("Rules6",)
            binary = name in ("Pads6", "Tracks6", "Vias6", "Arcs6", "Fills6", "Regions6", "Texts6")
            streams[f"{name}/Data"] = b"".join(records) if binary else texts(records, b"\0\0" if prefixed else b"")
        streams["WideStrings6/Data"] = b"".join(struct.pack("<2I", index, 2 * len(text) + 2) + text.encode("utf-16-le") + b"\0\0" for index, text in enumerate(self.wide))
        return compound_file({name: data for name, data in streams.items() if data})

    def write(self, folder, name="test"):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.PcbDoc").write_bytes(self.data())
        return folder / f"{name}.PcbDoc"


def schematic(parts):
    """A .SchDoc. parts: [(unique id, designator, comment, {parameter: value}, {pin number: (name, electrical code)})]

    A third entry for a pin, True, puts a No ERC cross on its end. The pins point in all four directions in turn.
    """
    records = [fields(HEADER="Protel for Windows - Schematic Capture Binary File Version 5.0")]
    for unique, designator, comment, parameters, pins in parts:
        owner = len(records) - 1
        records.append(fields(RECORD=1, LIBREFERENCE=comment, COMPONENTDESCRIPTION=parameters.get("Description", f"{comment} description"), CURRENTPARTID=1, UNIQUEID=unique))
        for index, (number, (name, electrical, *cross)) in enumerate(pins.items()):
            x, y, turn = 100 * (owner + 1), 50 * index, index % 4
            records.append(fields(RECORD=2, OWNERINDEX=owner, OWNERPARTID=1, NAME=name, DESIGNATOR=number, LOCATION__X=x, LOCATION__Y=y, PINLENGTH=30, PINCONGLOMERATE=56 + turn,
                                  **({"ELECTRICAL": electrical} if electrical else {})))
            if cross:
                records.append(fields(RECORD=22, OWNERPARTID=-1, LOCATION__X=x + (30, 0, -30, 0)[turn], LOCATION__Y=y + (0, 30, 0, -30)[turn]))
        records.append(fields(RECORD=34, OWNERINDEX=owner, NAME="Designator", TEXT=designator))
        for name, value in {"Comment": comment, **parameters}.items():
            records.append(fields(RECORD=41, OWNERINDEX=owner, NAME=name, TEXT=value))
    return compound_file({"FileHeader": b"".join(struct.pack("<I", len(record)) + record for record in records), "Storage": b"\x19\0\0\0|HEADER=Icon storage\0"})


def project(folder, documents, variants=None, name="test"):
    """A .PrjPcb that lists documents; variants: {name: [designators that are not fitted]}"""
    lines = ["[Design]", "Version=1.0"]
    for index, document in enumerate(documents, 1):
        lines += [f"[Document{index}]", f"DocumentPath={document}", "AnnotationEnabled=1"]
    for index, (title, omitted) in enumerate((variants or {}).items(), 1):
        lines += [f"[ProjectVariant{index}]", f"Description={title}", f"VariationCount={len(omitted)}"]
        lines += [f"Variation{number}=Designator={designator}|UniqueId=\\X{number}|Kind=1|AlternatePart=" for number, designator in enumerate(omitted, 1)]
    path = folder / f"{name}.PrjPcb"
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("cp1252"))
    return path
