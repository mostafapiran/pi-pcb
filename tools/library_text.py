"""Text helpers of build_database.py: Markdown tables, formulas as plain text, numbers with units, standard names."""
from __future__ import annotations

import re

# ---- Markdown -----------------------------------------------------------------------------------

LINK = re.compile(r"\[([^\]]*)\]\(((?:[^()\s]|\([^()\s]*\))+)\)")


def table_rows(text):
    """Cells of every Markdown table row, header and rule lines left out."""
    lines = text.splitlines()
    for number, line in enumerate(lines):
        if not line.startswith("|") or re.fullmatch(r"\|[\s:|-]+\|", line.strip()):
            continue
        following = lines[number + 1].strip() if number + 1 < len(lines) else ""
        if re.fullmatch(r"\|[\s:|-]+\|", following):            # the header row
            continue
        cells = re.split(r"(?<!\\)\|", line.strip())[1:-1]
        yield [cell.strip().replace("\\|", "|") for cell in cells]


def without_links(text):
    return LINK.sub(r"\1", text)


# ---- LaTeX to text ------------------------------------------------------------------------------

_SYMBOLS = {
    "approx": "≈", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠", "ne": "≠", "pm": "±", "times": "×", "cdot": "·", "ll": "≪", "gg": "≫",
    "lesssim": "≲", "gtrsim": "≳", "propto": "∝", "infty": "∞", "sum": "Σ", "int": "∫", "partial": "∂", "subseteq": "⊆", "in": "∈", "to": "→",
    "rightarrow": "→", "Rightarrow": "⇒", "Omega": "Ω", "omega": "ω", "mu": "µ", "Delta": "Δ", "delta": "δ", "theta": "θ", "Theta": "Θ",
    "varepsilon": "ε", "epsilon": "ε", "lambda": "λ", "pi": "π", "sigma": "σ", "tau": "τ", "eta": "η", "rho": "ρ", "phi": "φ", "varphi": "φ", "Phi": "Φ",
    "alpha": "α", "beta": "β", "gamma": "γ", "Gamma": "Γ", "kappa": "κ", "nu": "ν", "xi": "ξ", "zeta": "ζ", "psi": "ψ", "ell": "l", "degree": "°",
    "circ": "°", "prime": "'", "lvert": "|", "rvert": "|", "vert": "|", "mid": "|", "ldots": "…", "dots": "…", "cdots": "…", "quad": " ", "qquad": " ",
}
_WORDS = ("ln", "log", "exp", "sin", "cos", "tan", "min", "max", "arg")


def _braced(text, start):
    """End index of the brace group that opens at start."""
    depth = 0
    for index in range(start, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return index
    return len(text) - 1


def _command(formula, name, arguments, build):
    pattern = re.compile(r"\\" + name + r"\s*(?=\{)")
    while True:
        match = pattern.search(formula)
        if not match:
            return formula
        parts = []
        position = match.end()
        for _ in range(arguments):
            if position >= len(formula) or formula[position] != "{":
                break
            end = _braced(formula, position)
            parts.append(formula[position + 1:end])
            position = end + 1
        if len(parts) < arguments:
            return formula
        formula = formula[:match.start()] + build(*parts) + formula[position:]


def formula_text(formula):
    formula = re.sub(r"\^\s*\{?\\circ\}?", "°", formula)
    formula = re.sub(r"\\([A-Za-z]+)", lambda match: _SYMBOLS.get(match.group(1), match.group(0)), formula)      # before \mathrm is opened: \mu\mathrm{A}
    formula = re.sub(r"\\(?:mathrm|text|mathit|operatorname|mathbf|textrm)\s*([A-Za-z])(?![A-Za-z{])", r"\1", formula)
    for name in ("mathrm", "text", "mathit", "operatorname", "mathbf", "textrm", "overline", "bar", "hat", "vec"):
        formula = _command(formula, name, 1, lambda inner: inner)
    for name in ("dfrac", "tfrac", "frac"):
        formula = _command(formula, name, 2, lambda top, bottom: f"({top})/({bottom})")
    formula = _command(formula, "sqrt", 1, lambda inner: f"√({inner})")
    formula = re.sub(r"\\(?:left|right|big|Big|bigl|bigr)\b\.?", "", formula)
    formula = re.sub(r"\\([,;:! ])", " ", formula)
    formula = formula.replace("\\%", "%").replace("\\_", "_").replace("\\&", "&").replace("\\#", "#").replace("~", " ")
    formula = re.sub(r"\\([A-Za-z]+)(?=(.?))", lambda match: _SYMBOLS.get(match.group(1), match.group(1) + (" " if match.group(1) in _WORDS and (match.group(2).isalnum() or match.group(2) == "\\") else "")), formula)
    formula = re.sub(r"_\{([^{}]*)\}", r"_\1", formula)
    formula = re.sub(r"\^\{([^{}]{1,3})\}", r"^\1", formula)
    formula = re.sub(r"\^\{([^{}]*)\}", r"^(\1)", formula)
    formula = formula.replace("{", "").replace("}", "")
    formula = re.sub(r"Δ (?=[A-Za-z])", "Δ", formula)
    return re.sub(r"\s+", " ", formula).strip()


def plain(text):
    """Readable text: formulas written out, links and emphasis removed, list and table layout kept."""
    text = re.sub(r"\\\[(.+?)\\\]", lambda match: " " + formula_text(match.group(1)) + " ", text, flags=re.S)
    text = re.sub(r"\\\((.+?)\\\)", lambda match: formula_text(match.group(1)), text, flags=re.S)
    text = without_links(text)
    text = text.replace("**", "").replace("`", "")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


# ---- numbers with units -------------------------------------------------------------------------

# unit: (quantity, base unit, factor to the base unit). Lengths stay in mm, areas in mm2, temperatures in degrees Celsius.
UNITS = {
    "mm": ("length", "mm", 1), "µm": ("length", "mm", 1e-3), "um": ("length", "mm", 1e-3), "nm": ("length", "mm", 1e-6), "cm": ("length", "mm", 10),
    "m": ("length", "mm", 1e3), "km": ("length", "mm", 1e6), "mil": ("length", "mm", 0.0254), "mils": ("length", "mm", 0.0254), "inch": ("length", "mm", 25.4),
    "mm²": ("area", "mm2", 1), "mm^2": ("area", "mm2", 1), "cm^2": ("area", "mm2", 100), "m^2": ("area", "mm2", 1e6), "mm³": ("volume", "mm3", 1),
    "kV": ("voltage", "V", 1e3), "V": ("voltage", "V", 1), "mV": ("voltage", "V", 1e-3), "µV": ("voltage", "V", 1e-6),
    "A": ("current", "A", 1), "mA": ("current", "A", 1e-3), "µA": ("current", "A", 1e-6), "nA": ("current", "A", 1e-9), "pA": ("current", "A", 1e-12),
    "MΩ": ("resistance", "ohm", 1e6), "GΩ": ("resistance", "ohm", 1e9), "kΩ": ("resistance", "ohm", 1e3), "Ω": ("resistance", "ohm", 1), "ohm": ("resistance", "ohm", 1),
    "mΩ": ("resistance", "ohm", 1e-3),
    "F": ("capacitance", "F", 1), "mF": ("capacitance", "F", 1e-3), "µF": ("capacitance", "F", 1e-6), "nF": ("capacitance", "F", 1e-9), "pF": ("capacitance", "F", 1e-12),
    "mH": ("inductance", "H", 1e-3), "µH": ("inductance", "H", 1e-6), "nH": ("inductance", "H", 1e-9), "pH": ("inductance", "H", 1e-12),
    "h": ("time", "s", 3600), "hours": ("time", "s", 3600), "min": ("time", "s", 60), "s": ("time", "s", 1), "ms": ("time", "s", 1e-3), "µs": ("time", "s", 1e-6),
    "ns": ("time", "s", 1e-9), "ps": ("time", "s", 1e-12), "fs": ("time", "s", 1e-15),
    "GHz": ("frequency", "Hz", 1e9), "MHz": ("frequency", "Hz", 1e6), "kHz": ("frequency", "Hz", 1e3), "Hz": ("frequency", "Hz", 1),
    "Gbit/s": ("data rate", "bit/s", 1e9), "Mbit/s": ("data rate", "bit/s", 1e6), "Gb/s": ("data rate", "bit/s", 1e9), "Mb/s": ("data rate", "bit/s", 1e6),
    "MT/s": ("data rate", "transfer/s", 1e6), "GT/s": ("data rate", "transfer/s", 1e9),
    "kW": ("power", "W", 1e3), "W": ("power", "W", 1), "mW": ("power", "W", 1e-3), "µW": ("power", "W", 1e-6),
    "J": ("energy", "J", 1), "mJ": ("energy", "J", 1e-3), "µJ": ("energy", "J", 1e-6),
    "dBm": ("level", "dBm", 1), "dBc": ("level", "dBc", 1), "dBi": ("level", "dBi", 1), "dBA": ("level", "dBA", 1), "dB": ("ratio in dB", "dB", 1), "dB/km": ("loss per length", "dB/km", 1),
    "°C": ("temperature", "degC", 1), "K": ("temperature difference", "K", 1), "K/W": ("thermal resistance", "K/W", 1), "W/(m K)": ("thermal conductivity", "W/(m K)", 1),
    "%": ("share", "%", 1), "ppm": ("share", "%", 1e-4), "ppm/K": ("temperature coefficient", "ppm/K", 1), "µm/V": ("spacing per voltage", "mm/V", 1e-3),
    "degrees": ("angle", "deg", 1), "degree": ("angle", "deg", 1), "°": ("angle", "deg", 1),
    "kN": ("force", "N", 1e3), "N": ("force", "N", 1), "g": ("mass or acceleration", "g", 1), "bar": ("pressure", "Pa", 1e5), "kPa": ("pressure", "Pa", 1e3), "Pa": ("pressure", "Pa", 1),
    "MPa": ("pressure", "Pa", 1e6), "FIT": ("failure rate", "FIT", 1),
}
_UNIT = "|".join(re.escape(unit) for unit in sorted(UNITS, key=len, reverse=True))
_NUMBER = r"(?:\d{1,3}(?: \d{3})+|\d+)(?:\.\d+)?"
VALUE = re.compile(
    rf"(?<![\w.\-/])(?P<sign>[-−±]?)(?P<list>(?:{_NUMBER}, )*{_NUMBER}(?:,? (?:and|or) {_NUMBER})?|{_NUMBER})"
    rf"(?:\s?(?:to|–|-)\s?(?P<high>{_NUMBER}))?\s?(?P<unit>{_UNIT})(?![\w/^²³])")
_BEFORE = (
    ("min", re.compile(r"(?:at least|minimum(?: of)?|not less than|no less than|more than|greater than|above|over|exceeds?|≥|>|from)\s*$", re.I)),
    ("max", re.compile(r"(?:at most|up to|no more than|not more than|less than|below|under|within|maximum(?: of)?|≤|<|limited to|limits? it to)\s*$", re.I)),
    ("about", re.compile(r"(?:about|around|approximately|roughly|near|nearly|nearer|typically|typical|nominal|≈|usually|often|commonly)\s*$", re.I)),
)
_AFTER = (
    ("min", re.compile(r"^\s*(?:or (?:more|above|higher|longer|thicker)|and above|minimum)", re.I)),
    ("max", re.compile(r"^\s*(?:or (?:less|below|lower|shorter)|and below|maximum)", re.I)),
)


def sentences(text):
    text = re.sub(r"\s+", " ", text)
    return [part.strip() for part in re.split(r"(?<!Rev\.)(?<!Fig\.)(?<!No\.)(?<!vs\.)(?<!pp\.)(?<!e\.g\.)(?<!i\.e\.)(?<=[.!?;])\s+(?=[A-Z0-9(])", text) if part.strip()]


def _bound(before, after):
    for name, pattern in _BEFORE:
        if pattern.search(before):
            return name
    for name, pattern in _AFTER:
        if pattern.search(after):
            return name
    return ""


def values(text):
    """[{quantity, base_unit, bound, low, high, unit, value_text, context}] of a plain text."""
    found = []
    for sentence in sentences(text):
        for match in VALUE.finditer(sentence):
            unit = match.group("unit")
            quantity, base, factor = UNITS[unit]
            if unit in ("s", "m", "A", "g", "h", "N", "K", "F", "V") and re.search(r"[A-Za-z]$", sentence[:match.start()].rstrip()[-1:] or " ") and match.group("list").isdigit() \
                    and re.search(r"\b(?:revision|rev|figure|fig|table|clause|class|type|guide)\.?\s*$", sentence[:match.start()], re.I):
                continue
            numbers = [float(number.replace(" ", "")) for number in re.findall(_NUMBER, match.group("list"))]
            sign = -1 if match.group("sign") in ("-", "−") else 1
            bound = _bound(sentence[:match.start()], sentence[match.end():])
            high = match.group("high")
            if high and len(numbers) == 1:
                spans = [(numbers[0], float(high.replace(" ", "")))]
            else:
                spans = [(number, number) for number in numbers]
                if high:
                    spans[-1] = (numbers[-1], float(high.replace(" ", "")))
            for low, top in spans:
                low, top = sorted((sign * low, sign * top)) if sign < 0 else (low, top)
                found.append({"quantity": quantity, "base_unit": base, "bound": bound, "low": float(f"{low * factor:.9g}"), "high": float(f"{top * factor:.9g}"),
                              "unit": unit, "value_text": match.group(0).strip(), "context": sentence[:400]})
    return found


# ---- names of standards -------------------------------------------------------------------------

_FAMILY = {                              # a reference to the whole family, listed under its main part
    "IEC 60601": "IEC 60601-1", "IEC 60664": "IEC 60664-1", "IEC 61131": "IEC 61131-2", "IEC 60825": "IEC 60825-1", "ISO 26262": "ISO 26262-5", "ISO 11898": "ISO 11898-2",
    "ISO 6722": "ISO 6722-1", "IEC 62380": "IEC TR 62380",
}
_NAMES = (
    (re.compile(r"\bECSS-([EMQSU])-(ST|HB|AS)-(\d{2}(?:-\d{2})?)([A-C])?(?:\s?Rev\.?\s?(\d))?"),
     lambda m: (f"ECSS-{m[1]}-{m[2]}-{m[3]}", " ".join(part for part in (m[4] or "", f"Rev.{m[5]}" if m[5] else "") if part))),
    (re.compile(r"\bIPC/(WHMA-A|JEDEC)-(\d{3,4})([A-Z])?\b"), lambda m: (f"IPC/{m[1]}-{m[2]}", m[3] or "")),
    (re.compile(r"\bIPC-7711/21([A-Z])?\b"), lambda m: ("IPC-7711/21", m[1] or "")),
    (re.compile(r"\bIPC-(HDBK-|TM-|A-|D-|CC-|SM-|FC-)?(\d{3,4})([A-Z](?: WAM\d)?)?(?![A-Za-z\d])"), lambda m: (f"IPC-{m[1] or ''}{m[2]}", m[3] or "")),
    (re.compile(r"\bJ-STD-(\d{3})([A-Z])?\b"), lambda m: (f"J-STD-{m[1]}", m[2] or "")),
    (re.compile(r"\b(IEC(?: (?:TR|TS))?|ISO(?:/IEC)?|EN(?: IEC)?|UL|CISPR) (\d{2,6}(?: \d{3})?(?:-\d+)*)(?::(\d{4}))?(?: edition (\d))?"),
     lambda m: (f"{m[1]} {m[2]}", m[3] or (f"{m[4]}.0" if m[4] else ""))),
    (re.compile(r"\bTIA(?:/EIA)?-(\d{3})([A-Z])?\b"), lambda m: (f"TIA-{m[1]}", m[2] or "")),
    (re.compile(r"\b(?:ANSI/)?VITA (57\.\d)(?:-(\d{4}))?"), lambda m: (f"ANSI/VITA {m[1]}", m[2] or "")),
    (re.compile(r"\bIEEE (?:Std )?(802\.\d+)[a-z]{0,2}(?:-(\d{4}))?"), lambda m: (f"IEEE {m[1]}", m[2] or "")),
    (re.compile(r"\bJESD(\d+(?:-[A-Z]?\d+)*)([A-Z])?\b"), lambda m: (f"JESD{m[1]}", m[2] or "")),
    (re.compile(r"\b(?:ANSI/ESDA/JEDEC )?JS-001(?:-(\d{4}))?"), lambda m: ("JS-001", m[1] or "")),
    (re.compile(r"\bNASA-STD-(\d+(?:\.\d+)?)([A-Z])?\b"), lambda m: (f"NASA-STD-{m[1]}", m[2] or "")),
    (re.compile(r"\bMIL-(STD|PRF|HDBK|DTL)-(\d+)([A-Z])?\b"), lambda m: (f"MIL-{m[1]}-{m[2]}", m[3] or "")),
    (re.compile(r"\bSFF-(\d{4})(?: Rev\.? ?([\w.]+))?"), lambda m: (f"SFF-{m[1]}", (m[2] or "").rstrip("."))),
    (re.compile(r"\bAEC-Q(\d{3})\b"), lambda m: (f"AEC-Q{m[1]}", "")),
    (re.compile(r"\bITU-T ([A-Z]\.\d+)(?:\.[A-D]\b)?"), lambda m: (f"ITU-T {m[1]}", "")),
    (re.compile(r"(?<!ITU-T )\bG\.(65[27])\b"), lambda m: (f"ITU-T G.{m[1]}", "")),
    (re.compile(r"\bETSI TS (\d{3} \d{3})\b"), lambda m: (f"ETSI TS {m[1]}", "")),
    (re.compile(r"\bEN 300 220-2(?: V([\d.]+\d))?"), lambda m: ("EN 300 220-2", f"V{m[1]}" if m[1] else "")),
    (re.compile(r"\b(?:NAMUR )?NE 43\b"), lambda m: ("NAMUR NE 43", "")),
    (re.compile(r"\b(47 CFR(?: Part)? 15|21 CFR 1040\.10)(?:[.\d]*)"), lambda m: (m[1].replace(" Part", ""), "")),
    (re.compile(r"\bUM(10204|11732)\b(?: Rev\.? ?([\d.]+\d))?"), lambda m: (f"UM{m[1]}", f"Rev. {m[2]}" if m[2] else "")),
    (re.compile(r"\bERC(?: Recommendation| REC)? 70-03\b"), lambda m: ("ERC 70-03", "")),
)
_MORE_IEC = re.compile(r"(?:,| or| and) (\d{5}(?:-\d+)*)")


def standards(text):
    """[(code, edition, as written)] for every standard a text names, without repeats."""
    found = {}
    taken = []
    for pattern, build in _NAMES:
        for match in pattern.finditer(text):
            if any(start < match.end() and match.start() < end for start, end in taken):
                continue
            taken.append(match.span())
            code, edition = build(match)
            if code.startswith("EN 300 220"):
                code = "EN 300 220-2"
            as_written = re.sub(r"\s+", " ", match.group(0)).strip()
            found.setdefault((_FAMILY.get(code, code), edition), as_written)
            if code.startswith("IEC "):                       # "IEC 62368-1, 61010-1 or 60601-1"
                position = match.end()
                while True:
                    more = _MORE_IEC.match(text, position)
                    if not more:
                        break
                    found.setdefault((_FAMILY.get("IEC " + more.group(1), "IEC " + more.group(1)), ""), "IEC " + more.group(1))
                    position = more.end()
    return [(code, edition, as_written) for (code, edition), as_written in found.items()]
