"""Structured audit log (SQLite) for Provenance Guard.

Every attribution decision and every appeal is recorded here. `GET /log` surfaces
these entries for documentation and grading visibility.
"""

import json
import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.path.join(os.path.dirname(__file__), "provenance_guard.db")


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _now():
    return datetime.now(timezone.utc).isoformat()


def init_db():
    """Create the audit log table if it does not exist."""
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp        TEXT    NOT NULL,
                event_type       TEXT    NOT NULL,
                content_id       TEXT    NOT NULL,
                creator_id       TEXT,
                attribution      TEXT,
                confidence       REAL,
                label            TEXT,
                status           TEXT,
                signals          TEXT,
                appeal_reasoning TEXT
            )
            """
        )


def record_decision(content_id, creator_id, attribution, confidence, label, signals):
    """Append an attribution-decision entry (status 'classified') to the audit log."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO audit_log
                (timestamp, event_type, content_id, creator_id, attribution,
                 confidence, label, status, signals, appeal_reasoning)
            VALUES (?, 'decision', ?, ?, ?, ?, ?, 'classified', ?, NULL)
            """,
            (
                _now(),
                content_id,
                creator_id,
                attribution,
                confidence,
                label,
                json.dumps(signals),
            ),
        )


def get_decision(content_id):
    """Return the most recent decision entry for a content_id, or None."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM audit_log WHERE content_id = ? AND event_type = 'decision' "
            "ORDER BY id DESC LIMIT 1",
            (content_id,),
        ).fetchone()
    return dict(row) if row else None


def record_appeal(content_id, creator_reasoning):
    """Log an appeal alongside the original decision and set status 'under_review'.

    Returns the original decision dict, or None if no such content_id exists.
    """
    decision = get_decision(content_id)
    if decision is None:
        return None

    with _connect() as conn:
        # Update the original decision's status.
        conn.execute(
            "UPDATE audit_log SET status = 'under_review' "
            "WHERE content_id = ? AND event_type = 'decision'",
            (content_id,),
        )
        # Append the appeal entry alongside the original classification.
        conn.execute(
            """
            INSERT INTO audit_log
                (timestamp, event_type, content_id, creator_id, attribution,
                 confidence, label, status, signals, appeal_reasoning)
            VALUES (?, 'appeal', ?, ?, ?, ?, ?, 'under_review', ?, ?)
            """,
            (
                _now(),
                content_id,
                decision["creator_id"],
                decision["attribution"],
                decision["confidence"],
                decision["label"],
                decision["signals"],
                creator_reasoning,
            ),
        )
    return decision


def get_log(limit=50):
    """Return the most recent audit log entries as a list of dicts, newest first."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()

    entries = []
    for row in rows:
        entry = dict(row)
        entry["signals"] = json.loads(entry["signals"]) if entry["signals"] else None
        entries.append(entry)
    return entries
