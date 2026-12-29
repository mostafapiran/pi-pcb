"""Check JSON against the JSON schemas KiCad ships (draft-07), with the standard library only.

Covers the keywords those schemas use: $ref, type, properties, required, additionalProperties,
patternProperties, items, minItems, uniqueItems, enum, pattern, maxLength, minimum.
An unknown keyword is reported instead of being skipped, so a newer schema cannot pass by accident.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_KNOWN = {"$schema", "$id", "$ref", "title", "description", "definitions", "type", "properties", "required", "additionalProperties",
          "patternProperties", "items", "minItems", "uniqueItems", "enum", "pattern", "maxLength", "minimum"}
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}


def kicad_schema(name):
    """A schema of the installed KiCad, for example 'pcm.v2.schema.json'; None when KiCad is not found."""
    for base in (Path("C:/Program Files/KiCad"), Path("/usr/share/kicad"), Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")):
        for candidate in sorted(base.glob(f"**/schemas/{name}"), reverse=True) if base.exists() else ():
            return json.loads(candidate.read_text(encoding="utf-8"))
    return None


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
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            found.append(f"{where}: longer than {schema['maxLength']} characters")
    if isinstance(value, (int, float)) and not isinstance(value, bool) and "minimum" in schema and value < schema["minimum"]:
        found.append(f"{where}: below {schema['minimum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            found.append(f"{where}: needs at least {schema['minItems']} items")
        if schema.get("uniqueItems") and len({json.dumps(item, sort_keys=True) for item in value}) != len(value):
            found.append(f"{where}: items repeat")
        if "items" in schema:
            for index, item in enumerate(value):
                found += errors(item, schema["items"], root, f"{where}[{index}]")
    if isinstance(value, dict):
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
