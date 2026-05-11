import sqlite3
import json
import os
import threading
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chem_hermes.db")

_local = threading.local()


def _get_conn():
    if not hasattr(_local, "conn"):
        _local.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _local.conn.row_factory = sqlite3.Row
        _local.conn.execute("PRAGMA journal_mode=WAL")
        _local.conn.execute("PRAGMA busy_timeout=5000")
    return _local.conn


@contextmanager
def get_connection():
    conn = _get_conn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def init_db():
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            messages TEXT NOT NULL DEFAULT '[]',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS molecules (
            name TEXT PRIMARY KEY,
            smiles TEXT NOT NULL,
            molblock TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()


def get_messages(session_id: str) -> list:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT messages FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
        return json.loads(row["messages"]) if row else []


def save_messages(session_id: str, messages: list):
    messages_json = json.dumps(messages, ensure_ascii=False)
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO sessions (session_id, messages, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(session_id) DO UPDATE SET
                messages = excluded.messages,
                updated_at = CURRENT_TIMESTAMP
            """,
            (session_id, messages_json),
        )


def get_cached_molecule(name: str) -> str | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT molblock FROM molecules WHERE name = ?", (name.lower(),)
        ).fetchone()
        return row["molblock"] if row else None


def save_cached_molecule(name: str, smiles: str, molblock: str):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO molecules (name, smiles, molblock)
            VALUES (?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                smiles = excluded.smiles,
                molblock = excluded.molblock
            """,
            (name.lower(), smiles, molblock),
        )
