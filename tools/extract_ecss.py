"""Take the numbered requirements out of an ECSS standard (PDF) and write them as JSON.

    uv run --with pypdfium2 python tools/extract_ecss.py sources/standards/ECSS-Q-ST-70-12C-Rev1.pdf

ECSS standards are free to read but copyrighted. The result is for searching on this computer; it is
not part of the plugin package. build_database.py reads the JSON files, so the PDF library is needed
only for this step.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

IDENTIFIER = re.compile(r"^(ECSS-[EMQSU]-(?:ST|AS)-\d{2}(?:-\d{2})?_\d{6,8})\s*$")
HEADING = re.compile(r"^((?:\d{1,2}|[A-Z])(?:\.\d{1,2}){0,5})\s+([A-Z][^\n]{2,110})$")
ANNEX = re.compile(r"^Annex ([A-Z]) \(")
LETTER = re.compile(r"^([a-z])\.\s")
MODALITY = re.compile(r"\b(shall|should|may)\b")


def page_texts(path):
    import pypdfium2
    document = pypdfium2.PdfDocument(Path(path).read_bytes())
    texts = []
    for number in range(len(document)):
        page = document[number]
        texts.append(page.get_textpage().get_text_bounded())
        page.close()
    return texts


def _follows(number, previous):
    before = previous.split(".")[0] if previous else "0"
    return before.isdigit() and int(number) - int(before) in (1, 2)


def _is_heading(match, previous):
    """Headings count upwards; a table row such as '10 Heat sinks' in the wrong place does not."""
    parts = match.group(1).split(".")
    if len(parts) == 1:
        if not parts[0].isdigit():
            return False
        before = previous.split(".")[0] if previous else "0"
        return before.isdigit() and int(parts[0]) - int(before) in (0, 1, 2)
    if match.group(2).rstrip().endswith((",", ".", ";")):
        return False
    return True


def clauses(texts):
    """[{id, page, clause, letter, heading, modality, text}] in document order."""
    found = []
    clause = heading = ""
    current = None
    for page_number, text in enumerate(texts, 1):
        lines = [line.strip() for line in text.replace("\r", "").split("\n")]
        lines = lines[3:] if len(lines) > 3 and lines[0].startswith("ECSS-") else lines
        if sum("...." in line for line in lines) > 5:          # table of contents
            continue
        chapter = ""
        for line in lines:
            if not line:
                continue
            if chapter:                                         # "10" on one line, "Heat sinks ..." on the next
                line, chapter = f"{chapter} {line}", ""
            elif re.fullmatch(r"\d{1,2}", line) and _follows(line, clause):
                chapter = line
                continue
            identifier = IDENTIFIER.match(line)
            if identifier:
                current = {"id": identifier.group(1), "page": page_number, "clause": clause, "heading": heading, "lines": []}
                found.append(current)
                continue
            title = HEADING.match(line)
            if title and _is_heading(title, clause):
                clause, heading = title.group(1), title.group(2).strip()
                current = None
                continue
            if ANNEX.match(line):
                clause, heading = "Annex " + ANNEX.match(line).group(1), line
                current = None
                continue
            if current is not None:
                current["lines"].append(line)
    result = []
    for entry in found:
        text = re.sub(r"\s+", " ", " ".join(entry.pop("lines"))).strip()
        if not text:
            continue
        letter = LETTER.match(text)
        requirement = re.split(r"\sNOTE\b", text, maxsplit=1)[0]
        modality = MODALITY.search(requirement)
        entry["letter"] = letter.group(1) if letter else ""
        entry["modality"] = modality.group(1) if modality else ""
        entry["text"] = text
        if "<<deleted" in text and len(text) < 80:
            entry["kind"] = "deleted"
        elif text.startswith(("Table ", "Figure ")):
            entry["kind"] = text.split()[0].lower()
        else:
            entry["kind"] = "requirement"
        result.append(entry)
    return result


def main(arguments):
    for name in arguments:
        source = Path(name)
        entries = clauses(page_texts(source))
        target = source.with_name(source.stem.lower() + "-clauses.json")
        target.write_text(json.dumps(entries, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
        print(f"{target}: {len(entries)} numbered entries, {sum(entry['kind'] == 'deleted' for entry in entries)} of them deleted by ECSS")


if __name__ == "__main__":
    main(sys.argv[1:])
