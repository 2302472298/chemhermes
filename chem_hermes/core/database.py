import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chem_hermes.db")


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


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
    conn.close()


def get_messages(session_id: str) -> list:
    conn = _get_conn()
    row = conn.execute(
        "SELECT messages FROM sessions WHERE session_id = ?", (session_id,)
    ).fetchone()
    conn.close()
    if row:
        return json.loads(row["messages"])
    return []


def save_messages(session_id: str, messages: list):
    conn = _get_conn()
    messages_json = json.dumps(messages, ensure_ascii=False)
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
    conn.commit()
    conn.close()


def get_cached_molecule(name: str) -> str | None:
    conn = _get_conn()
    row = conn.execute(
        "SELECT molblock FROM molecules WHERE name = ?", (name.lower(),)
    ).fetchone()
    conn.close()
    return row["molblock"] if row else None


def save_cached_molecule(name: str, smiles: str, molblock: str):
    conn = _get_conn()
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
    conn.commit()
    conn.close()
