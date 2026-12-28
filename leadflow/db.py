from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from . import config


@contextmanager
def connect():
    """One transaction per request: commits on success, rolls back on error."""
    with psycopg.connect(config.DATABASE_URL, row_factory=dict_row) as conn:
        yield conn


def log_event(conn, lead_id, event_type: str, payload: dict | None = None) -> None:
    conn.execute(
        "INSERT INTO leadflow.lead_events (lead_id, event_type, payload) VALUES (%s, %s, %s)",
        (lead_id, event_type, Jsonb(payload or {})),
    )
