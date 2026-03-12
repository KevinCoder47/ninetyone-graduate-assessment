"""
Core business logic for finding top scorers from parsed CSV records.
This module is intentionally decoupled from I/O and the database
so it can be tested in isolation.
"""

from typing import List, Dict, Tuple


def find_top_scorers(records: List[Dict[str, str]]) -> Tuple[int, List[str]]:
    """
    Given a list of CSV record dicts (keys: 'First Name', 'Second Name', 'Score'),
    return a tuple of (top_score, sorted_list_of_full_names).

    Names are sorted alphabetically (by first name, then second name).
    Raises ValueError if records is empty or contains invalid score data.
    """
    if not records:
        raise ValueError("No records provided.")

    # Build (score, full_name) pairs
    scored: List[Tuple[int, str, str]] = []
    for r in records:
        try:
            score = int(r["Score"])
        except (KeyError, ValueError) as exc:
            raise ValueError(f"Invalid score for record {r}: {exc}") from exc
        scored.append((score, r["First Name"].strip(), r["Second Name"].strip()))

    top_score = max(s[0] for s in scored)
    winners = sorted(
        [(fn, sn) for s, fn, sn in scored if s == top_score],
        key=lambda x: (x[0].lower(), x[1].lower()),
    )
    full_names = [f"{fn} {sn}" for fn, sn in winners]
    return top_score, full_names


def format_output(top_score: int, names: List[str]) -> str:
    """
    Format the top-scorers result for STDOUT display.

    Example output:
        George Of The Jungle
        Sipho Lolo

        Score: 78
    """
    lines = names + ["", f"Score: {top_score}"]
    return "\n".join(lines)
