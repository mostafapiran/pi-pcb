"""Check JSON against KiCad's JSON schemas (draft-07), with the standard library only.

    python tools/schema_check.py --download build/schemas      fetch KiCad's present schemas, for a computer without KiCad

The schemas come from the folder that KICAD_SCHEMAS names, else from the installed KiCad. Covers the keywords
those schemas use and a few more; an unknown one is reported instead of being skipped, so that a newer schema cannot
pass by accident.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

_SILENT = {"$schema", "$id", "$comment", "title", "description", "default", "examples", "definitions"}
_KNOWN = _SILENT | {"$ref", "type", "properties", "required", "additionalProperties", "patternProperties", "minProperties", "items", "minItems", "maxItems", "uniqueItems",
                    "enum", "pattern", "minLength", "maxLength", "minimum", "maximum"}
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}
SCHEMAS = {"pcm.v1.schema.json": "https://go.kicad.org/pcm/schemas/v1", "pcm.v2.schema.json": "https://go.kicad.org/pcm/schemas/v2", "api.v1.schema.json": "https://go.kicad.org/api/schemas/v1"}


def kicad_schema(name):
    """A schema by its file name, for example 'pcm.v2.schema.json'; None when it is not on this computer."""
    given = os.environ.get("KICAD_SCHEMAS")
    if given and (Path(given) / name).exists():
        return json.loads((Path(given) / name).read_text(encoding="utf-8"))
    for base in (Path("C:/Program Files/KiCad"), Path("/usr/share/kicad"), Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")):
        for candidate in sorted(base.glob(f"**/schemas/{name}"), reverse=True) if base.exists() else ():
            return json.loads(candidate.read_text(encoding="utf-8"))
    return None


def download(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, url in SCHEMAS.items():
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pi-pcb-build"}), timeout=60) as response:
            data = response.read()
        json.loads(data)                                    # refuse an error page
        (folder / name).write_bytes(data)
        print(f"wrote {folder / name}")


def errors(value, schema, root=None, where="$"):
    """All problems of value against schema, as readable lines; empty when it fits."""
    root = root or schema
    found = []
    unknown = set(schema) - _KNOWN
    if unknown:
        return [f"{where}: the checker does not know the keywords {sorted(unknown)}"]
    if "$ref" in schema:
        target = root
        for part in schema["$ref"].lstrip("#/").split("/"):
            target = target[part]
        found += errors(value, target, root, where)
    kind = schema.get("type")
    if kind == "integer":
        if not isinstance(value, int) or isinstance(value, bool):
            return found + [f"{where}: must be an integer"]
    elif kind == "number":
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return found + [f"{where}: must be a number"]
    elif kind and not isinstance(value, _TYPES[kind]):
        return found + [f"{where}: must be of type {kind}"]
    if "enum" in schema and value not in schema["enum"]:
        found.append(f"{where}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            found.append(f"{where}: {value!r} does not match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0):
            found.append(f"{where}: shorter than {schema['minLength']} characters")
        if len(value) > schema.get("maxLength", len(value)):
            found.append(f"{where}: longer than {schema['maxLength']} characters")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value < schema.get("minimum", value):
            found.append(f"{where}: below {schema['minimum']}")
        if value > schema.get("maximum", value):
            found.append(f"{where}: above {schema['maximum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            found.append(f"{where}: needs at least {schema['minItems']} items")
        if len(value) > schema.get("maxItems", len(value)):
            found.append(f"{where}: has more than {schema['maxItems']} items")
        if schema.get("uniqueItems") and len({json.dumps(item, sort_keys=True) for item in value}) != len(value):
            found.append(f"{where}: items repeat")
        if "items" in schema:
            for index, item in enumerate(value):
                found += errors(item, schema["items"], root, f"{where}[{index}]")
    if isinstance(value, dict):
        if len(value) < schema.get("minProperties", 0):
            found.append(f"{where}: needs at least {schema['minProperties']} entries")
        for name in schema.get("required", ()):
            if name not in value:
                found.append(f"{where}: '{name}' is missing")
        properties, patterns = schema.get("properties", {}), schema.get("patternProperties", {})
        for name, item in value.items():
            matched = False
            if name in properties:
                matched = True
                found += errors(item, properties[name], root, f"{where}.{name}")
            for pattern, rule in patterns.items():
                if re.search(pattern, name):
                    matched = True
                    found += errors(item, rule, root, f"{where}.{name}")
            if not matched and schema.get("additionalProperties") is False:
                found.append(f"{where}: '{name}' is not allowed")
    return found


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--download":
        raise SystemExit(__doc__)
    download(sys.argv[2])
