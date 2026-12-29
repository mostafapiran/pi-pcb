"""The list of standards for build_database.py: read from the collection's status page, completed with names it does not list."""
from __future__ import annotations

import re

import library_text

READ_ON = "27 December 2026"
_GUIDE = re.compile(r"\[(\d{2,3})\]\(")

# Interface rows of the status page: name in the page -> [(code, edition, published)]. Each edition is looked up in the row's text.
INTERFACES = {
    "DDR4 SDRAM": [("JESD79-4", "D", "July 2021")],
    "DDR5 SDRAM": [("JESD79-5", "D", "November 2025")],
    "LPDDR4, LPDDR4X": [("JESD209-4", "E", "June 2024"), ("JESD209-4-1", "B", "May 2025")],
    "LPDDR5, LPDDR5X": [("JESD209-5", "C", "July 2023")],
    "LPDDR6": [("JESD209-6", "original", "July 2025")],
    "e.MMC": [("JESD84-B51", "B", "September 2025")],
    "SD card, simplified physical layer": [("SD Physical Layer", "9.10", "December 2023")],
    "PCI Express base": [("PCI Express Base", "7.1", "September 2026")],
    "PCI Express card (CEM)": [("PCI Express CEM", "6.0.1", "March 2025")],
    "USB4": [("USB4", "2.0", "April 2026")],
    "USB Type-C": [("USB Type-C", "2.5", "April 2026")],
    "USB Power Delivery": [("USB Power Delivery", "3.3", "November 2026")],
    "HDMI": [("HDMI", "2.2", "June 2025")],
    "DisplayPort": [("DisplayPort", "2.1b", "January 2025")],
    "MIPI D-PHY": [("MIPI D-PHY", "3.6", "September 2025")],
    "MIPI C-PHY": [("MIPI C-PHY", "3.1", "December 2025")],
    "MIPI CSI-2 for cameras": [("MIPI CSI-2", "4.2", "December 2025")],
    "MIPI DSI-2 for displays": [("MIPI DSI-2", "2.2", "July 2024")],
    "Ethernet": [("IEEE 802.3", "2022", "2022")],
    "Wi-Fi": [("IEEE 802.11", "2024", "2024")],
    "Bluetooth": [("Bluetooth Core", "7.0", "November 2026")],
    "I²C": [("UM10204", "Rev. 7.0", "October 2021")],
    "SMBus": [("SMBus", "3.3.1", "October 2024")],
    "I²S": [("UM11732", "Rev. 3.0", "February 2022")],
    "CAN physical layer": [("ISO 11898-2", "2026", "2026")],
    "IO-Link": [("IO-Link", "V1.1.5", "October 2025")],
    "FMC and FMC+": [("ANSI/VITA 57.1", "2019", "2019"), ("ANSI/VITA 57.4", "2018", "2018")],
    "SFP+ management": [("SFF-8472", "12.5a", "January 2026")],
    "Optical module management": [("OIF CMIS", "5.4", "May 2026")],
    "SIM terminal interface": [("ETSI TS 102 221", "V18.4.0", "May 2026")],
    "Short range radio in the EU": [("EN 300 220-2", "V3.3.1", "March 2025")],
    "Short range radio, CEPT": [("ERC 70-03", "October 2026", "9 October 2026")],
    "Current loop fault signal": [("NAMUR NE 43", "2021", "July 2021")],
    "Single-mode fibre": [("ITU-T G.652", "2024", "August 2024"), ("ITU-T G.657", "2024", "August 2024")],
    "Safe listening": [("ITU-T H.870", "2022", "March 2022")],
    "Gerber": [("Gerber Layer Format", "2026.05", "May 2026")],
    # qualification and vehicles
    "Automotive components": [("AEC-Q100", "J1", ""), ("AEC-Q101", "E", ""), ("AEC-Q104", "A", ""), ("AEC-Q200", "E", "")],
    "Component stress tests": [("JESD47", "N", "August 2026")],
    "Temperature cycling": [("JESD22-A104", "F.01", "April 2023")],
    "Component ESD, human body model": [("JS-001", "2024", "October 2024")],
    "Vehicle supply transients": [("ISO 7637-2", "2011", "2011")],
    "Vehicle electrical loads": [("ISO 16750-2", "2023", "2023")],
    "Functional safety, hardware": [("ISO 26262-5", "2018", "2018")],
}

REPLACED = {                             # code: (title, status, replaced by, note)
    "IEC 60950-1": ("Information technology equipment, safety", "withdrawn", "IEC 62368-1", "Withdrawn on 29 March 2024."),
    "IEC TR 62380": ("Reliability data handbook", "obsolete", "IEC 61709", "ISO 26262-11 still carries its model."),
    "IPC-2252": ("RF and microwave board design", "superseded", "IPC-2228", "Superseded in October 2022."),
    "IPC-6016": ("HDI boards, performance", "superseded", "IPC-6012, IPC-6013 or IPC-6018", ""),
    "IPC-SM-782": ("Surface mount land patterns", "superseded", "IPC-7352", "Superseded by IPC-7351, which is itself no longer maintained."),
    "IPC-1601": ("Printed board handling and storage", "superseded", "IPC-1602", ""),
    "RS-274-D": ("Standard Gerber", "revoked", "Gerber Layer Format", "Revoked by the format owner; use Gerber with attributes."),
}

OTHER = {                                # named in rules but not in the status page: their editions were not looked up
    "EN 50332": "Sound pressure of portable music players with headphones",
    "IEC 60601-2-22": "Medical laser equipment",
    "IEC 60947-5-2": "Proximity switches",
    "IPC-7251": "Through-hole land patterns, a draft that was never published",
    "ISO 26262-11": "Functional safety of road vehicles, semiconductors",
    "ISO 6722-1": "Road vehicle cables, copper conductors",
    "ISO 7816-3": "Integrated circuit cards, electrical interface",
    "JESD79": "DDR SDRAM, the family of standards",
    "MIL-STD-883": "Test methods for microcircuits",
    "NASA-STD-8739.10": "Parts assurance",
    "NASA-STD-8739.4": "Cable harness workmanship",
    "SFF-8419": "SFP+ power and low-speed interface",
    "SFF-8431": "SFP+ high-speed interface",
    "SFF-8636": "Management of four-lane modules",
    "TIA-232": "Serial interface, single ended",
    "TIA-422": "Balanced digital interface",
    "TIA-485": "Balanced multipoint interface",
    "UL 746": "Polymeric materials",
    "UL 94": "Flammability of plastic materials",
    "ECSS-Q-ST-70-02": "Thermal vacuum outgassing test",
}

_PUBLISHERS = (
    ("IPC/WHMA", "IPC and WHMA"), ("IPC", "IPC"), ("J-STD", "IPC and JEDEC"), ("IEC", "IEC"), ("CISPR", "IEC"), ("ISO", "ISO"), ("EN 300", "ETSI"), ("EN ", "CENELEC"), ("ECSS", "ECSS"),
    ("NASA", "NASA"), ("JESD", "JEDEC"), ("JS-", "ESDA and JEDEC"), ("AEC", "Automotive Electronics Council"), ("IEEE", "IEEE"), ("ANSI/VITA", "VITA"), ("ITU", "ITU-T"),
    ("ETSI", "ETSI"), ("ERC", "CEPT"), ("NAMUR", "NAMUR"), ("SFF", "SNIA"), ("OIF", "OIF"), ("UM1", "NXP"), ("PCI", "PCI-SIG"), ("USB", "USB-IF"), ("MIPI", "MIPI Alliance"),
    ("HDMI", "HDMI Forum"), ("DisplayPort", "VESA"), ("SD ", "SD Association"), ("Bluetooth", "Bluetooth SIG"), ("SMBus", "SMBus Forum"), ("IO-Link", "IO-Link Community"),
    ("Gerber", "Ucamco"), ("RS-274", "Ucamco"), ("TIA", "TIA"), ("UL", "UL"), ("MIL", "US Department of Defense"), ("47 CFR", "FCC"), ("21 CFR", "FDA"),
)
_FREE = ("ECSS", "NASA", "ITU-T", "ETSI", "EN 300", "ERC", "47 CFR", "21 CFR", "UM1", "Gerber", "OIF", "IPC-TM", "SFF", "Bluetooth", "SMBus", "IO-Link", "USB", "MIL", "AEC", "SD ")
_MEMBERS = ("JESD", "JS-", "IEEE", "MIPI", "PCI", "HDMI", "DisplayPort")
_ADDENDA = {"A": "Automotive addendum to IPC-6012", "S": "Space addendum to IPC-6012", "M": "Medical addendum to IPC-6012"}


def access(code):
    if code.startswith(_FREE):
        return "free to read"
    return "registration or membership" if code.startswith(_MEMBERS) else "sold"


def publisher(code):
    return next((name for prefix, name in _PUBLISHERS if code.startswith(prefix)), "")


def _split_names(cell):
    names = []
    for part in library_text.without_links(cell).split(","):
        part = part.strip()
        if part.startswith("-") and names:                      # "IPC-2611, -2612"
            part = names[0].split("-")[0] + part
        names.append(part)
    return names


def _code(name):
    addendum = re.fullmatch(r"(IPC-\d{4})([A-Z])([ASM])", name)         # IPC-6012FA: an addendum to revision F
    if addendum:
        return name, addendum.group(2)
    named = library_text.standards(name)
    if len(named) == 1:
        return named[0][0], named[0][1] or "original"
    return name, ""


def _dates(cell, count):
    """One date per document: 'October and November 2022', '2022, 2025 and 2026', or one date for all."""
    text = cell.replace(", release list only", "").strip()
    parts = [part.strip() for part in re.split(r",| and ", text) if part.strip()]
    if len(parts) != count:
        return [text] * count
    for index in range(len(parts) - 2, -1, -1):
        if not re.search(r"\d{4}", parts[index]):
            parts[index] += " " + re.search(r"\d{4}", parts[index + 1]).group(0)
    return parts


def _section(text, start, end):
    begin = text.index(start)
    return text[begin:text.index(end, begin + len(start))]


def read(status_page, aliases):
    """({code: record}, [(guide id, code, name as written)]) from Reference/Standards-Status.md."""
    records = {}
    guide_links = []

    def add(code, title, edition="", published="", status="current", replaced_by="", stable_until="", url="", note="", guides="", as_written=""):
        code = aliases.get(code, code)
        records[code] = {"code": code, "title": title, "publisher": publisher(code), "edition": edition, "published": published, "status": status,
                         "replaced_by": replaced_by, "stable_until": stable_until, "access": access(code), "url": url, "note": note}
        for guide_id in _GUIDE.findall(guides):
            guide_links.append((guide_id, code, as_written or code))

    maintained = _section(status_page, "## Boards and assembly", "**No longer maintained.**")
    dormant = _section(status_page, "**No longer maintained.**", "## Safety, insulation and EMC")
    for block, status in ((maintained, "current"), (dormant, "no longer maintained")):
        for documents, title, published, guides in library_text.table_rows(block):
            names = _split_names(documents)
            replaced = "IPC-7352" if "see IPC-7352" in title else ""
            for name, date in zip(names, _dates(published, len(names))):
                code, edition = _code(name)
                note = "Named only in the publisher's list of recent releases on that day." if "release list only" in published else ""
                subject = _ADDENDA.get(code[-1]) if re.fullmatch(r"IPC-6012[A-Z]{2}", code) else re.sub(r", (?:see|replaces) .*", "", title)
                add(code, subject, edition, date, status, replaced, note=note, guides=guides, as_written=name,
                    url="https://www.electronics.org/ipc-document-revision-table")

    for document, title, edition, stable, guides in library_text.table_rows(_section(status_page, "## Safety, insulation and EMC", "## Interfaces and data formats")):
        link = library_text.LINK.search(document)
        number, _, date = edition.partition(", ")
        add(link.group(1), title, number, date, stable_until=stable, url=link.group(2), guides=guides)

    block = _section(status_page, "## Interfaces and data formats", "## Free to read in full")
    for interface, edition, guides in library_text.table_rows(block):
        link = library_text.LINK.search(interface)
        for code, version, published in INTERFACES[link.group(1)]:
            for piece in (version, published):
                if piece and piece not in ("original",) and piece.split()[-1] not in edition.replace("Core ", ""):
                    raise ValueError(f"The status page changed: {link.group(1)} no longer says {piece!r}; update INTERFACES in tools/standards_list.py")
            add(code, link.group(1), version, published, url=link.group(2), note=edition if edition.count(",") > 1 or ";" in edition else "", guides=guides)

    for document, date, use, guides in library_text.table_rows(_section(status_page, "## Free to read in full", "## Replaced or withdrawn")):
        link = library_text.LINK.search(document)
        named = library_text.standards(link.group(1))
        for code, edition, as_written in named:
            change = re.search(r"Change \d", link.group(1))
            edition = (edition + " " + change.group(0)) if change else edition
            add(code, use, edition or date, date, url=link.group(2), guides=guides, as_written=as_written)

    for code, (title, status, replaced_by, note) in REPLACED.items():
        add(code, title, status=status, replaced_by=replaced_by, note=note)
    for code, title in OTHER.items():
        if code not in records:
            add(code, title, status="not looked up")
    return records, guide_links


def edition_state(record, cited):
    """How a citation relates to the edition its publisher calls current."""
    if record["status"] == "not looked up":
        return "not looked up"
    if record["status"] == "no longer maintained":
        return "not maintained"
    if record["status"] != "current":
        return "replaced"
    if not cited:
        return "undated"
    normal = [re.sub(r"[\s.]|Rev", "", value).upper() for value in (cited, record["edition"], record["published"])]
    if normal[0] == normal[1] or normal[0] in normal[2] or (len(normal[0]) == 1 and normal[1].startswith(normal[0])):
        return "current edition"
    return "other edition"
