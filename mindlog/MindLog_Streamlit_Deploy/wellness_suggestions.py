"""
MindLog — Stress & Negative Emotion De-escalation & Wellness Suggestions
Suggests brief meditation, grounding exercises, fun relaxing activities,
or physical body movements when stress, fatigue, sadness, or negative feelings are detected.
"""
from __future__ import annotations

import re
import random

# Keywords indicating distress, fatigue, sadness, or high stress
NEGATIVE_EMOTION_KEYWORDS = [
    r"\bstress(ed|ful)?\b",
    r"\btired\b",
    r"\bexhaust(ed|ing)?\b",
    r"\bdrain(ed)?\b",
    r"\bsad\b",
    r"\bcrying\b",
    r"\banxious\b",
    r"\banxiety\b",
    r"\bpanic(ked)?\b",
    r"\boverwhelm(ed)?\b",
    r"\bdown\b",
    r"\bdepress(ed)?\b",
    r"\bburn(ed)?\s*out\b",
    r"\bfrustrat(ed)?\b",
    r"\bheavy\b",
    r"\bheadache\b",
    r"\bracing\b",
    r"\bcan't\s+take\s+it\b",
]

MEDITATIONS = [
    "🧘 **1-Minute Box Breathing**: Inhale slowly for 4 seconds, hold for 4 seconds, exhale smoothly for 4 seconds, and hold empty for 4. Doing this just 3 times immediately calms your nervous system.",
    "🧘 **5-4-3-2-1 Sensory Grounding**: Take a deep breath. Look around right now and name: 5 things you can see, 4 things you can touch, 3 sounds you hear, 2 things you smell, and 1 positive thought.",
    "🧘 **4-7-8 Deep Relaxation**: Breathe in silently through your nose for 4 counts, hold your breath for 7 counts, and exhale completely with a whoosh sound for 8 counts. Repeat twice.",
]

PHYSICAL_MOVEMENTS = [
    "🙆 **Shoulder & Neck De-tension**: Roll your shoulders back 5 times, gently drop your right ear toward your right shoulder for 10 seconds, then repeat on the left. Feel that tension melt away.",
    "🚶 **2-Minute Walk & Shake-out**: Stand up, shake your hands and arms vigorously like you're flicking water off your fingertips, and walk across the room. It breaks the cortisol stress freeze.",
    "🙌 **Sky Reach & Forward Fold**: Stand up, reach both hands as high as possible toward the ceiling with a big inhale, then gently let your upper body hang loose toward your toes on the exhale.",
]

FUN_ACTIVITIES = [
    "🎧 Put on your favorite upbeat or nostalgic guilty-pleasure song right now at full blast.",
    "💧 Go grab a large glass of ice-cold water and drink it slowly while stepping away from all screens for 2 minutes.",
    "🌿 Step outside or open a window, close your eyes, and take 3 deep breaths of fresh cool air.",
    "🐾 Check out a quick funny animal video or send a random funny meme to a friend you haven't talked to in a while.",
]

def check_negative_emotion(text: str) -> bool:
    """Returns True if the user text expresses stress, tiredness, sadness, or negative mood."""
    lower = text.lower()
    return any(re.search(pat, lower) for pat in NEGATIVE_EMOTION_KEYWORDS)

def get_wellness_nudge(user_text: str) -> str:
    """Generates an empathetic, actionable wellness card with meditation and physical movement suggestions."""
    if not check_negative_emotion(user_text):
        return ""

    meditation = random.choice(MEDITATIONS)
    movement = random.choice(PHYSICAL_MOVEMENTS)
    activity = random.choice(FUN_ACTIVITIES)

    nudge = f"""

---
🌿 **MindLog Quick Relief & Body Reset**:
*Hey, your body and mind are carrying a lot right now. Let's take 60 seconds to reset together:*

{meditation}

{movement}

✨ **Quick pick-me-up**: {activity}
"""
    return nudge
