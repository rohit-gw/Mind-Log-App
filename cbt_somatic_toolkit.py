"""
MindLog — Interactive Somatic & CBT Toolkit Module
100% offline, rule-based cognitive distortion detection, Socratic reframing prompts,
guided parasympathetic breathing protocols, and 5-4-3-2-1 sensory grounding.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List


@dataclass
class CognitiveDistortion:
    name: str
    matched_phrase: str
    explanation: str
    reframe_question: str
    balanced_starter: str


_DISTORTION_RULES: list[dict] = [
    {
        "name": "Catastrophizing",
        "patterns": [
            r"\bworst\s+(?:case|possible|thing)\b",
            r"\beverything\s+is\s+(?:ruined|falling\s+apart|over)\b",
            r"\btotal\s+disaster\b",
            r"\bend\s+of\s+the\s+world\b",
            r"\bnever\s+recover\b",
            r"\bcompletely\s+ruined\b",
        ],
        "explanation": "Jumping straight to the worst imaginable outcome when feeling overwhelmed.",
        "reframe_question": "What is a more realistic, middle-ground outcome—and how would I handle it if things went imperfectly?",
        "balanced_starter": "Even if this feels really stressful right now, one setback doesn't mean everything is ruined...",
    },
    {
        "name": "All-or-Nothing Thinking",
        "patterns": [
            r"\bi\s+(?:always|never)\s+\w+",
            r"\bnothing\s+(?:ever\s+)?works\b",
            r"\beveryone\s+(?:always|hates)\b",
            r"\bcomplete\s+failure\b",
            r"\btotal\s+failure\b",
            r"\b100%\s+wrong\b",
        ],
        "explanation": "Viewing situations in strict black-and-white absolutes ('always', 'never', 'total failure').",
        "reframe_question": "Are there gray areas or small exceptions where things went okay, even partially?",
        "balanced_starter": "This part was genuinely hard, though it doesn't erase the times I've handled things well...",
    },
    {
        "name": "Mind Reading",
        "patterns": [
            r"\bthey\s+(?:must\s+)?think\s+i(?:'m|\s+am)\b",
            r"\beveryone\s+thinks\s+i\b",
            r"\bjudging\s+me\b",
            r"\blaughing\s+at\s+me\b",
            r"\bpeople\s+(?:probably\s+)?hate\s+me\b",
        ],
        "explanation": "Assuming you know what others are silently thinking about you without direct evidence.",
        "reframe_question": "What concrete proof do I have for what they're thinking—could they just be preoccupied with their own day?",
        "balanced_starter": "I can't actually read their minds; they might simply be stressed or focused on something else...",
    },
    {
        "name": "Should / Must Pressure",
        "patterns": [
            r"\bi\s+should\s+(?:have|always|never|be\s+able\s+to)\b",
            r"\bi\s+must\s+be\s+perfect\b",
            r"\bsupposed\s+to\s+have\s+it\s+all\s+figured\s+out\b",
            r"\bi\s+have\s+to\s+please\s+everyone\b",
        ],
        "explanation": "Holding yourself to rigid internal rules ('should', 'must') that fuel unnecessary guilt.",
        "reframe_question": "If a close friend were in my exact shoes, would I hold them to this same strict standard?",
        "balanced_starter": "It's okay that I'm still figuring this out; I'm allowed to learn at a human pace...",
    },
    {
        "name": "Fortune Telling",
        "patterns": [
            r"\bi(?:'m|\s+am)\s+going\s+to\s+fail\b",
            r"\bwill\s+never\s+get\s+better\b",
            r"\bwon'?t\s+work\s+out\b",
            r"\bbound\s+to\s+fail\b",
            r"\bnothing\s+will\s+change\b",
        ],
        "explanation": "Predicting the future negatively as if an uncertain outcome is already guaranteed.",
        "reframe_question": "What is one neutral or positive possibility that could still happen if I take one small step?",
        "balanced_starter": "I don't actually know how this will turn out yet; I can only control my next small step...",
    },
    {
        "name": "Personalization & Self-Blame",
        "patterns": [
            r"\ball\s+my\s+fault\b",
            r"\bi(?:'m|\s+am)\s+the\s+problem\b",
            r"\bnot\s+good\s+enough\b",
            r"\bi(?:'m|\s+am)\s+worthless\b",
            r"\blet\s+everyone\s+down\b",
        ],
        "explanation": "Taking full personal blame for complex situations involving outside factors.",
        "reframe_question": "What external factors or circumstances outside my control also played a role here?",
        "balanced_starter": "I can take responsibility for my part without blaming myself for things outside my control...",
    },
]


BREATHING_PROTOCOLS: dict[str, dict] = {
    "box": {
        "title": "Box Breathing (4-4-4-4)",
        "subtitle": "Balances autonomic arousal and steadies racing thoughts.",
        "cycles": 4,
        "phases": [
            {"label": "Inhale Slowly", "seconds": 4, "color": "#00C9B1", "scale": 1.35},
            {"label": "Hold Gently", "seconds": 4, "color": "#9B5DE5", "scale": 1.35},
            {"label": "Exhale Smoothly", "seconds": 4, "color": "#FFD600", "scale": 0.78},
            {"label": "Hold Empty", "seconds": 4, "color": "#CCD6E0", "scale": 0.78},
        ],
    },
    "478": {
        "title": "4-7-8 Deep Calm",
        "subtitle": "Triggers vagal relaxation—ideal for anxiety or bedtime wind-down.",
        "cycles": 3,
        "phases": [
            {"label": "Inhale Through Nose", "seconds": 4, "color": "#00C9B1", "scale": 1.35},
            {"label": "Hold Breath", "seconds": 7, "color": "#9B5DE5", "scale": 1.35},
            {"label": "Slow Whoosh Exhale", "seconds": 8, "color": "#FFD600", "scale": 0.76},
        ],
    },
    "sigh": {
        "title": "Physiological Sigh",
        "subtitle": "Fastest real-time stress reset: double inhale + long exhale.",
        "cycles": 5,
        "phases": [
            {"label": "Deep Inhale", "seconds": 3, "color": "#00C9B1", "scale": 1.25},
            {"label": "Top-Off Sip Inhale", "seconds": 1, "color": "#7BC67E", "scale": 1.42},
            {"label": "Long Slow Exhale", "seconds": 6, "color": "#FFD600", "scale": 0.75},
        ],
    },
}


GROUNDING_STEPS: list[tuple[str, str, str]] = [
    ("5", "👀 5 Things You Can See", "Look around slowly and name 5 details (a color, shadow, texture, or object)."),
    ("4", "✋ 4 Things You Can Touch", "Notice 4 physical sensations (your feet on the floor, cool desk, fabric)."),
    ("3", "👂 3 Sounds You Can Hear", "Listen past your thoughts for 3 subtle background or nearby sounds."),
    ("2", "🌿 2 Things You Can Smell", "Take a slow breath—notice 2 scents (air, coffee, soap, or fresh breeze)."),
    ("1", "💙 1 Kind Anchor Thought", "Name 1 small thing you appreciate about getting through today so far."),
]


def detect_cognitive_distortions(text: str) -> List[CognitiveDistortion]:
    """Scan user text for common CBT thought patterns without any network calls."""
    if not text or not text.strip():
        return []

    lower = text.lower()
    detected: list[CognitiveDistortion] = []

    for rule in _DISTORTION_RULES:
        for pat in rule["patterns"]:
            m = re.search(pat, lower)
            if m:
                detected.append(
                    CognitiveDistortion(
                        name=rule["name"],
                        matched_phrase=m.group(0),
                        explanation=rule["explanation"],
                        reframe_question=rule["reframe_question"],
                        balanced_starter=rule["balanced_starter"],
                    )
                )
                break
    return detected
