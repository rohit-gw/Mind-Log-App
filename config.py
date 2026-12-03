"""
MindLog — Configuration
Supports local .env variables, Docker env vars, and Streamlit Community Cloud st.secrets.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")


def _get_setting(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val is not None and str(val).strip() != "":
        return str(val).strip()
    try:
        import streamlit as st
        if key in st.secrets:
            sec = st.secrets[key]
            if sec is not None and str(sec).strip() != "":
                return str(sec).strip()
    except Exception:
        pass
    return default


# ── API Keys ─────────────────────────────────────────────────────────────────
GEMINI_API_KEY: str = _get_setting("GEMINI_API_KEY", "")
OPENAI_API_KEY: str = _get_setting("OPENAI_API_KEY", "")

# Which LLM provider to use: "local" | "gemini" | "openai"
LLM_PROVIDER: str = _get_setting("LLM_PROVIDER", "gemini")
LLM_MODEL: str = _get_setting("LLM_MODEL", "gemini-2.5-flash")

# ── Database ─────────────────────────────────────────────────────────────────
DB_PATH: str = str(Path(__file__).parent / "mindlog.db")

# ── Pattern Detection ────────────────────────────────────────────────────────
ROLLING_WINDOW_DAYS: int = 7          # days to compute recent average
MIN_ENTRIES_FOR_BASELINE: int = 5     # need at least N entries before detecting
NUDGE_DROP_THRESHOLD: float = 1.8    # if recent avg is this many points below baseline
SUSTAINED_DAYS: int = 5               # how many recent entries must be low

# ── Mood Scale ───────────────────────────────────────────────────────────────
MOOD_MIN: int = 1
MOOD_MAX: int = 10

# ── App ──────────────────────────────────────────────────────────────────────
APP_TITLE: str = "MindLog"
APP_ICON: str = "🧠"
MAX_HISTORY_MESSAGES: int = 12   # messages kept in LLM context window

# ── Safety ───────────────────────────────────────────────────────────────────
HELPLINE_TEXT: str = (
    "If you're going through a difficult time, talking to someone can help. "
    "**iCall (India):** 9152987821 | "
    "**Vandrevala Foundation:** 1860-2662-345 (24/7) | "
    "**Snehi:** 044-24640050"
)
