"""
MindLog — SQLite database layer (with local privacy-preserving user authentication)
"""
import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Optional
import pandas as pd
from config import DB_PATH


# ── Schema ────────────────────────────────────────────────────────────────────
_CREATE_USERS = """
CREATE TABLE IF NOT EXISTS users (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    username          TEXT    NOT NULL UNIQUE,
    display_name      TEXT    NOT NULL,
    password_hash     TEXT    NOT NULL,
    recovery_pin_hash TEXT    DEFAULT NULL,
    created_at        TEXT    NOT NULL
);
"""

_CREATE_ENTRIES = """
CREATE TABLE IF NOT EXISTS entries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    created_at  TEXT    NOT NULL,           -- ISO-8601 datetime
    entry_date  TEXT    NOT NULL,           -- YYYY-MM-DD
    content     TEXT    NOT NULL,
    mood_score  REAL    NOT NULL,           -- 1.0 – 10.0
    compound    REAL    NOT NULL,           -- VADER raw compound  -1 … 1
    sentiment   TEXT    NOT NULL,           -- "positive" | "neutral" | "negative"
    emotions    TEXT    DEFAULT ''          -- comma-separated detected words
);
"""

_CREATE_NUDGES = """
CREATE TABLE IF NOT EXISTS nudges (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER,
    triggered_at TEXT   NOT NULL,
    reason       TEXT   NOT NULL
);
"""

_CREATE_CHAT_MESSAGES = """
CREATE TABLE IF NOT EXISTS chat_messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    created_at  TEXT    NOT NULL,
    role        TEXT    NOT NULL,           -- "user" | "assistant"
    content     TEXT    NOT NULL,
    mood_score  REAL,                       -- only for assistant messages
    sentiment   TEXT,
    emotions    TEXT
);
"""

_CREATE_WELLNESS_SESSIONS = """
CREATE TABLE IF NOT EXISTS wellness_sessions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER,
    created_at    TEXT    NOT NULL,
    session_type  TEXT    NOT NULL,         -- "breathing" | "grounding"
    protocol_name TEXT    NOT NULL,
    duration_sec  INTEGER DEFAULT 60,
    mood_before   REAL,
    mood_after    REAL
);
"""

_CREATE_CBT_REFRAMES = """
CREATE TABLE IF NOT EXISTS cbt_reframes (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER,
    created_at        TEXT    NOT NULL,
    automatic_thought TEXT    NOT NULL,
    distortion_type   TEXT    NOT NULL,
    reframed_thought  TEXT    NOT NULL
);
"""

_PBKDF2_ITERATIONS = 120_000


@contextmanager
def _connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, col_type: str) -> None:
    cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def init_db() -> None:
    """Create tables if they don't exist yet and apply safe schema migrations."""
    with _connect() as conn:
        # Migrate away any legacy OAuth-only `users` table lacking `username`/`password_hash`.
        existing_user_table = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
        ).fetchone()
        if existing_user_table:
            user_cols = {row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
            if "username" not in user_cols or "password_hash" not in user_cols:
                legacy_exists = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='legacy_oauth_users'"
                ).fetchone()
                if legacy_exists:
                    conn.execute("DROP TABLE users")
                else:
                    conn.execute("ALTER TABLE users RENAME TO legacy_oauth_users")

        conn.execute(_CREATE_USERS)
        conn.execute(_CREATE_ENTRIES)
        conn.execute(_CREATE_NUDGES)
        conn.execute(_CREATE_CHAT_MESSAGES)
        conn.execute(_CREATE_WELLNESS_SESSIONS)
        conn.execute(_CREATE_CBT_REFRAMES)
        _ensure_column(conn, "entries", "user_id", "INTEGER")
        _ensure_column(conn, "nudges", "user_id", "INTEGER")
        _ensure_column(conn, "chat_messages", "user_id", "INTEGER")
        conn.commit()


# ── Local Authentication Helpers ──────────────────────────────────────────────
def _hash_secret(secret: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        bytes.fromhex(salt_hex),
        _PBKDF2_ITERATIONS,
    )
    return f"{salt_hex}${dk.hex()}"


def _verify_secret(secret: str, stored_hash: Optional[str]) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return False
    salt_hex, _ = stored_hash.split("$", 1)
    candidate = _hash_secret(secret, salt=salt_hex)
    return hmac.compare_digest(candidate, stored_hash)


def _normalize_username(username: str) -> str:
    return username.strip().lower()


def create_user(
    username: str,
    display_name: str,
    password: str,
    recovery_pin: str = "",
) -> tuple[bool, str, Optional[dict]]:
    """Register a new local user account. Returns (ok, message, user_dict)."""
    norm_user = _normalize_username(username)
    clean_name = display_name.strip() or norm_user
    clean_pin = recovery_pin.strip()

    if len(norm_user) < 3 or not re.fullmatch(r"[a-z0-9_.-]+", norm_user):
        return (
            False,
            "Username must be at least 3 characters (letters, numbers, _, ., or -).",
            None,
        )
    if len(password) < 6:
        return False, "Password must be at least 6 characters long.", None
    if clean_pin and not re.fullmatch(r"\d{4}", clean_pin):
        return False, "Recovery PIN must be exactly 4 digits (or left blank).", None

    pw_hash = _hash_secret(password)
    pin_hash = _hash_secret(clean_pin) if clean_pin else None
    now_iso = datetime.now().isoformat()

    with _connect() as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ?", (norm_user,)
        ).fetchone()
        if existing:
            return False, f"Username '{norm_user}' is already registered.", None

        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        cur = conn.execute(
            """INSERT INTO users
               (username, display_name, password_hash, recovery_pin_hash, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (norm_user, clean_name, pw_hash, pin_hash, now_iso),
        )
        new_user_id = cur.lastrowid

        # Preserve any pre-auth local entries by attributing them to the first account.
        if user_count == 0:
            conn.execute("UPDATE entries SET user_id = ? WHERE user_id IS NULL", (new_user_id,))
            conn.execute("UPDATE nudges SET user_id = ? WHERE user_id IS NULL", (new_user_id,))
            conn.execute("UPDATE chat_messages SET user_id = ? WHERE user_id IS NULL", (new_user_id,))

        conn.commit()

    return (
        True,
        "Account created successfully!",
        {"id": new_user_id, "username": norm_user, "display_name": clean_name},
    )


def authenticate_user(username: str, password: str) -> tuple[bool, str, Optional[dict]]:
    """Verify registered username and password against local SQLite users table."""
    norm_user = _normalize_username(username)
    if not norm_user or not password:
        return False, "Please enter both username and password.", None

    with _connect() as conn:
        row = conn.execute(
            "SELECT id, username, display_name, password_hash FROM users WHERE username = ?",
            (norm_user,),
        ).fetchone()

    if not row or not _verify_secret(password, row["password_hash"]):
        return False, "Invalid username or password.", None

    return (
        True,
        "Signed in successfully.",
        {"id": row["id"], "username": row["username"], "display_name": row["display_name"]},
    )


def reset_password_with_pin(username: str, recovery_pin: str, new_password: str) -> tuple[bool, str]:
    """Reset a local account's password using its 4-digit offline recovery PIN."""
    norm_user = _normalize_username(username)
    clean_pin = recovery_pin.strip()

    if not norm_user or not clean_pin:
        return False, "Please enter both your username and 4-digit recovery PIN."
    if len(new_password) < 6:
        return False, "New password must be at least 6 characters long."

    with _connect() as conn:
        row = conn.execute(
            "SELECT id, recovery_pin_hash FROM users WHERE username = ?",
            (norm_user,),
        ).fetchone()

        if not row:
            return False, "Account not found."
        if not row["recovery_pin_hash"]:
            return False, "No recovery PIN was configured for this account."
        if not _verify_secret(clean_pin, row["recovery_pin_hash"]):
            return False, "Incorrect recovery PIN."

        new_hash = _hash_secret(new_password)
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_hash, row["id"]),
        )
        conn.commit()

    return True, "Password updated! You can now sign in with your new password."


def has_registered_users() -> bool:
    """Return True if at least one registered user exists locally."""
    with _connect() as conn:
        row = conn.execute("SELECT COUNT(*) FROM users").fetchone()
        return row[0] > 0


# ── Write ─────────────────────────────────────────────────────────────────────
def save_entry(
    content: str,
    mood_score: float,
    compound: float,
    sentiment: str,
    emotions: str = "",
    timestamp: Optional[datetime] = None,
    user_id: Optional[int] = None,
) -> int:
    """Insert a journal entry. Returns the new row id."""
    ts = timestamp or datetime.now()
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO entries
               (user_id, created_at, entry_date, content, mood_score, compound, sentiment, emotions)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                ts.isoformat(),
                ts.date().isoformat(),
                content,
                round(mood_score, 2),
                round(compound, 4),
                sentiment,
                emotions,
            ),
        )
        conn.commit()
        return cur.lastrowid


def log_nudge(reason: str, user_id: Optional[int] = None) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO nudges (user_id, triggered_at, reason) VALUES (?, ?, ?)",
            (user_id, datetime.now().isoformat(), reason),
        )
        conn.commit()


# ── Read ──────────────────────────────────────────────────────────────────────
def get_all_entries(user_id: Optional[int] = None) -> pd.DataFrame:
    """Return all entries (scoped to user_id when provided) sorted by date asc."""
    with _connect() as conn:
        if user_id is not None:
            df = pd.read_sql_query(
                "SELECT * FROM entries WHERE user_id = ? ORDER BY created_at ASC",
                conn,
                params=(user_id,),
            )
        else:
            df = pd.read_sql_query(
                "SELECT * FROM entries ORDER BY created_at ASC", conn
            )
    if df.empty:
        return df
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["entry_date"] = pd.to_datetime(df["entry_date"])
    return df


def get_recent_entries(n: int = 10, user_id: Optional[int] = None) -> pd.DataFrame:
    """Return the N most recent entries."""
    with _connect() as conn:
        if user_id is not None:
            df = pd.read_sql_query(
                "SELECT * FROM entries WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                conn,
                params=(user_id, n),
            )
        else:
            df = pd.read_sql_query(
                "SELECT * FROM entries ORDER BY created_at DESC LIMIT ?", conn, params=(n,)
            )
    if df.empty:
        return df
    df["created_at"] = pd.to_datetime(df["created_at"])
    return df


def get_daily_averages(user_id: Optional[int] = None) -> pd.DataFrame:
    """Return one row per day with avg mood_score."""
    with _connect() as conn:
        if user_id is not None:
            df = pd.read_sql_query(
                """SELECT entry_date,
                          AVG(mood_score) AS avg_mood,
                          COUNT(*)        AS entry_count
                   FROM entries
                   WHERE user_id = ?
                   GROUP BY entry_date
                   ORDER BY entry_date ASC""",
                conn,
                params=(user_id,),
            )
        else:
            df = pd.read_sql_query(
                """SELECT entry_date,
                          AVG(mood_score) AS avg_mood,
                          COUNT(*)        AS entry_count
                   FROM entries
                   GROUP BY entry_date
                   ORDER BY entry_date ASC""",
                conn,
            )
    if df.empty:
        return df
    df["entry_date"] = pd.to_datetime(df["entry_date"])
    return df


def get_weekly_averages(user_id: Optional[int] = None) -> pd.DataFrame:
    """Return one row per ISO week."""
    df = get_all_entries(user_id=user_id)
    if df.empty:
        return df
    df["week"] = df["created_at"].dt.to_period("W").dt.start_time
    return df.groupby("week")["mood_score"].mean().reset_index().rename(
        columns={"mood_score": "avg_mood"}
    )


def get_word_frequency(n_recent: int = 50, user_id: Optional[int] = None) -> dict:
    """Return word counts from the N most recent entries (for pattern detection)."""
    from collections import Counter

    df = get_recent_entries(n_recent, user_id=user_id)
    if df.empty:
        return {}
    stop_words = {
        "i", "the", "a", "and", "to", "was", "is", "it", "my", "me",
        "in", "of", "that", "so", "but", "just", "have", "had", "with",
        "for", "on", "at", "this", "today", "day", "really", "very",
        "got", "get", "feel", "felt", "bit", "little", "been", "not",
        "am", "are", "do", "did", "been", "an", "we", "he", "she",
    }
    all_words = []
    for text in df["content"]:
        words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
        all_words.extend([w for w in words if w not in stop_words])
    return dict(Counter(all_words).most_common(20))


def total_entries(user_id: Optional[int] = None) -> int:
    with _connect() as conn:
        if user_id is not None:
            row = conn.execute(
                "SELECT COUNT(*) FROM entries WHERE user_id = ?", (user_id,)
            ).fetchone()
        else:
            row = conn.execute("SELECT COUNT(*) FROM entries").fetchone()
        return row[0]


# ── Chat Message Persistence ──────────────────────────────────────────────────
def save_chat_message(
    role: str,
    content: str,
    mood_score: float = None,
    sentiment: str = None,
    emotions: str = None,
    user_id: Optional[int] = None,
) -> int:
    """Save a single chat message (user or assistant) to the database."""
    ts = datetime.now().isoformat()
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO chat_messages
               (user_id, created_at, role, content, mood_score, sentiment, emotions)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, ts, role, content, mood_score, sentiment, emotions),
        )
        conn.commit()
        return cur.lastrowid


def load_chat_messages(user_id: Optional[int] = None) -> list[dict]:
    """Load all chat messages from the database, sorted by creation time."""
    with _connect() as conn:
        if user_id is not None:
            rows = conn.execute(
                "SELECT role, content, mood_score, sentiment, emotions "
                "FROM chat_messages WHERE user_id = ? ORDER BY id ASC",
                (user_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT role, content, mood_score, sentiment, emotions "
                "FROM chat_messages ORDER BY id ASC"
            ).fetchall()

    messages = []
    for row in rows:
        msg = {"role": row["role"], "content": row["content"]}
        if row["mood_score"] is not None:
            msg["mood_score"] = row["mood_score"]
        if row["sentiment"] is not None:
            msg["sentiment"] = row["sentiment"]
        if row["emotions"] is not None:
            msg["emotions"] = [e.strip() for e in row["emotions"].split(",") if e.strip()]
        messages.append(msg)
    return messages


def clear_chat_messages(user_id: Optional[int] = None) -> None:
    """Clear all chat messages (for a 'new conversation' feature)."""
    with _connect() as conn:
        if user_id is not None:
            conn.execute("DELETE FROM chat_messages WHERE user_id = ?", (user_id,))
        else:
            conn.execute("DELETE FROM chat_messages")
        conn.commit()


# ── Somatic & CBT Toolkit Persistence ─────────────────────────────────────────
def log_wellness_session(
    session_type: str,
    protocol_name: str,
    duration_sec: int = 60,
    mood_before: Optional[float] = None,
    mood_after: Optional[float] = None,
    user_id: Optional[int] = None,
) -> int:
    """Record a completed somatic breathing or grounding exercise."""
    ts = datetime.now().isoformat()
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO wellness_sessions
               (user_id, created_at, session_type, protocol_name, duration_sec, mood_before, mood_after)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, ts, session_type, protocol_name, duration_sec, mood_before, mood_after),
        )
        conn.commit()
        return cur.lastrowid


def get_wellness_stats(user_id: Optional[int] = None) -> dict:
    """Return summary counts for completed somatic sessions and CBT reframes."""
    with _connect() as conn:
        if user_id is not None:
            s_row = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(SUM(duration_sec), 0) AS secs "
                "FROM wellness_sessions WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            r_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM cbt_reframes WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        else:
            s_row = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(SUM(duration_sec), 0) AS secs FROM wellness_sessions"
            ).fetchone()
            r_row = conn.execute("SELECT COUNT(*) AS cnt FROM cbt_reframes").fetchone()
    return {
        "sessions": int(s_row["cnt"]),
        "minutes": round(int(s_row["secs"]) / 60.0, 1),
        "reframes": int(r_row["cnt"]),
    }


def save_cbt_reframe(
    automatic_thought: str,
    distortion_type: str,
    reframed_thought: str,
    user_id: Optional[int] = None,
) -> int:
    """Persist a user's CBT thought reframe."""
    ts = datetime.now().isoformat()
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO cbt_reframes
               (user_id, created_at, automatic_thought, distortion_type, reframed_thought)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, ts, automatic_thought.strip(), distortion_type, reframed_thought.strip()),
        )
        conn.commit()
        return cur.lastrowid


def load_cbt_reframes(limit: int = 10, user_id: Optional[int] = None) -> list[dict]:
    """Load recent saved CBT reframes."""
    with _connect() as conn:
        if user_id is not None:
            rows = conn.execute(
                "SELECT created_at, automatic_thought, distortion_type, reframed_thought "
                "FROM cbt_reframes WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT created_at, automatic_thought, distortion_type, reframed_thought "
                "FROM cbt_reframes ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [dict(r) for r in rows]
