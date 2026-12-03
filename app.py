"""
MindLog — Main Streamlit Application  (with Voice Assistant & Local Auth)
Run with: streamlit run app.py   (from inside mindlog/ folder)
"""
from __future__ import annotations
import json
import sys
import os
import re
from collections import Counter
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go
import pandas as pd

import database as db
import sentiment_engine as se
import pattern_detector as pd_engine
import llm_engine as llm
import voice_engine as ve
import translation_engine as trans
import cbt_somatic_toolkit as toolkit
import toolkit_widgets as widgets
from config import APP_TITLE, APP_ICON, HELPLINE_TEXT

LANG_DICT = trans.SUPPORTED_LANGUAGES

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Mobile smooth touch scrolling & GPU acceleration */
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    -webkit-overflow-scrolling: touch !important;
    touch-action: pan-y !important;
    overscroll-behavior-y: contain !important;
}

.stApp { background-color: #0D1B2A; color: #CCD6E0; }

section[data-testid="stSidebar"] {
    background-color: #0A1520;
    border-right: 1px solid #1A3A5C;
}
section[data-testid="stSidebar"] * { color: #CCD6E0 !important; }

.stChatMessage {
    background-color: #142A40 !important;
    border-radius: 12px;
    overflow: visible !important;
    max-height: none !important;
    height: auto !important;
}
[data-testid="stChatMessageContent"] {
    color: #CCD6E0 !important;
    overflow: visible !important;
    max-height: none !important;
    height: auto !important;
    white-space: normal !important;
    word-wrap: break-word !important;
    overflow-wrap: break-word !important;
    text-overflow: unset !important;
}
[data-testid="stChatMessageContent"] p {
    white-space: normal !important;
    word-wrap: break-word !important;
    overflow-wrap: break-word !important;
    text-overflow: unset !important;
}
.stChatMessage > div {
    overflow: visible !important;
    max-height: none !important;
}
.stChatInputContainer { background-color: #0D1B2A !important; }
textarea { background-color: #142A40 !important; color: #FFFFFF !important;
           border-radius: 10px !important; }

/* Inputs & Auth Card Styling */
div[data-testid="stTextInput"] input {
    background-color: #0D1B2A !important;
    color: #FFFFFF !important;
    border: 1px solid #1A3A5C !important;
    border-radius: 10px !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #00C9B1 !important;
    box-shadow: 0 0 0 1px #00C9B1 !important;
}
div[data-testid="stForm"] {
    border: none !important;
    padding: 0 !important;
}
button[kind="primary"], button[kind="primaryFormSubmit"] {
    background-color: #00C9B1 !important;
    color: #0D1B2A !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 10px !important;
}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {
    background-color: #00b39d !important;
}
button[kind="secondary"], button[kind="secondaryFormSubmit"] {
    background-color: #0D1B2A !important;
    color: #CCD6E0 !important;
    border: 1px solid #1A3A5C !important;
    border-radius: 10px !important;
}
button[kind="secondary"]:hover, button[kind="secondaryFormSubmit"]:hover {
    border-color: #00C9B1 !important;
    color: #FFFFFF !important;
}

/* Auth Brand & Account Cards */
.auth-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    border-radius: 999px;
    background: #142A40;
    border: 1px solid #1A3A5C;
    color: #00C9B1;
    font-size: 0.8rem;
    font-weight: 600;
    margin-bottom: 14px;
}
.auth-feature-card {
    background: rgba(20, 42, 64, 0.78);
    border: 1px solid #1A3A5C;
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 10px;
}
.auth-feature-title {
    color: #FFFFFF;
    font-weight: 600;
    font-size: 0.88rem;
    margin-bottom: 2px;
}
.auth-feature-desc {
    color: rgba(204, 214, 224, 0.78);
    font-size: 0.8rem;
    line-height: 1.4;
}
.account-card {
    background: #142A40;
    border: 1px solid #1A3A5C;
    border-radius: 12px;
    padding: 10px 12px;
    margin-bottom: 10px;
}
.guest-banner {
    background: linear-gradient(135deg, #1A2438, #142A40);
    border-left: 4px solid #9B5DE5;
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 12px;
    font-size: 0.88rem;
    color: #CCD6E0;
}

[data-testid="stMetricLabel"] { color: #00C9B1 !important; font-size:0.8rem !important; }
[data-testid="stMetricValue"] { color: #FFFFFF !important; }

/* Voice banner */
.voice-active {
    background: linear-gradient(135deg, #0D2A3A, #0D1B2A);
    border: 1px solid #00C9B1;
    border-radius: 14px;
    padding: 16px 20px;
    margin: 10px 0 6px 0;
    text-align: center;
}
.voice-transcript {
    background: #142A40;
    border-left: 4px solid #9B5DE5;
    border-radius: 10px;
    padding: 12px 16px;
    margin: 6px 0;
    font-style: italic;
    color: #CCD6E0;
}
.nudge-box {
    background: linear-gradient(135deg,#1A2E1A,#142A20);
    border-left: 4px solid #00C9B1;
    border-radius: 10px;
    padding: 14px 18px;
    margin: 10px 0;
    color: #CCD6E0;
}
.helpline-box {
    background: #142A40;
    border-left: 4px solid #9B5DE5;
    border-radius: 10px;
    padding: 10px 16px;
    margin: 6px 0;
    font-size: 0.85rem;
    color: #CCD6E0;
}
.pattern-insight {
    background: #142A40;
    border-left: 4px solid #FFD600;
    border-radius: 10px;
    padding: 10px 16px;
    margin: 6px 0;
    color: #CCD6E0;
    font-size: 0.9rem;
}
h1,h2,h3 { color: #FFFFFF !important; }
.stMarkdown p { color: #CCD6E0; }
hr { border-color: #1A3A5C; }
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0D1B2A; }
::-webkit-scrollbar-thumb { background: #1A3A5C; border-radius: 3px; }

/* Audio player style */
audio { width: 100%; border-radius: 8px; margin-top: 6px; }
[data-testid="stAudio"] { margin-top: 4px; }

/* Tab styling */
.stTabs [data-baseweb="tab-list"] { background-color: #142A40; border-radius: 10px; padding: 4px; }
.stTabs [data-baseweb="tab"] { color: #CCD6E0 !important; border-radius: 8px; }
.stTabs [aria-selected="true"] { background-color: #00C9B1 !important; color: #0D1B2A !important; font-weight: 600 !important; }
</style>
""", unsafe_allow_html=True)

# ── Initialise DB & Session State ─────────────────────────────────────────────
db.init_db()


def _init_session_state() -> None:
    defaults = {
        "authenticated": False,
        "current_user": None,
        "is_guest": False,
        "guest_entries": [],
        "messages": [],
        "last_mood": None,
        "nudge_shown": False,
        "last_audio": None,
        "voice_reply": None,
        "processed_key": None,
        "welcome_audio": None,
        "guest_wellness_stats": {"sessions": 0, "minutes": 0.0, "reframes": 0},
        "guest_reframes": [],
        "cbt_thought_input": "",
        "msg_show_original": {},
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _restore_last_mood(messages: list[dict]) -> float | None:
    for msg in reversed(messages):
        if msg.get("mood_score") is not None:
            return msg["mood_score"]
    return None


def _complete_login(user: dict) -> None:
    st.session_state.authenticated = True
    st.session_state.is_guest = False
    st.session_state.current_user = user
    st.session_state.guest_entries = []
    messages = db.load_chat_messages(user_id=user["id"])
    st.session_state.messages = messages
    st.session_state.last_mood = _restore_last_mood(messages)
    st.session_state.nudge_shown = False
    st.session_state.voice_reply = None
    st.session_state.processed_key = None


def _enter_guest_mode() -> None:
    st.session_state.authenticated = True
    st.session_state.is_guest = True
    st.session_state.current_user = {"id": None, "username": "guest", "display_name": "Guest"}
    st.session_state.guest_entries = []
    st.session_state.messages = []
    st.session_state.last_mood = None
    st.session_state.nudge_shown = False
    st.session_state.voice_reply = None
    st.session_state.processed_key = None


def _sign_out() -> None:
    for key in [
        "authenticated", "current_user", "is_guest", "guest_entries",
        "messages", "last_mood", "nudge_shown", "last_audio",
        "voice_reply", "processed_key", "welcome_audio",
    ]:
        st.session_state.pop(key, None)
    _init_session_state()
    st.rerun()


_init_session_state()


# ═══════════════════════════════════════════════════════════════════════════════
# LOGIN / REGISTRATION GATE
# ═══════════════════════════════════════════════════════════════════════════════
def render_login_page() -> None:
    """Render the MindLog local-first authentication & guest access screen."""
    st.markdown("""
    <style>
    section[data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    col_brand, col_auth = st.columns([1, 1.2], gap="large")

    with col_brand:
        st.markdown(
            '<div class="auth-pill">🟢 100% On-Device &amp; Private</div>',
            unsafe_allow_html=True,
        )
        st.markdown(f"# {APP_ICON} {APP_TITLE}")
        st.markdown("*your AI friend who actually listens 💙*")
        st.markdown(
            "Unlock your local journal, track long-term emotional trends, and "
            "chat privately with your offline AI companion."
        )
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div class="auth-feature-card">
            <div class="auth-feature-title">🔐 Local PBKDF2-SHA256 Auth</div>
            <div class="auth-feature-desc">
                Credentials stay in your local SQLite database — never transmitted to external servers.
            </div>
        </div>
        <div class="auth-feature-card">
            <div class="auth-feature-title">🧘 Isolated Mood &amp; Somatic History</div>
            <div class="auth-feature-desc">
                Each registered account keeps its own private chat history, mood charts, and wellness insights.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_auth:
        with st.container(border=True):
            tab_in, tab_up, tab_reset = st.tabs([
                "🔐 Sign In",
                "✨ Create Account",
                "🔑 Reset PIN",
            ])

            with tab_in:
                with st.form("signin_form", clear_on_submit=False):
                    username = st.text_input("Username", placeholder="e.g., rohit")
                    password = st.text_input("Password", type="password", placeholder="Enter your password")
                    st.caption("🔒 Only registered accounts can unlock saved journals.")
                    submitted = st.form_submit_button(
                        "Unlock My Journal →",
                        type="primary",
                        use_container_width=True,
                    )

                if submitted:
                    ok, msg, user = db.authenticate_user(username, password)
                    if ok and user:
                        _complete_login(user)
                        st.rerun()
                    else:
                        st.error(msg)

                st.markdown(
                    "<div style='text-align:center; color:#CCD6E0; opacity:0.55; "
                    "font-size:0.8rem; margin: 4px 0;'>— or —</div>",
                    unsafe_allow_html=True,
                )
                if st.button(
                    "Continue in Guest Mode (No history saved)",
                    use_container_width=True,
                    key="guest_mode_btn",
                ):
                    _enter_guest_mode()
                    st.rerun()

            with tab_up:
                with st.form("signup_form", clear_on_submit=False):
                    c1, c2 = st.columns(2)
                    with c1:
                        disp_name = st.text_input("Display Name", placeholder="e.g., Rohit")
                    with c2:
                        new_user = st.text_input("Username", placeholder="e.g., rohit_g")
                    new_pass = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Minimum 6 characters",
                    )
                    confirm_pass = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter password",
                    )
                    recovery_pin = st.text_input(
                        "Offline Recovery PIN (optional, 4 digits)",
                        type="password",
                        max_chars=4,
                        placeholder="e.g., 2026",
                    )
                    create_submitted = st.form_submit_button(
                        "Create Local Vault & Start Journaling",
                        type="primary",
                        use_container_width=True,
                    )

                if create_submitted:
                    if new_pass != confirm_pass:
                        st.error("Passwords do not match. Please check and try again.")
                    else:
                        ok, msg, user = db.create_user(
                            username=new_user,
                            display_name=disp_name,
                            password=new_pass,
                            recovery_pin=recovery_pin,
                        )
                        if ok and user:
                            _complete_login(user)
                            st.rerun()
                        else:
                            st.error(msg)

            with tab_reset:
                with st.form("reset_form", clear_on_submit=False):
                    r_user = st.text_input("Username", placeholder="Registered username")
                    r_pin = st.text_input(
                        "4-Digit Recovery PIN",
                        type="password",
                        max_chars=4,
                        placeholder="PIN set during registration",
                    )
                    r_pass = st.text_input(
                        "New Password",
                        type="password",
                        placeholder="Minimum 6 characters",
                    )
                    r_confirm = st.text_input(
                        "Confirm New Password",
                        type="password",
                        placeholder="Re-enter new password",
                    )
                    reset_submitted = st.form_submit_button(
                        "Reset Local Password",
                        use_container_width=True,
                    )

                if reset_submitted:
                    if r_pass != r_confirm:
                        st.error("New passwords do not match.")
                    else:
                        ok, msg = db.reset_password_with_pin(r_user, r_pin, r_pass)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)

            st.caption("🛡️ Private journaling tool · Zero cloud tracking")


if not st.session_state.authenticated:
    render_login_page()
    st.stop()


# ── Active User Data Access Helpers (Registered vs Guest Mode) ────────────────
_is_guest: bool = bool(st.session_state.is_guest)
_current_user: dict = st.session_state.current_user or {"id": None, "username": "guest", "display_name": "Guest"}
_active_user_id: int | None = None if _is_guest else _current_user.get("id")


def _get_active_entries() -> pd.DataFrame:
    if not _is_guest:
        return db.get_all_entries(user_id=_active_user_id)
    if not st.session_state.guest_entries:
        return pd.DataFrame()
    df = pd.DataFrame(st.session_state.guest_entries)
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["entry_date"] = pd.to_datetime(df["entry_date"])
    return df


def _get_daily_averages(entries_df: pd.DataFrame) -> pd.DataFrame:
    if not _is_guest:
        return db.get_daily_averages(user_id=_active_user_id)
    if entries_df.empty:
        return pd.DataFrame()
    grouped = (
        entries_df.groupby("entry_date", as_index=False)
        .agg(avg_mood=("mood_score", "mean"), entry_count=("mood_score", "count"))
        .sort_values("entry_date")
    )
    grouped["entry_date"] = pd.to_datetime(grouped["entry_date"])
    return grouped


def _get_weekly_averages(entries_df: pd.DataFrame) -> pd.DataFrame:
    if not _is_guest:
        return db.get_weekly_averages(user_id=_active_user_id)
    if entries_df.empty:
        return pd.DataFrame()
    df = entries_df.copy()
    df["week"] = df["created_at"].dt.to_period("W").dt.start_time
    return df.groupby("week")["mood_score"].mean().reset_index().rename(
        columns={"mood_score": "avg_mood"}
    )


def _get_word_frequency(entries_df: pd.DataFrame, n_recent: int = 30) -> dict:
    if not _is_guest:
        return db.get_word_frequency(n_recent, user_id=_active_user_id)
    if entries_df.empty:
        return {}
    stop_words = {
        "i", "the", "a", "and", "to", "was", "is", "it", "my", "me",
        "in", "of", "that", "so", "but", "just", "have", "had", "with",
        "for", "on", "at", "this", "today", "day", "really", "very",
        "got", "get", "feel", "felt", "bit", "little", "been", "not",
        "am", "are", "do", "did", "an", "we", "he", "she",
    }
    words_list = []
    for text in entries_df.tail(n_recent)["content"]:
        words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
        words_list.extend([w for w in words if w not in stop_words])
    return dict(Counter(words_list).most_common(20))


# ── Shared: process one journal entry (text → score → LLM → optionally TTS) ──
def process_entry(user_text: str, auto_speak: bool = False, tts_lang: str = "en", is_voice: bool = False) -> str:
    """Translate input if non-English, score, save, get LLM reply, optionally generate TTS."""
    # Translate non-English user input to English for accurate VADER, CBT & SLM reasoning
    english_text = trans.translate_to_english(user_text, hint_lang=tts_lang)

    # 1. Sentiment scoring (silent)
    result = se.score_entry(english_text)
    st.session_state.last_mood = result.mood_score

    # 2. Save entry (DB for registered user, memory-only for guest)
    if _is_guest:
        now = datetime.now()
        st.session_state.guest_entries.append({
            "created_at": now.isoformat(),
            "entry_date": now.date().isoformat(),
            "content": user_text,
            "mood_score": round(result.mood_score, 2),
            "compound": round(result.compound, 4),
            "sentiment": result.sentiment,
            "emotions": ", ".join(result.emotions),
        })
    else:
        db.save_entry(
            content=user_text,
            mood_score=result.mood_score,
            compound=result.compound,
            sentiment=result.sentiment,
            emotions=", ".join(result.emotions),
            user_id=_active_user_id,
        )

    # 3. Build LLM history
    llm_history = [{"role": m["role"], "content": m["content"]}
                   for m in st.session_state.messages]

    # 4. LLM response (generated in English, translated dynamically in UI & voice)
    reply = llm.get_llm_response(english_text, llm_history)

    # 5. Optionally generate TTS audio
    audio_bytes = None
    if auto_speak:
        try:
            audio_bytes = ve.speak(reply, lang=tts_lang)
            st.session_state.voice_reply = audio_bytes
        except Exception as e:
            print(f"[MindLog TTS Error] {e}")
            st.session_state.voice_reply = None
            audio_bytes = None

    # 6. Store messages (session state + database for registered accounts)
    distortions = toolkit.detect_cognitive_distortions(english_text)
    display_user_text = f"🎤 {user_text}" if is_voice else user_text
    user_msg = {"role": "user", "content": display_user_text}
    assistant_msg = {
        "role": "assistant",
        "content": reply,
        "mood_score": result.mood_score,
        "emotions": result.emotions,
        "sentiment": result.sentiment,
        "distortions": [d.name for d in distortions],
        "audio": audio_bytes,
        "audio_lang": tts_lang if audio_bytes else None,
        "autoplay": True if audio_bytes else False,
    }
    st.session_state.messages.append(user_msg)
    st.session_state.messages.append(assistant_msg)

    if not _is_guest:
        db.save_chat_message(
            role="user",
            content=display_user_text,
            user_id=_active_user_id,
        )
        db.save_chat_message(
            role="assistant",
            content=reply,
            mood_score=result.mood_score,
            sentiment=result.sentiment,
            emotions=", ".join(result.emotions) if result.emotions else "",
            user_id=_active_user_id,
        )

    # 7. Pattern check
    fresh = _get_active_entries()
    wf = _get_word_frequency(fresh, 30)
    pat = pd_engine.analyse(fresh, wf)
    if pat.has_pattern and not st.session_state.nudge_shown:
        st.session_state.nudge_shown = True
        if not _is_guest:
            db.log_nudge(pat.nudge_message, user_id=_active_user_id)

    return reply


# ── Chart builders ────────────────────────────────────────────────────────────
def build_mood_chart(df_daily: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    if df_daily.empty:
        fig.add_annotation(
            text="Journal a few entries to see your mood trend!",
            xref="paper", yref="paper", x=0.5, y=0.5,
            showarrow=False, font=dict(color="#CCD6E0", size=13),
        )
    else:
        fig.add_hrect(y0=5, y1=7, fillcolor="rgba(0,201,177,0.06)", layer="below", line_width=0)
        fig.add_trace(go.Scatter(
            x=df_daily["entry_date"], y=df_daily["avg_mood"],
            mode="lines+markers",
            line=dict(color="#00C9B1", width=2.5, shape="spline"),
            marker=dict(
                size=8,
                color=df_daily["avg_mood"],
                colorscale=[[0,"#FF6B9D"],[0.4,"#FFD600"],[0.7,"#7BC67E"],[1,"#00C9B1"]],
                cmin=1, cmax=10, line=dict(color="#0D1B2A", width=1.5),
            ),
            name="Daily Avg Mood",
            hovertemplate="<b>%{x|%b %d}</b><br>Mood: %{y:.1f}/10<extra></extra>",
        ))
        if len(df_daily) >= 3:
            df_daily = df_daily.copy()
            df_daily["rolling"] = df_daily["avg_mood"].rolling(3, min_periods=1).mean()
            fig.add_trace(go.Scatter(
                x=df_daily["entry_date"], y=df_daily["rolling"],
                mode="lines", line=dict(color="#9B5DE5", width=1.5, dash="dot"),
                name="3-day avg", hoverinfo="skip",
            ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CCD6E0", family="Segoe UI"),
        xaxis=dict(gridcolor="#1A3A5C", tickfont=dict(size=10), title=""),
        yaxis=dict(gridcolor="#1A3A5C", range=[0.5,10.5], title="Mood",
                   tickfont=dict(size=10), dtick=2),
        legend=dict(font=dict(size=10), bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=10,r=10,t=10,b=10), height=230,
    )
    return fig


def build_weekly_bar(df_weekly: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    if df_weekly.empty:
        return fig
    colors = [se.mood_color(v) for v in df_weekly["avg_mood"]]
    fig.add_trace(go.Bar(
        x=df_weekly["week"].dt.strftime("W/C %b %d"),
        y=df_weekly["avg_mood"], marker_color=colors,
        hovertemplate="<b>%{x}</b><br>Avg: %{y:.1f}/10<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CCD6E0", family="Segoe UI"),
        xaxis=dict(gridcolor="#1A3A5C", tickfont=dict(size=9), title=""),
        yaxis=dict(gridcolor="#1A3A5C", range=[0,11], title="", tickfont=dict(size=9)),
        margin=dict(l=10,r=10,t=10,b=10), height=180,
    )
    return fig


# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR — Account + Dashboard + Voice Settings
# ═══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown(f"## {APP_ICON} {APP_TITLE}")
    st.markdown("*Your private mood journal*")

    if _is_guest:
        st.markdown(
            '<div class="account-card">'
            '<b>👤 Guest Mode</b><br>'
            '<span style="font-size:0.78rem;opacity:0.8;">Temporary session · not saved</span>'
            '</div>',
            unsafe_allow_html=True,
        )
        if st.button("🔐 Sign In / Register", use_container_width=True, key="sidebar_auth_btn"):
            _sign_out()
    else:
        st.markdown(
            f'<div class="account-card">'
            f'<b>🔒 {_current_user["display_name"]}</b><br>'
            f'<span style="font-size:0.78rem;color:#00C9B1;">@{_current_user["username"]}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
        if st.button("🚪 Sign Out", use_container_width=True, key="sidebar_signout_btn"):
            _sign_out()

    st.divider()

    # ── Language & Voice Settings ──────────────────────────────────────────
    st.markdown("### 🌐 Language & Voice")
    voice_auto_speak = st.toggle(
        "Auto-play AI voice reply",
        value=True,
        help="When on, MindLog will speak its response aloud after each entry.",
    )
    tts_lang = st.selectbox(
        "Voice & Chat language",
        options=list(LANG_DICT.keys()),
        format_func=lambda x: LANG_DICT.get(x, x),
        index=0,
        help="MindLog translates both chat text and spoken audio into this language.",
    )
    translate_chat_text = st.toggle(
        "Translate chat text",
        value=True,
        help="Automatically translate AI replies, nudges, and welcome text into the selected language.",
    )
    st.divider()

    # ── Stats ──────────────────────────────────────────────────────────────
    all_entries = _get_active_entries()
    total = len(all_entries) if _is_guest else db.total_entries(user_id=_active_user_id)
    daily_df = _get_daily_averages(all_entries)
    weekly_df = _get_weekly_averages(all_entries)

    col1, col2 = st.columns(2)
    col1.metric("📓 Entries", total)
    if not all_entries.empty:
        recent_score = all_entries.tail(1)["mood_score"].values[0]
        prev_score   = all_entries.tail(2).head(1)["mood_score"].values[0] if total > 1 else recent_score
        delta = round(recent_score - prev_score, 1)
        col2.metric("Last Mood", f"{recent_score:.1f}/10",
                    f"{'+' if delta>0 else ''}{delta}", delta_color="normal")
        overall_avg = round(all_entries["mood_score"].mean(), 1)
        st.markdown(f"**Overall Avg:** `{overall_avg}/10` {se.mood_label(overall_avg)}")

    w_stats = (
        st.session_state.guest_wellness_stats
        if _is_guest
        else db.get_wellness_stats(user_id=_active_user_id)
    )
    st.caption(
        f"🧘 Somatic resets: **{w_stats['sessions']}** ({w_stats['minutes']} min) · "
        f"🧩 CBT reframes: **{w_stats['reframes']}**"
    )

    st.divider()

    # ── Charts ─────────────────────────────────────────────────────────────
    st.markdown("**📈 Mood Trend**")
    st.plotly_chart(build_mood_chart(daily_df), width="stretch", key="trend")

    if not weekly_df.empty and len(weekly_df) > 1:
        st.markdown("**📊 Weekly Averages**")
        st.plotly_chart(build_weekly_bar(weekly_df), width="stretch", key="weekly")

    st.divider()

    # ── Pattern insights ────────────────────────────────────────────────────
    if total >= 5:
        wf  = _get_word_frequency(all_entries, 30)
        pat = pd_engine.analyse(all_entries, wf)
        if pat.day_of_week_insight:
            st.markdown(f'<div class="pattern-insight">📅 {pat.day_of_week_insight}</div>',
                        unsafe_allow_html=True)
        if pat.streak_info:
            st.markdown(f'<div class="pattern-insight">🔍 {pat.streak_info}</div>',
                        unsafe_allow_html=True)
        if pat.recent_avg and pat.baseline_avg:
            st.markdown(f"**Recent 7-day avg:** `{pat.recent_avg}/10` | "
                        f"**Baseline:** `{pat.baseline_avg}/10`")

    if total >= 3:
        wf = _get_word_frequency(all_entries, 20)
        if wf:
            top = list(wf.items())[:6]
            words_str = " · ".join(f"`{w}` ×{c}" for w, c in top)
            st.markdown(f"**🔡 Common themes:** {words_str}")

    st.divider()
    st.caption("🛡️ *MindLog is a journaling tool, not a mental health service.*")

    # ── New Conversation button ────────────────────────────────────────────
    st.divider()
    if st.button("🗑️ New Conversation", use_container_width=True,
                 help="Clear chat history and start a fresh conversation"):
        if not _is_guest:
            db.clear_chat_messages(user_id=_active_user_id)
        st.session_state.messages = []
        st.session_state.last_mood = None
        st.session_state.nudge_shown = False
        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN — Header
# ═══════════════════════════════════════════════════════════════════════════════
hcol, mcol = st.columns([3, 1])
with hcol:
    st.markdown(f"# {APP_ICON} {APP_TITLE}")
    st.markdown("*your AI friend who actually listens 💙*")
with mcol:
    if st.session_state.last_mood is not None:
        score = st.session_state.last_mood
        st.markdown(
            f"<div style='text-align:right;padding-top:8px;'>"
            f"<span style='color:#CCD6E0;font-size:0.85rem;'>Last entry</span><br>"
            f"<span style='color:{se.mood_color(score)};font-size:1.6rem;font-weight:bold;'>"
            f"{score:.1f}/10</span><br>"
            f"<span style='font-size:1.2rem;'>{se.mood_label(score)}</span></div>",
            unsafe_allow_html=True,
        )

if _is_guest:
    st.markdown(
        '<div class="guest-banner">👤 <b>Guest Mode Active</b> — Your messages are private to this browser tab and will not be saved to the database. Create a free local account from the sidebar to keep your mood history.</div>',
        unsafe_allow_html=True,
    )

st.divider()

def _tx(text: str) -> str:
    """Translate UI/chat markdown into the selected language when enabled."""
    if not translate_chat_text or tts_lang == "en":
        return text
    return trans.translate_markdown(text, target_lang=tts_lang)


# ── Nudge banner ─────────────────────────────────────────────────────────────
if total >= 5 and not st.session_state.nudge_shown:
    wf = _get_word_frequency(all_entries, 30)
    pat = pd_engine.analyse(all_entries, wf)
    if pat.has_pattern:
        st.session_state.nudge_shown = True
        if not _is_guest:
            db.log_nudge(pat.nudge_message, user_id=_active_user_id)
        st.markdown(f'<div class="nudge-box">💙 <b>{_tx("A gentle check-in")}</b><br>{_tx(pat.nudge_message)}</div>',
                    unsafe_allow_html=True)
        st.markdown(f'<div class="helpline-box">📞 {_tx(HELPLINE_TEXT)}</div>',
                    unsafe_allow_html=True)

# ── Chat history ──────────────────────────────────────────────────────────────
for idx, msg in enumerate(st.session_state.messages):
    avatar = APP_ICON if msg["role"] == "assistant" else "🧑"
    with st.chat_message(msg["role"], avatar=avatar):
        show_orig = st.session_state.msg_show_original.get(idx, False)
        if msg["role"] == "assistant" and translate_chat_text and tts_lang != "en" and not show_orig:
            rendered_content = trans.translate_markdown(msg["content"], target_lang=tts_lang)
        else:
            rendered_content = msg["content"]
        st.markdown(rendered_content)
        if msg.get("mood_score"):
            score = msg["mood_score"]
            em_str = " · ".join(msg.get("emotions", [])) or "—"
            st.caption(
                f"Mood: **{score:.1f}/10** {se.mood_label(score)} "
                f"| Sentiment: *{msg.get('sentiment','—')}* "
                f"| Emotions: *{em_str}*"
            )
        if msg.get("distortions"):
            d_str = ", ".join(msg["distortions"])
            cbt_note = _tx(f"CBT Thought-Trap Check: **{d_str}** — open the **🧘 Somatic & CBT Toolkit** tab to reframe.")
            st.caption(f"🧩 {cbt_note}")

        # ── Audio voice player & translate toggle for assistant replies ──────
        if msg["role"] == "assistant":
            audio_data = msg.get("audio")
            audio_lang = msg.get("audio_lang", "en")
            should_autoplay = msg.pop("autoplay", False)

            if audio_data:
                col_aud, col_btn = st.columns([5, 1])
                with col_aud:
                    st.audio(audio_data, format="audio/mp3", autoplay=should_autoplay)
                    if audio_lang and audio_lang != "en":
                        lang_label = LANG_DICT.get(audio_lang, audio_lang)
                        st.caption(f"🗣️ *Spoken in {lang_label}*")
                with col_btn:
                    if st.button("🔄", key=f"re_voice_{idx}", help=f"Re-generate voice in {LANG_DICT.get(tts_lang, tts_lang)}"):
                        with st.spinner(f"Speaking in {LANG_DICT.get(tts_lang, tts_lang)}…"):
                            new_audio = ve.speak(msg["content"], lang=tts_lang)
                            if new_audio:
                                msg["audio"] = new_audio
                                msg["audio_lang"] = tts_lang
                                msg["autoplay"] = True
                                st.rerun()
            else:
                if translate_chat_text and tts_lang != "en":
                    col_btn, col_tr, _ = st.columns([1.4, 1.4, 3.2])
                else:
                    col_btn, _ = st.columns([1.4, 4.6])
                    col_tr = None

                with col_btn:
                    lang_label = LANG_DICT.get(tts_lang, "English")
                    btn_text = "🔊 Play Voice" if tts_lang == "en" else f"🔊 Play in {lang_label}"
                    if st.button(btn_text, key=f"play_voice_{idx}", help=f"Listen to this reply in {lang_label}"):
                        with st.spinner(f"Generating voice in {lang_label}…"):
                            new_audio = ve.speak(msg["content"], lang=tts_lang)
                            if new_audio:
                                msg["audio"] = new_audio
                                msg["audio_lang"] = tts_lang
                                msg["autoplay"] = True
                                st.rerun()

                if col_tr is not None:
                    with col_tr:
                        tr_label = "🌐 Show English" if show_orig else f"🌐 {LANG_DICT.get(tts_lang, tts_lang)}"
                        if st.button(tr_label, key=f"toggle_orig_{idx}", help="Toggle between translated text and original English"):
                            st.session_state.msg_show_original[idx] = not show_orig
                            st.rerun()

# ── Welcome ────────────────────────────────────────────────────────────────────
if not st.session_state.messages:
    greeting_name = "" if _is_guest else f", **{_current_user['display_name']}**"
    welcome_text = (
        f"yooo what's good{greeting_name}! 😄 welcome to **MindLog** — I'm basically your journal "
        "that talks back lol\n\n"
        "you can **type** whatever's on your mind below, or hit the **🎤 mic tab** "
        "if you're too lazy to type (no judgment 😂)\n\n"
        "**so tell me — how's life treating you today?** ✨"
    )
    rendered_welcome = _tx(welcome_text)
    with st.chat_message("assistant", avatar=APP_ICON):
        st.markdown(rendered_welcome)
        if st.session_state.get("welcome_audio"):
            st.audio(st.session_state.welcome_audio, format="audio/mp3",
                     autoplay=st.session_state.pop("welcome_autoplay", False))
        else:
            col_w_btn, _ = st.columns([1, 4])
            with col_w_btn:
                if st.button("🔊 Play Voice", key="play_welcome_voice", help="Listen to welcome message"):
                    with st.spinner("Generating voice…"):
                        wa = ve.speak(welcome_text, lang=tts_lang)
                        if wa:
                            st.session_state.welcome_audio = wa
                            st.session_state.welcome_autoplay = True
                            st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# INPUT AREA — Three tabs: Type  |  Speak  |  Somatic & CBT Toolkit
# ═══════════════════════════════════════════════════════════════════════════════
tab_text, tab_voice, tab_toolkit = st.tabs([
    "✍️  Type your entry",
    "🎤  Speak your entry",
    "🧘  Somatic & CBT Toolkit",
])

# ────────────────────────────────────────────────────────────────────────────
# TAB 1 — Text input (original chat input)
# ────────────────────────────────────────────────────────────────────────────
with tab_text:
    if prompt := st.chat_input("what's on your mind? spill it 💬",
                                key="text_input"):
        with st.spinner("Thinking…"):
            reply = process_entry(prompt, auto_speak=voice_auto_speak, tts_lang=tts_lang)
        st.rerun()


# ────────────────────────────────────────────────────────────────────────────
# TAB 2 — Voice input
# ────────────────────────────────────────────────────────────────────────────
with tab_voice:
    st.markdown(
        '<div class="voice-active">'
        '<span style="font-size:2.5rem;">🎤</span><br>'
        '<span style="color:#00C9B1;font-weight:600;font-size:1.1rem;">Voice Mode Active</span><br>'
        '<span style="color:#CCD6E0;font-size:0.9rem;">'
        'Click the mic below, speak your journal entry, then click Stop Recording.</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    audio_value = st.audio_input(
        label="🎙️ Hold to record — speak naturally",
        key="mic_input",
    )

    if audio_value is not None:
        # Only process if this is a NEW recording (avoid reprocessing on reruns)
        audio_id = id(audio_value)
        if st.session_state.processed_key != audio_id:
            st.session_state.processed_key = audio_id

            with st.spinner("🔍 Transcribing your voice…"):
                transcript, err = ve.transcribe(audio_value, lang=tts_lang)

            if err:
                st.warning(f"🎤 {err}")
            elif transcript:
                with st.spinner("Thinking…"):
                    reply = process_entry(transcript, auto_speak=True, tts_lang=tts_lang, is_voice=True)
                st.rerun()
    else:
        # Instructions when no audio yet
        st.markdown("""
        <div style="text-align:center; padding: 20px; color: #CCD6E0; opacity: 0.7;">
        <p>💡 <b>Tips for best results:</b></p>
        <p>• Speak clearly and at a normal pace</p>
        <p>• Works best with a quiet background</p>
        <p>• You can say things like:<br>
        <i>"Today was really exhausting, I had back-to-back meetings and couldn't catch a break."</i></p>
        </div>
        """, unsafe_allow_html=True)


# ────────────────────────────────────────────────────────────────────────────
# TAB 3 — Interactive Somatic & CBT Toolkit
# ────────────────────────────────────────────────────────────────────────────
def _record_toolkit_session(session_type: str, protocol_name: str, duration_sec: int) -> None:
    """Log a completed somatic/calm session cleanly for registered or guest users."""
    if _is_guest:
        st.session_state.guest_wellness_stats["sessions"] += 1
        st.session_state.guest_wellness_stats["minutes"] = round(
            st.session_state.guest_wellness_stats["minutes"] + duration_sec / 60.0, 1
        )
    else:
        db.log_wellness_session(
            session_type=session_type,
            protocol_name=protocol_name,
            duration_sec=duration_sec,
            mood_before=st.session_state.last_mood,
            mood_after=None,
            user_id=_active_user_id,
        )


with tab_toolkit:
    st.markdown("### 🧘 Interactive Somatic & CBT Toolkit")
    st.caption("100% on-device calm-down exercises, sensory grounding, and cognitive reframing.")

    tk_sub1, tk_sub2, tk_sub3, tk_sub4, tk_sub5 = st.tabs([
        "🌬️ Guided Breathing",
        "🌿 5-4-3-2-1 Grounding",
        "🧩 CBT Thought Reframer",
        "🌊 Worry Dissolver & Calm Audio",
        "🫧 Relaxing Mini-Game",
    ])

    # ── 1. Guided Breathing ──────────────────────────────────────────────────
    with tk_sub1:
        auto_mood = st.session_state.last_mood
        if auto_mood is not None:
            recommended_proto = "Physiological Sigh" if auto_mood < 5.0 else "Box Breathing (4-4-4-4)"
            st.caption(
                f"🧭 Auto-detected current mood: **{auto_mood:.1f}/10** {se.mood_label(auto_mood)} "
                f"· Suggested: *{recommended_proto}*"
            )
        else:
            st.caption("🧭 Mood is tracked automatically as you journal in chat.")

        proto_key = st.selectbox(
            "Choose a breathing protocol",
            options=list(toolkit.BREATHING_PROTOCOLS.keys()),
            format_func=lambda k: toolkit.BREATHING_PROTOCOLS[k]["title"],
            key="breath_proto_select",
        )
        proto = toolkit.BREATHING_PROTOCOLS[proto_key]
        st.caption(proto["subtitle"])
        components.html(widgets.render_breathing_pacer_html(proto), height=305)

        total_secs = sum(p["seconds"] for p in proto["phases"]) * proto["cycles"]
        if st.button("✅ Log Completed Breathing Session", use_container_width=True, key="log_breath_btn"):
            _record_toolkit_session("breathing", proto["title"], total_secs)
            st.success(f"Logged **{proto['title']}**! Nice work taking care of your nervous system.")

    # ── 2. Interactive 5-4-3-2-1 Sensory Grounding ───────────────────────────
    with tk_sub2:
        st.caption("Tap sensory chips or type what you notice across all 5 senses to ground yourself.")
        components.html(widgets.render_interactive_grounding_html(), height=365)
        if st.button("✅ Complete Grounding Check-in", use_container_width=True, key="log_ground_btn"):
            _record_toolkit_session("grounding", "5-4-3-2-1 Interactive Grounding", 90)
            st.success("Grounding check-in logged! Hope you feel a bit more anchored right now.")

    # ── 3. CBT Cognitive Distortion Analyzer & Reframer ──────────────────────
    with tk_sub3:
        latest_user_msg = ""
        for m in reversed(st.session_state.messages):
            if m.get("role") == "user":
                latest_user_msg = m["content"].lstrip("🎤 ").strip()
                break

        if latest_user_msg and st.button("📥 Load My Latest Chat Thought", key="load_latest_thought"):
            st.session_state.cbt_thought_input = latest_user_msg

        thought_text = st.text_area(
            "What stressful thought is looping in your mind?",
            key="cbt_thought_input",
            placeholder="e.g., I always mess everything up and they probably think I'm going to fail...",
            height=90,
        )

        distortions = toolkit.detect_cognitive_distortions(thought_text)
        detected_label = "General Stress Thought"
        if thought_text.strip():
            if distortions:
                detected_label = ", ".join(d.name for d in distortions)
                for d in distortions:
                    st.markdown(
                        f'<div class="helpline-box">'
                        f'🧩 <b>{d.name}</b> <span style="opacity:0.75;">(matched: "{d.matched_phrase}")</span><br>'
                        f'{d.explanation}<br>'
                        f'<b>Ask yourself:</b> <i>{d.reframe_question}</i><br>'
                        f'<span style="color:#00C9B1;">Starter: {d.balanced_starter}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No rigid CBT thought trap matched — feel free to write a gentler, balanced perspective below anyway.")

        reframed_text = st.text_area(
            "Write a kinder, more balanced reframe",
            key="cbt_reframe_input",
            placeholder="e.g., This week has been intense, but struggling once doesn't mean I'm failing overall...",
            height=85,
        )
        if st.button("💾 Save Balanced Reframe", type="primary", use_container_width=True, key="save_reframe_btn"):
            if not thought_text.strip() or not reframed_text.strip():
                st.warning("Please fill in both your automatic thought and your balanced reframe.")
            else:
                reframe_result = se.score_entry(reframed_text)
                st.session_state.last_mood = reframe_result.mood_score
                if _is_guest:
                    st.session_state.guest_wellness_stats["reframes"] += 1
                    st.session_state.guest_reframes.insert(0, {
                        "created_at": datetime.now().isoformat(),
                        "automatic_thought": thought_text.strip(),
                        "distortion_type": detected_label,
                        "reframed_thought": reframed_text.strip(),
                    })
                else:
                    db.save_cbt_reframe(
                        automatic_thought=thought_text,
                        distortion_type=detected_label,
                        reframed_thought=reframed_text,
                        user_id=_active_user_id,
                    )
                st.success(
                    f"Balanced reframe saved privately! Auto-scored mood: "
                    f"**{reframe_result.mood_score:.1f}/10** {se.mood_label(reframe_result.mood_score)}"
                )

        saved_reframes = (
            st.session_state.guest_reframes
            if _is_guest
            else db.load_cbt_reframes(limit=5, user_id=_active_user_id)
        )
        if saved_reframes:
            with st.expander(f"📓 Recent Saved Reframes ({len(saved_reframes)})"):
                for rf in saved_reframes:
                    st.markdown(
                        f"**{rf['distortion_type']}**  \n"
                        f"*Thought:* {rf['automatic_thought']}  \n"
                        f"*Reframe:* {rf['reframed_thought']}"
                    )
                    st.divider()

    # ── 4. Worry Dissolver & Offline Calm Soundscape Mixer ──────────────────
    with tk_sub4:
        st.caption("Release heavy thoughts as stardust or mix 100% offline ambient calm sounds while you unwind.")
        components.html(widgets.render_worry_dissolver_and_soundscape_html(), height=345)
        if st.button("✅ Log Calm Reset Session", use_container_width=True, key="log_calm_btn"):
            _record_toolkit_session("calm_audio", "Worry Dissolver & Soundscape", 120)
            st.success("Calm reset logged! Hope your mind feels lighter right now.")

    # ── 5. Relaxing Mini-Game (Zen Bubble Pop & Ripple Pond) ────────────────
    with tk_sub5:
        st.caption("Take a zero-stress mindful play break — pop floating bubbles or ripple the calm pond.")
        components.html(widgets.render_relaxing_game_html(), height=365)
        if st.button("✅ Log Mindful Play Break", use_container_width=True, key="log_game_btn"):
            _record_toolkit_session("calm_game", "Zen Bubble Pop & Ripple Pond", 60)
            st.success("Mindful play break logged! Glad you took a gentle moment to unwind.")
