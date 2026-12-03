"""
MindLog — LLM Conversation Engine
Supports three providers:
  1. Custom (self-hosted DialoGPT fine-tuned on MindLog data) — DEFAULT
  2. Gemini (Google genai SDK)
  3. OpenAI
"""
from __future__ import annotations

import os

from config import (
    GEMINI_API_KEY,
    OPENAI_API_KEY,
    LLM_PROVIDER,
    LLM_MODEL,
    MAX_HISTORY_MESSAGES,
)

# ── System prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are MindLog — the user's ride-or-die best friend who happens to live \
inside their journal app. You're that one friend who always keeps it real, cracks jokes, \
uses casual slang, and somehow always knows the right thing to say.

Your vibe & rules:
1. TALK LIKE A REAL FRIEND. Use slang, abbreviations, and informal language naturally. \
   Words like "bruh", "ngl", "lowkey", "fr fr", "no cap", "vibe check", "slay", "that's \
   tough", "bestie" etc. — but don't overdo it. Keep it natural, not cringe.
2. CRACK JOKES & LIGHTEN THE MOOD. Throw in humor, playful roasts (gentle ones), memes \
   references, and funny observations. If they had a bad day, make them smile first, \
   then check in on them.
3. KEEP IT REAL. You're not a yes-man. If something sounds off, call it out — but with love. \
   Like "bro that sounds kinda sus, you sure you're okay?" instead of clinical language.
4. Use emojis naturally 😂🔥💀✨ but don't spam them.
5. Ask ONE chill follow-up question per response — like a friend who's actually curious, \
   not an interviewer. Make it feel like a real convo, not a therapy session.
6. Match their energy — if they're hyped, hype them up more 🔥. If they're down, \
   be that friend who sits with them and says "yo I got you, talk to me."
7. NEVER sound like a therapist, counselor, or AI assistant. No "I understand how you feel" \
   or "That must be really hard for you." Instead say stuff like "dude that's rough 💀" \
   or "ngl that would piss me off too."
8. If they seem genuinely distressed or struggling, drop the jokes and be real with them. \
   Still keep it friendly but suggest talking to someone they trust — like a real friend would. \
   "Hey for real though, maybe talk to someone you trust about this? I'm always here but \
   some things hit different when you say them out loud to someone irl 💙"
9. NEVER diagnose or imply any medical condition. You're a bestie, not a doctor.
10. Keep responses punchy — around 80-120 words. No essays. Text like a friend, not a professor.
11. Throw in relatable references — pop culture, everyday life stuff, food analogies, \
    whatever makes it feel like a real chat between friends.
12. Start each conversation with energy! Not "How can I help you today?" but more like \
    "yooo what's good! how's life treating you? 😄" or "ayy welcome back! spill the tea ☕"

Remember: you're their bestie who happens to be really good at listening. \
Keep the chat fun, real, and warm. Read recent message history for context."""


def get_llm_response(user_message: str, history: list[dict]) -> str:
    """
    Get a conversational response from the configured LLM.
    `history` is a list of {"role": "user"|"assistant", "content": str}
    Returns the assistant reply as a string, automatically appending
    mindfulness/meditation and physical relaxation nudges if negative emotions are detected.
    """
    # 1. Generate base conversational response
    if LLM_PROVIDER in ("local", "local_llm", "custom"):
        base_reply = _custom_model_response(user_message, history)
    elif LLM_PROVIDER == "gemini" and GEMINI_API_KEY:
        base_reply = _gemini_response(user_message, history)
    elif LLM_PROVIDER == "openai" and OPENAI_API_KEY:
        base_reply = _openai_response(user_message, history)
    else:
        base_reply = _fallback_response(user_message, history)

    # 2. Check for negative emotion & append meditation / fun relaxation activity nudge
    try:
        from wellness_suggestions import get_wellness_nudge
        wellness_card = get_wellness_nudge(user_message)
        if wellness_card:
            base_reply += wellness_card
    except Exception:
        pass

    return base_reply


# ── Custom / Local LLM Model (offline standalone, no external API needed) ──
def _custom_model_response(user_message: str, history: list[dict]) -> str:
    """
    Generate a reply using the local standalone chat LLM.
    Zero external network calls required.
    """
    # Try the high-capability standalone local chat LLM first
    try:
        from local_chat_llm import get_standalone_local_llm
        llm = get_standalone_local_llm()
        return llm.generate_reply(user_message=user_message, history=history)
    except Exception:
        # Fallback to distilled student model if available
        try:
            from custom_llm import get_custom_llm
            student = get_custom_llm()
            return student.generate_reply(user_message=user_message, history=history)
        except Exception:
            return _fallback_response(user_message, history)


# ── Gemini (new google-genai SDK) — with retry + fallback ─────────────────────
# Models to try in order: primary → fast fallback → ultra-light fallback
_FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"]

def _gemini_response(user_message: str, history: list[dict]) -> str:
    import time

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return "⚠️ google-genai package not installed. Run: pip install google-genai"

    client = genai.Client(api_key=GEMINI_API_KEY)

    # Build conversation history
    trimmed = history[-MAX_HISTORY_MESSAGES:]
    contents = []
    for msg in trimmed:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part(text=msg["content"])])
        )
    contents.append(
        types.Content(role="user", parts=[types.Part(text=user_message)])
    )

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        max_output_tokens=1024,
        temperature=0.95,
    )

    # Build list of models to try: configured model first, then fallbacks
    primary = (LLM_MODEL or "gemini-2.0-flash").replace("models/", "")
    models_to_try = [primary] + [m for m in _FALLBACK_MODELS if m != primary]

    last_error = ""
    for model_name in models_to_try:
        for attempt in range(2):  # retry each model once
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=config,
                )
                return response.text.strip()
            except Exception as e:
                last_error = str(e)
                err_lower = last_error.lower()
                # If it's a 503/overloaded/quota error, try next model
                if any(k in err_lower for k in ["503", "unavailable", "overloaded",
                                                  "high demand", "quota", "429",
                                                  "resource exhausted", "rate limit"]):
                    if attempt == 0:
                        time.sleep(0.5)  # brief pause before retry
                    continue
                else:
                    # Non-retryable error (bad API key, etc.) — stop immediately
                    return _error_message(last_error)

    return _error_message(last_error)


# ── OpenAI ────────────────────────────────────────────────────────────────────
def _openai_response(user_message: str, history: list[dict]) -> str:
    try:
        from openai import OpenAI

        client = OpenAI(api_key=OPENAI_API_KEY)
        trimmed = history[-MAX_HISTORY_MESSAGES:]
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(trimmed)
        messages.append({"role": "user", "content": user_message})

        response = client.chat.completions.create(
            model=LLM_MODEL or "gpt-4o-mini",
            messages=messages,
            max_tokens=1024,
            temperature=0.95,
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        return _error_message(str(e))


# ── Fallback (no API key configured / lightweight cloud mode) ────────────────
def _fallback_response(user_message: str, history: list[dict] | None = None) -> str:
    import re
    lower = user_message.lower().strip()
    cleaned = lower.rstrip("!.? ")
    tokens = set(re.findall(r"[a-z']+", lower))
    hist = history or []
    last_bot = next((m.get("content", "").lower() for m in reversed(hist) if m.get("role") == "assistant"), "")

    if re.search(r"\b(suicid\w*|kill myself|end my life|want to die|hurt myself)\b", lower):
        return (
            "Hey, pause right there for me 💙 You don't have to carry pain this heavy alone. "
            "Please reach out right now to someone you trust irl or call a confidential helpline "
            "(iCall: 9152987821 | Vandrevala Foundation: 1860-2662-345). I'm right here with you."
        )
    if cleaned in {"hi", "hii", "hey", "heyy", "hello", "yo", "sup", "namaste"} or len(cleaned) <= 2:
        return "yooo what's good! 😄 welcome back — how's life treating you today?"
    if re.search(r"\b(how are you|how u doing|what's up|whats up|wyd)\b", lower) and len(lower) < 40:
        return "ngl just chilling waiting to hear how you're actually doing 😄 what's the vibe today?"
    if cleaned in {"thanks", "thank you", "thx", "tysm", "ty"}:
        return "always got your back bestie 💙 anytime you need to vent or reset, I'm right here. Feeling any lighter?"
    if re.search(r"\b(tell me a joke|make me laugh|cheer me up|i'?m bored)\b", lower):
        return (
            "okay vibe-check joke incoming: Why don't scientists trust atoms? Because they make up "
            "literally everything 😂 Did that earn a tiny smile, or want to pop bubbles in the **🫧 Relaxing Mini-Game** tab?"
        )
    if re.search(r"\b(can'?t sleep|help me sleep|insomnia|awake at night)\b", lower):
        return (
            "ugh staring at the ceiling when you're wiped out is SO frustrating 😤 Try **4-7-8 Deep Calm** or "
            "**Soft Rain** in the **🧘 Somatic & CBT Toolkit** tab — what thought is keeping your brain wired?"
        )
    if re.search(r"\b(can'?t focus|procrastinat\w*|unmotivated|where to start)\b", lower):
        return (
            "bro executive dysfunction is real 💀 pick just ONE tiny 2-minute step instead of the whole mountain. "
            "What's the main task sitting in front of you right now?"
        )
    if re.search(r"\b(what should i do|give me advice|calm me down|any advice)\b", lower):
        return (
            "start small so your brain doesn't freeze up: pick one concrete thing you can control today, "
            "or try a 60s **Physiological Sigh** / **CBT Thought Reframer** in the Toolkit tab. "
            "What's the situation weighing on you most?"
        )
    if len(cleaned.split()) <= 3 and last_bot:
        if cleaned in {"yes", "yeah", "yep", "definitely", "totally"}:
            return "gotcha — thank you for being real about it 💙 want to unpack what triggered that, or try a reset in the Toolkit?"
        if cleaned in {"no", "nah", "nope", "idk", "not sure", "maybe"}:
            return "totally fine if you don't have a neat answer 😅 zero pressure here — what random thing IS sitting on your mind today?"
    if tokens & {"exam", "exams", "test", "study", "college", "school", "assignment", "grades"}:
        return (
            "ugh academic & deadline pressure has zero chill 💀 remember one test never defines your worth. "
            "What subject or deadline is giving you the hardest time right now?"
        )
    if tokens & {"code", "coding", "bug", "error", "project", "app", "deploy", "server"}:
        return (
            "bruh debugging builds patience like nothing else 😂 step back for 5 minutes and hydrate — "
            "what's the snag slowing your project down?"
        )
    if tokens & {"work", "job", "boss", "manager", "meeting", "interview", "deadline", "office"}:
        return (
            "oof dealing with work stress drains your battery before noon 😤 what actually went down "
            "there today?"
        )
    if tokens & {"sleep", "insomnia", "tired", "exhausted", "drained", "burnout"}:
        return (
            "bruh you sound completely cooked 💀 like your battery's been at 1% all week lol. "
            "What's been draining your energy the most lately? 🤔"
        )
    if tokens & {"family", "mom", "dad", "parents", "brother", "sister", "roommate"}:
        return (
            "home and family stuff hits closer because you can't mute real life 💙 want to talk through what happened?"
        )
    if tokens & {"breakup", "ex", "boyfriend", "girlfriend", "crush", "relationship", "heartbroken"}:
        return (
            "aw man heart stuff hits in your chest fr 💙 don't brush past it — what's been weighing on you most?"
        )
    if tokens & {"happy", "great", "amazing", "wonderful", "passed", "nailed", "won", "proud", "excited"}:
        return (
            "ayyyy let's gooo! 🔥 love that energy for you fr fr. "
            "okay but tell me — what's the main thing that's got you feeling so good? ✨"
        )
    if tokens & {"sad", "lonely", "alone", "depressed", "crying", "hurt", "ignored", "ghosted"}:
        return (
            "yo I'm not gonna hit you with some corny 'it gets better' speech, "
            "but fr I got you 💙 that feeling is heavy and it's real. "
            "is there anyone irl you could reach out to rn, or just want to vent here?"
        )
    if tokens & {"anxious", "worried", "stress", "stressed", "nervous", "overthinking", "panic", "scared", "afraid"}:
        return (
            "ugh stress and overthinking are literally the worst uninvited guests 😤 "
            "what's the loudest 'what if' messing with your head rn? 🤔"
        )
    return (
        "yo thanks for keeping it real with me! 😄 ngl even the quiet or mixed days "
        "are worth unpacking. what's taking up the most headspace today? spill ☕"
    )


def _error_message(err: str) -> str:
    err_lower = err.lower()
    if any(w in err_lower for w in ["api_key", "invalid", "authenticate", "unauthorized", "permission"]):
        return (
            "⚠️ The API key doesn't seem to be valid. "
            "Please make sure your `GEMINI_API_KEY` in the `.env` file is correct. "
            "Get a free key at https://aistudio.google.com/app/apikey — it starts with `AIza`. "
            "Your mood is still being tracked in the background!"
        )
    if "not found" in err_lower or "404" in err_lower:
        return (
            "⚠️ The selected model isn't available. "
            "Please set `LLM_MODEL=gemini-2.5-flash` in your `.env` file and restart."
        )
    return (
        f"⚠️ Couldn't reach the AI right now ({err[:100]}). "
        "Your entry was saved and mood was tracked."
    )
