"""
Database layer using SQLite.
Handles table creation, inserting scores, and querying.
"""

import sqlite3
from typing import List, Dict, Optional
from contextlib import contextmanager

DB_PATH = "scores.db"


@contextmanager
def get_connection(db_path: str = DB_PATH):
    """Context manager that yields a SQLite connection and commits/rolls back."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str = DB_PATH) -> None:
    """Create the scores table if it doesn't already exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scores (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name  TEXT    NOT NULL,
                second_name TEXT    NOT NULL,
                score       INTEGER NOT NULL
            )
            """
        )


def insert_score(first_name: str, second_name: str, score: int, db_path: str = DB_PATH) -> int:
    """Insert a single score record. Returns the new row id."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO scores (first_name, second_name, score) VALUES (?, ?, ?)",
            (first_name, second_name, score),
        )
        return cursor.lastrowid


def bulk_insert(records: List[Dict[str, str]], db_path: str = DB_PATH) -> int:
    """
    Insert multiple records from parsed CSV dicts.
    Expected keys: 'First Name', 'Second Name', 'Score'.
    Returns number of rows inserted.
    """
    with get_connection(db_path) as conn:
        rows = [
            (r["First Name"], r["Second Name"], int(r["Score"]))
            for r in records
        ]
        conn.executemany(
            "INSERT INTO scores (first_name, second_name, score) VALUES (?, ?, ?)",
            rows,
        )
        return len(rows)


def get_top_scorers(db_path: str = DB_PATH) -> Dict:
    """
    Return the highest score and all people who achieved it,
    sorted alphabetically by first name then second name.
    """
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT MAX(score) AS top FROM scores").fetchone()
        if row is None or row["top"] is None:
            return {"score": None, "scorers": []}

        top_score = row["top"]
        rows = conn.execute(
            """
            SELECT first_name, second_name, score
            FROM   scores
            WHERE  score = ?
            ORDER  BY first_name ASC, second_name ASC
            """,
            (top_score,),
        ).fetchall()

        return {
            "score": top_score,
            "scorers": [
                {"first_name": r["first_name"], "second_name": r["second_name"]}
                for r in rows
            ],
        }


def get_score_for_person(first_name: str, second_name: str, db_path: str = DB_PATH) -> Optional[Dict]:
    """
    Return the most recent score for the given person, or None if not found.
    """
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT first_name, second_name, score
            FROM   scores
            WHERE  LOWER(first_name)  = LOWER(?)
              AND  LOWER(second_name) = LOWER(?)
            ORDER  BY id DESC
            LIMIT  1
            """,
            (first_name, second_name),
        ).fetchone()

        if row is None:
            return None
        return {"first_name": row["first_name"], "second_name": row["second_name"], "score": row["score"]}
