#!/usr/bin/env python3
"""
CLI entry point.

Usage:
    python main.py <path_to_csv_file>

Example:
    python main.py TestData.csv

The program will:
  1. Parse the CSV file using the custom parser (no standard CSV library).
  2. Store every record into the SQLite database (scores.db).
  3. Print the top scorer(s) and their score to STDOUT.
"""

import sys
from app.csv_parser import parse_csv
from app.database import init_db, bulk_insert
from app.scorer import find_top_scorers, format_output


def main(csv_path: str) -> None:
    # --- Read raw file content ---
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            raw = f.read()
    except FileNotFoundError:
        print(f"Error: file '{csv_path}' not found.", file=sys.stderr)
        sys.exit(1)

    # --- Parse CSV from string (no csv library used) ---
    records = parse_csv(raw)
    if not records:
        print("Error: CSV file is empty or has no data rows.", file=sys.stderr)
        sys.exit(1)

    # --- Persist to database ---
    init_db()
    inserted = bulk_insert(records)
    print(f"[DB] {inserted} record(s) written to scores.db", file=sys.stderr)

    # --- Compute and display top scorers ---
    top_score, names = find_top_scorers(records)
    print(format_output(top_score, names))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python main.py <path_to_csv_file>", file=sys.stderr)
        sys.exit(1)
    main(sys.argv[1])
