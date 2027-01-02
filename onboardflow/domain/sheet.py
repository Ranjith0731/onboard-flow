"""Turns CSV text into columns and rows, and refuses files that cannot be used."""

import csv
import io


def read_csv(text: str) -> tuple[list[str], list[dict]]:
    reader = csv.DictReader(io.StringIO(text.removeprefix("\ufeff")), restval="")
    columns = list(reader.fieldnames or [])
    if not columns or len(set(columns)) != len(columns):
        raise ValueError("The file needs a header row with a different name for each column")
    rows = [{c: row[c] for c in columns} for row in reader]
    if not rows:
        raise ValueError("The file has no rows")
    return columns, rows
