"""
MindLog — Multilingual Text Translation Engine
Supports live two-way text translation across MindLog's 7 supported languages:
English, Hindi, Kannada, French, Spanish, German, and Japanese.
Includes in-memory caching and paragraph-preserving Markdown translation.
"""
from __future__ import annotations

import threading
import urllib.parse
import requests

SUPPORTED_LANGUAGES: dict[str, str] = {
    "en": "English 🇬🇧",
    "hi": "Hindi 🇮🇳",
    "kn": "Kannada 🇮🇳",
    "fr": "French 🇫🇷",
    "es": "Spanish 🇪🇸",
    "de": "German 🇩🇪",
    "ja": "Japanese 🇯🇵",
}

SPEECH_RECOGNITION_LOCALES: dict[str, str] = {
    "en": "en-IN",
    "hi": "hi-IN",
    "kn": "kn-IN",
    "fr": "fr-FR",
    "es": "es-ES",
    "de": "de-DE",
    "ja": "ja-JP",
}

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}

_CACHE_LOCK = threading.Lock()
_TRANSLATION_CACHE: dict[tuple[str, str, str], str] = {}


def _request_translation(text: str, target_lang: str, source_lang: str = "auto") -> str:
    """Perform HTTP translation via public Google Translate GTX + dict fallback."""
    # Endpoint 1: GTX
    try:
        url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl={source_lang}&tl={target_lang}&dt=t&q={urllib.parse.quote(text)}"
        )
        res = requests.get(url, headers=_HEADERS, timeout=6)
        if res.status_code == 200:
            data = res.json()
            translated = "".join(
                seg[0] for seg in (data[0] or []) if seg and isinstance(seg, list) and seg[0]
            )
            if translated.strip():
                return translated.strip()
    except Exception as exc:
        print(f"[MindLog Translation Warning] Primary endpoint error: {exc}")

    # Endpoint 2: Chrome dictionary client fallback
    try:
        url2 = (
            "https://clients5.google.com/translate_a/t"
            f"?client=dict-chrome-ex&sl={source_lang}&tl={target_lang}&q={urllib.parse.quote(text)}"
        )
        res2 = requests.get(url2, headers=_HEADERS, timeout=6)
        if res2.status_code == 200:
            data2 = res2.json()
            if isinstance(data2, list) and data2:
                if isinstance(data2[0], str):
                    return data2[0].strip()
                if isinstance(data2[0], list):
                    joined = "".join(
                        s[0] for s in data2 if s and isinstance(s, list) and s[0]
                    ).strip()
                    if joined:
                        return joined
    except Exception as exc:
        print(f"[MindLog Translation Warning] Fallback endpoint error: {exc}")

    return text


def translate_text(text: str, target_lang: str, source_lang: str = "auto") -> str:
    """Translate plain text into target_lang with thread-safe in-memory caching."""
    if not text or not text.strip():
        return text
    if not target_lang or (target_lang == "en" and source_lang == "en"):
        return text
    if target_lang == source_lang:
        return text

    # Fast skip for English target when text is already pure ASCII English-like
    key = (text, target_lang, source_lang)
    with _CACHE_LOCK:
        cached = _TRANSLATION_CACHE.get(key)
    if cached is not None:
        return cached

    translated = _request_translation(text, target_lang=target_lang, source_lang=source_lang)

    with _CACHE_LOCK:
        if len(_TRANSLATION_CACHE) > 500:
            _TRANSLATION_CACHE.clear()
        _TRANSLATION_CACHE[key] = translated

    return translated


def translate_markdown(text: str, target_lang: str, source_lang: str = "auto") -> str:
    """
    Translate multi-paragraph Markdown text while preserving line breaks
    and horizontal divider lines ('---').
    """
    if not text or not target_lang or target_lang == "en" and source_lang == "en":
        return text
    if target_lang == source_lang:
        return text

    key = (f"__MD__:{text}", target_lang, source_lang)
    with _CACHE_LOCK:
        cached = _TRANSLATION_CACHE.get(key)
    if cached is not None:
        return cached

    lines = text.splitlines()
    out_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped == "---":
            out_lines.append(line)
        else:
            out_lines.append(translate_text(line, target_lang=target_lang, source_lang=source_lang))

    result = "\n".join(out_lines)
    with _CACHE_LOCK:
        if len(_TRANSLATION_CACHE) > 500:
            _TRANSLATION_CACHE.clear()
        _TRANSLATION_CACHE[key] = result
    return result


def translate_to_english(user_text: str, hint_lang: str = "auto") -> str:
    """
    Translate a non-English journal entry into English for accurate VADER sentiment
    scoring, CBT distortion matching, and local SLM generation.
    """
    if not user_text or not user_text.strip():
        return user_text
    # Always pass through auto-detect if hint_lang != 'en' or text contains non-ASCII script
    has_non_ascii = any(ord(ch) > 127 for ch in user_text)
    if hint_lang == "en" and not has_non_ascii:
        return user_text
    src = hint_lang if (hint_lang != "en" and has_non_ascii) else "auto"
    return translate_text(user_text, target_lang="en", source_lang=src)
