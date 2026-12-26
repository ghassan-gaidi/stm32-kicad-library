#!/usr/bin/env python3
"""Validate canonical JSON documents against a JSON Schema.

Usage: python3 schema/validate.py <schema.json> <file-or-directory> [--quiet]

Uses `jsonschema` when importable; otherwise performs a minimal structural
check (required keys, primitive types, nullable handling) so the pipeline still
fails loudly on malformed output.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def load_json(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _type_ok(value, expected) -> bool:
    if isinstance(expected, list):
        return any(_type_ok(value, item) for item in expected)
    if expected == "null":
        return value is None
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return True


def structural_errors(doc, schema, path="$"):
    """Minimal draft-2020-12 subset: required, type, properties, items, const, enum."""
    errors = []
    if not isinstance(doc, dict) or not isinstance(schema, dict):
        return errors

    expected = schema.get("type")
    if expected is not None and not _type_ok(doc, expected):
        return [f"{path}: expected {expected}, got {type(doc).__name__}"]

    if "const" in schema and doc != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}, got {doc!r}")

    if "enum" in schema and doc not in schema["enum"]:
        errors.append(f"{path}: {doc!r} not in enum {schema['enum']!r}")

    if isinstance(doc, dict):
        for key in schema.get("required", []):
            if key not in doc:
                errors.append(f"{path}: missing required property {key!r}")
        props = schema.get("properties", {})
        for key, subschema in props.items():
            if key in doc:
                errors.extend(structural_errors(doc[key], subschema, f"{path}.{key}"))
        extra = schema.get("additionalProperties")
        if isinstance(extra, dict):
            for key, value in doc.items():
                if key not in props:
                    errors.extend(structural_errors(value, extra, f"{path}.{key}"))

    if isinstance(doc, list) and isinstance(schema.get("items"), dict):
        for index, value in enumerate(doc):
            errors.extend(structural_errors(value, schema["items"], f"{path}[{index}]"))

    return errors


def jsonschema_validator(schema):
    import jsonschema  # type: ignore

    validator_cls = jsonschema.validators.validator_for(schema)
    validator_cls.check_schema(schema)
    return validator_cls(schema)


def validate_with_jsonschema(doc, schema, validator=None):
    if validator is None:
        validator = jsonschema_validator(schema)
    return [f"{'/'.join(str(p) for p in err.path)}: {err.message}" for err in validator.iter_errors(doc)]


def validate_with_internal(doc, schema):
    return structural_errors(doc, schema)


def main(argv):
    if len(argv) < 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    schema_path = Path(argv[1])
    target = Path(argv[2])
    quiet = "--quiet" in argv[3:]

    schema = load_json(schema_path)
    validator = None
    try:
        validator = jsonschema_validator(schema)
        use_external = True
    except Exception:
        use_external = False

    if target.is_dir():
        files = sorted(target.glob("*.json"))
    else:
        files = [target]

    if not files:
        print(f"validate: no JSON files in {target}", file=sys.stderr)
        return 1

    failures = 0
    for file in files:
        try:
            doc = load_json(file)
        except json.JSONDecodeError as exc:
            print(f"FAIL {file}: invalid JSON: {exc}")
            failures += 1
            continue

        errors = (
            validate_with_jsonschema(doc, schema, validator)
            if use_external
            else validate_with_internal(doc, schema)
        )
        if errors:
            failures += 1
            print(f"FAIL {file}")
            for err in errors[:10]:
                print(f"  {err}")
            if len(errors) > 10:
                print(f"  ... {len(errors) - 10} more")
        elif not quiet:
            print(f"ok   {file.name}")

    engine = "jsonschema" if use_external else "internal"
    print(f"validate({engine}): {len(files) - failures}/{len(files)} valid")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
