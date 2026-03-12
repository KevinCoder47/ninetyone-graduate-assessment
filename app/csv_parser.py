"""
Custom CSV parser implemented from string data.
Does NOT use Python's csv module or any other CSV-parsing library.
Handles quoted fields, commas within quotes, and escaped quotes.
"""

from typing import List, Dict


def parse_csv(raw: str) -> List[Dict[str, str]]:
    """
    Parse a CSV string into a list of dicts keyed by header names.

    Supports:
    - Quoted fields (fields wrapped in double quotes)
    - Commas inside quoted fields
    - Escaped double-quotes inside quoted fields ("" → ")
    - Windows (\\r\\n) and Unix (\\n) line endings
    """
    lines = _split_lines(raw.strip())
    if not lines:
        return []

    headers = _parse_row(lines[0])
    records: List[Dict[str, str]] = []

    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue
        values = _parse_row(line)
        # Zip headers with values; missing values default to empty string
        record = {headers[i]: values[i] if i < len(values) else "" for i in range(len(headers))}
        records.append(record)

    return records


def _split_lines(text: str) -> List[str]:
    """Split text into lines, normalising \\r\\n to \\n first."""
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _parse_row(row: str) -> List[str]:
    """
    Parse a single CSV row into a list of field strings.
    Handles quoted fields with embedded commas and escaped double-quotes.
    """
    fields: List[str] = []
    current: List[str] = []
    in_quotes = False
    i = 0

    while i < len(row):
        ch = row[i]

        if in_quotes:
            if ch == '"':
                # Peek ahead: "" is an escaped quote inside a quoted field
                if i + 1 < len(row) and row[i + 1] == '"':
                    current.append('"')
                    i += 2
                    continue
                else:
                    in_quotes = False
            else:
                current.append(ch)
        else:
            if ch == '"':
                in_quotes = True
            elif ch == ',':
                fields.append("".join(current))
                current = []
            else:
                current.append(ch)

        i += 1

    fields.append("".join(current))
    return fields
