"""
Unit tests for the CSV parser, scorer logic, and database layer.
Run with:  pytest tests/ -v
"""

import pytest
from app.csv_parser import parse_csv
from app.scorer import find_top_scorers, format_output
from app.database import init_db, bulk_insert, get_top_scorers, get_score_for_person


# ---------------------------------------------------------------------------
# CSV Parser tests
# ---------------------------------------------------------------------------

class TestCsvParser:
    def test_basic_parse(self):
        raw = "First Name,Second Name,Score\nDee,Moore,56\nSipho,Lolo,78\n"
        records = parse_csv(raw)
        assert len(records) == 2
        assert records[0] == {"First Name": "Dee", "Second Name": "Moore", "Score": "56"}

    def test_quoted_field_with_comma(self):
        raw = 'First Name,Second Name,Score\nGeorge,"Of The Jungle",78\n'
        records = parse_csv(raw)
        assert records[0]["Second Name"] == "Of The Jungle"

    def test_escaped_quote_inside_field(self):
        raw = 'First Name,Second Name,Score\n"O\'Brien","It\'s ""Fine""",90\n'
        records = parse_csv(raw)
        assert records[0]["Second Name"] == 'It\'s "Fine"'

    def test_empty_string_returns_empty_list(self):
        assert parse_csv("") == []

    def test_windows_line_endings(self):
        raw = "First Name,Second Name,Score\r\nDee,Moore,56\r\n"
        records = parse_csv(raw)
        assert len(records) == 1

    def test_test_data_csv(self):
        raw = (
            "First Name,Second Name,Score\n"
            "Dee,Moore,56\n"
            "Sipho,Lolo,78\n"
            "Noosrat,Hoosain,64\n"
            "George,Of The Jungle,78\n"
        )
        records = parse_csv(raw)
        assert len(records) == 4
        assert records[3]["First Name"] == "George"
        assert records[3]["Second Name"] == "Of The Jungle"


# ---------------------------------------------------------------------------
# Scorer logic tests
# ---------------------------------------------------------------------------

class TestScorer:
    def _records(self):
        return [
            {"First Name": "Dee",    "Second Name": "Moore",         "Score": "56"},
            {"First Name": "Sipho",  "Second Name": "Lolo",          "Score": "78"},
            {"First Name": "Noosrat","Second Name": "Hoosain",       "Score": "64"},
            {"First Name": "George", "Second Name": "Of The Jungle", "Score": "78"},
        ]

    def test_top_score_value(self):
        score, _ = find_top_scorers(self._records())
        assert score == 78

    def test_multiple_top_scorers_alphabetical(self):
        _, names = find_top_scorers(self._records())
        assert names == ["George Of The Jungle", "Sipho Lolo"]

    def test_single_top_scorer(self):
        records = [
            {"First Name": "Alice", "Second Name": "Smith", "Score": "90"},
            {"First Name": "Bob",   "Second Name": "Jones", "Score": "70"},
        ]
        score, names = find_top_scorers(records)
        assert score == 90
        assert names == ["Alice Smith"]

    def test_empty_records_raises(self):
        with pytest.raises(ValueError):
            find_top_scorers([])

    def test_format_output_single(self):
        out = format_output(90, ["Alice Smith"])
        assert "Alice Smith" in out
        assert "Score: 90" in out

    def test_format_output_multiple(self):
        out = format_output(78, ["George Of The Jungle", "Sipho Lolo"])
        lines = out.splitlines()
        assert lines[0] == "George Of The Jungle"
        assert lines[1] == "Sipho Lolo"
        assert "Score: 78" in out


# ---------------------------------------------------------------------------
# Database tests (use a temporary file DB to avoid touching scores.db)
# ---------------------------------------------------------------------------

import tempfile
import os


class TestDatabase:
    def setup_method(self):
        """Create a fresh temp DB file for each test."""
        self._tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp.close()
        self.db = self._tmp.name
        init_db(self.db)

    def teardown_method(self):
        """Remove the temp DB file after each test."""
        os.unlink(self.db)

    def test_bulk_insert_and_top_scorers(self):
        records = [
            {"First Name": "Dee",    "Second Name": "Moore",         "Score": "56"},
            {"First Name": "Sipho",  "Second Name": "Lolo",          "Score": "78"},
            {"First Name": "George", "Second Name": "Of The Jungle", "Score": "78"},
        ]
        inserted = bulk_insert(records, self.db)
        assert inserted == 3

        result = get_top_scorers(self.db)
        assert result["score"] == 78
        assert len(result["scorers"]) == 2
        assert result["scorers"][0]["first_name"] == "George"

    def test_get_score_for_person(self):
        bulk_insert(
            [{"First Name": "Dee", "Second Name": "Moore", "Score": "56"}],
            self.db,
        )
        r = get_score_for_person("Dee", "Moore", self.db)
        assert r is not None
        assert r["score"] == 56

    def test_get_score_for_unknown_person(self):
        r = get_score_for_person("Nobody", "Here", self.db)
        assert r is None

    def test_empty_db_returns_none_score(self):
        result = get_top_scorers(self.db)
        assert result["score"] is None
