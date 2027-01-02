"""Suggests which column feeds which field, from the column name and from the values in it."""

import re
from difflib import SequenceMatcher

from .fields import FIELDS


def _plain(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def _fits(values: list[str], field: str) -> float:
    """Share of the filled values that this field accepts."""
    filled = [v.strip() for v in values if v.strip()]
    good = 0
    for value in filled:
        try:
            FIELDS[field].clean(value)
            good += 1
        except ValueError:
            pass
    return good / len(filled) if filled else 0.0


def suggest(columns: list[str], rows: list[dict]) -> dict[str, dict]:
    """Best column for each field, each column used once. Low scores are left for a person to fill."""
    scored = []
    for field, spec in FIELDS.items():
        for column in columns:
            name = max(SequenceMatcher(None, _plain(column), known).ratio() for known in spec.names)
            score = 0.7 * name + 0.3 * _fits([r[column] for r in rows[:50]], field)
            scored.append((round(score, 2), field, column))
    result: dict[str, dict] = {}
    used: set[str] = set()
    for score, field, column in sorted(scored, key=lambda s: -s[0]):
        if score >= 0.7 and field not in result and column not in used:
            result[field] = {"column": column, "confidence": score}
            used.add(column)
    return result


def check_mapping(mapping: dict[str, str], columns: list[str]) -> None:
    """Raises ValueError with a clear reason when a person's mapping cannot work."""
    if unknown := set(mapping) - set(FIELDS):
        raise ValueError(f"Unknown fields: {', '.join(sorted(unknown))}")
    if absent := set(mapping.values()) - set(columns):
        raise ValueError(f"Columns not in the file: {', '.join(sorted(absent))}")
    if missing := [f for f, spec in FIELDS.items() if spec.required and f not in mapping]:
        raise ValueError(f"Required fields without a column: {', '.join(missing)}")


def convert(rows: list[dict], mapping: dict[str, str]) -> tuple[list[dict], list[dict]]:
    """Returns clean records, and rejected rows with every reason. Row numbers match the spreadsheet."""
    good: list[dict] = []
    bad: list[dict] = []
    seen: dict[str, int] = {}
    for number, row in enumerate(rows, start=2):
        record, problems = {}, []
        for field, column in mapping.items():
            value = row[column].strip()
            if not value:
                if FIELDS[field].required:
                    problems.append(f"{field}: empty")
                continue
            try:
                record[field] = FIELDS[field].clean(value)
            except ValueError as error:
                problems.append(f"{field}: {error} ({value!r})")
        key = record.get("customer_id")
        if key in seen:
            problems.append(f"customer_id: already used in row {seen[key]}")
        elif key:
            seen[key] = number
        if problems:
            bad.append({"row": number, "problems": problems})
        else:
            good.append(record)
    return good, bad
