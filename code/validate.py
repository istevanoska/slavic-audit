"""Check a CSV table against schema/label_schema.yaml.

Usage: python code/validate.py <table.csv> <catalog|labels>
Prints every cell that breaks the schema and exits with 1 if there is any.
"""
import csv
import datetime as dt
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schema"


def load_file_values(spec):
    path = SCHEMA_DIR / spec["file"]
    if path.suffix == ".csv":
        with open(path, encoding="utf-8") as f:
            return {row[spec.get("column", "value")] for row in csv.DictReader(f)}
    with open(path, encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip() and not line.startswith("#")}


def allowed(spec):
    if "values" in spec:
        return {str(v) for v in spec["values"]}
    if "file" in spec:
        return load_file_values(spec)
    return None


def is_allowed(v, spec, allowed_values):
    if allowed_values is not None and v in allowed_values:
        return True
    return "also_pattern" in spec and re.match(spec["also_pattern"], v) is not None


def check_cell(value, spec, allowed_values):
    t = spec["type"]
    if t in ("enum", "enum_file"):
        return is_allowed(value, spec, allowed_values) or "not an allowed value"
    if t == "list":
        bad = [v for v in value.split(";") if not is_allowed(v, spec, allowed_values)]
        return not bad or f"not allowed: {bad}"
    if t == "integer":
        return bool(re.fullmatch(r"-?\d+", value)) or "not an integer"
    if t == "boolean":
        return value in ("True", "False", "true", "false") or "not a boolean"
    if t == "date":
        try:
            dt.date.fromisoformat(value)
            return True
        except ValueError:
            return "not a date"
    if t == "datetime":
        try:
            dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
            return True
        except ValueError:
            return "not a datetime"
    # patterns carry their own anchors (^...$ for a full match, ^... for a prefix)
    if "pattern" in spec and not re.match(spec["pattern"], value):
        return f"does not match {spec['pattern']}"
    return True


def main(path, table):
    schema = yaml.safe_load(open(SCHEMA_DIR / "label_schema.yaml", encoding="utf-8"))
    cols = schema["tables"][table]["columns"]
    allowed_by_col = {name: allowed(spec) for name, spec in cols.items()}
    errors = []
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c, s in cols.items() if s.get("required") and c not in reader.fieldnames]
        extra = [c for c in reader.fieldnames if c not in cols]
        if missing:
            errors.append(f"missing required columns: {missing}")
        if extra:
            errors.append(f"columns not in the schema: {extra}")
        for i, row in enumerate(reader, start=2):
            for name, spec in cols.items():
                value = (row.get(name) or "").strip()
                if not value:
                    if spec.get("required"):
                        errors.append(f"line {i}, {name}: empty")
                    continue
                ok = check_cell(value, spec, allowed_by_col[name])
                if ok is not True:
                    errors.append(f"line {i}, {name} = {value!r}: {ok}")
    for e in errors:
        print(e)
    print(f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
