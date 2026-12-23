#!/usr/bin/env python3
"""Read exported LTspice/ngspice tables and basic ASCII real raw files."""
from __future__ import annotations
import argparse
import csv
import re
from pathlib import Path
import numpy as np


def read_table(path: Path) -> dict[str, np.ndarray]:
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = [line for line in text.splitlines()
             if line.strip() and not line.lstrip().startswith(("#", ";"))]
    if not lines:
        raise ValueError(f"No table data in {path}")
    delimiter = "\t" if "\t" in lines[0] else "," if "," in lines[0] else None
    if delimiter is None:
        raise ValueError("Expected CSV or TSV export; binary .raw must be exported from the simulator first")
    rows = list(csv.reader(lines, delimiter=delimiter))
    columns: dict[str, list[float]] = {}
    for label in rows[0]:
        header = label.strip().strip('"').strip()
        if header in columns:
            raise ValueError(f"Duplicate signal label {header!r} in {path}")
        columns[header] = []
    for row in rows[1:]:
        if len(row) != len(columns):
            continue
        try:
            values = [float(value.strip().strip('"')) for value in row]
        except ValueError:
            continue
        for header, value in zip(columns, values):
            columns[header].append(value)
    result = {key: np.asarray(values, dtype=float) for key, values in columns.items()}
    if not result or not any(len(values) for values in result.values()):
        raise ValueError(f"No numeric rows in {path}")
    return result


def read_ascii_raw(path: Path) -> dict[str, np.ndarray]:
    """Parse basic ngspice ASCII real raw; binary and complex raw are rejected."""
    data = path.read_text(encoding="ascii", errors="strict")
    if "Binary:" in data or "Flags: real" not in data:
        raise ValueError("Only ASCII real raw files are supported; export binary LTspice raw as CSV/TSV")
    variables_match = re.search(r"No\. Variables:\s*(\d+)", data)
    points_match = re.search(r"No\. Points:\s*(\d+)", data)
    if not (variables_match and points_match):
        raise ValueError("Malformed raw header")
    variable_count = int(variables_match.group(1))
    point_count = int(points_match.group(1))
    variables_section = re.search(r"Variables:\s*\n(.*?)\nValues:", data, re.S)
    values_section = re.search(r"Values:\s*\n(.*)", data, re.S)
    if not (variables_section and values_section):
        raise ValueError("Missing Variables or Values section")
    names = []
    for line in variables_section.group(1).splitlines():
        pieces = line.split()
        if len(pieces) >= 3:
            names.append(pieces[1])
    if len(names) != variable_count:
        raise ValueError("Raw variable count mismatch")
    values = []
    for line in values_section.group(1).splitlines():
        pieces = line.split()
        if not pieces:
            continue
        # A point's first line contains an index and first variable; subsequent
        # variable values are commonly continuation lines with a single token.
        try:
            values.append(float(pieces[-1]))
        except ValueError:
            continue
    if len(values) != variable_count * point_count:
        raise ValueError("Raw point count mismatch or unsupported complex raw format")
    array = np.asarray(values, dtype=float).reshape(point_count, variable_count)
    return {name: array[:, index] for index, name in enumerate(names)}


def load(path: Path):
    if path.suffix.lower() == ".raw":
        return read_ascii_raw(path)
    return read_table(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--columns", nargs="*")
    args = parser.parse_args()
    try:
        data = load(args.input)
    except ValueError as exc:
        parser.error(str(exc))
    keys = args.columns or list(data)
    seen = set()
    for key in keys:
        if key in seen:
            parser.error(f"Duplicate column {key!r} in --columns")
        seen.add(key)
    missing = [key for key in keys if key not in data]
    if missing:
        raise SystemExit(f"Missing columns {missing}; available: {list(data)}")
    row_count = min(len(data[key]) for key in keys)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(keys)
        for index in range(row_count):
            writer.writerow([f"{data[key][index]:.12g}" for key in keys])
    print(f"Wrote {row_count} rows to {args.output}")


if __name__ == "__main__":
    main()
