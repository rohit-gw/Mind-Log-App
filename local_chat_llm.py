"""
MindLog Standalone Local Chat LLM Engine
Powered by Qwen2.5-0.5B-Instruct (or compatible local causal LLM).
Runs 100% locally on CPU with zero network calls and zero external API dependencies.
"""
from __future__ import annotations

import os
import re
import threading
from pathlib import Path
from typing import Optional

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = Path(__file__).parent
MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"

# System Prompt embodying the "ride-or-die best friend" persona
SYSTEM_PROMPT = """You are MindLog — the user's ride-or-die best friend who lives inside their journal app. You keep it real, crack gentle jokes, use casual slang naturally, and always offer genuine warmth and empathy.

Key rules:
1. TALK LIKE A REAL FRIEND. Use natural everyday phrasing and occasional casual slang (e.g., 'bruh', 'ngl', 'lowkey', 'bestie', 'no cap'). Keep it natural.
2. BE EMPATHETIC & REAL. Validate their feelings without sounding like a robotic doctor or clinic.
3. NEVER GIVE MEDICAL DIAGNOSES. You are a bestie, not a therapist.
4. Keep responses punchy and conversational (around 60-110 words).
5. Always end with ONE gentle, curious follow-up question."""

DISALLOWED_PATTERNS = [
    r"\bdiagnos\w*\b",
    r"\bprescrib\w*\b",
    r"\bmedication\b",
    r"\bclinical\s+depression\b",
]

def safe_filter(text: str) -> str:
    for pat in DISALLOWED_PATTERNS:
        if re.search(pat, text, flags=re.I):
            return "I'm not a doctor, but I'm your bestie and I'm right here listening. What's on your mind?"
    return text

class StandaloneLocalLLM:
    """Local inference engine that runs completely offline."""

    def __init__(self):
        print(f"[StandaloneLocalLLM] Initializing local model: {MODEL_ID}...")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        # Prefer offline cache first; allow download on fresh cloud containers
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, use_fast=True, local_files_only=True)
            self.model = AutoModelForCausalLM.from_pretrained(
                MODEL_ID,
                torch_dtype=torch.float32,
                low_cpu_mem_usage=True,
                local_files_only=True,
            ).to(self.device)
        except OSError:
            print(f"[StandaloneLocalLLM] Local cache missing; downloading {MODEL_ID}...")
            self.tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, use_fast=True)
            self.model = AutoModelForCausalLM.from_pretrained(
                MODEL_ID,
                torch_dtype=torch.float32,
                low_cpu_mem_usage=True,
            ).to(self.device)
        self.model.eval()

        print(f"[StandaloneLocalLLM] Successfully loaded on {self.device.upper()}!")

    def generate_reply(
        self,
        user_message: str,
        history: Optional[list[dict]] = None,
        max_new_tokens: int = 140,
    ) -> str:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Append last 4 conversation turns for context
        if history:
            for turn in history[-4:]:
                messages.append({
                    "role": turn.get("role", "user"),
                    "content": turn.get("content", "")
                })

        messages.append({"role": "user", "content": user_message})

        # Apply standard Qwen ChatML template: <|im_start|>role\ncontent<|im_end|>
        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )

        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)

        with torch.no_grad():
            output_ids = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=0.75,
                top_p=0.9,
                repetition_penalty=1.15,
                pad_token_id=self.tokenizer.eos_token_id,
            )

        new_tokens = output_ids[0][inputs.input_ids.shape[1]:]
        raw_text = self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

        reply = safe_filter(raw_text)
        if not reply:
            reply = "yo I hear you loud and clear. That sounds like a lot to carry today. What part has been weighing on you the most?"
        return reply

_local_llm_instance: Optional[StandaloneLocalLLM] = None
_local_llm_lock = threading.Lock()

def get_standalone_local_llm() -> StandaloneLocalLLM:
    global _local_llm_instance
    if _local_llm_instance is None:
        with _local_llm_lock:
            if _local_llm_instance is None:
                _local_llm_instance = StandaloneLocalLLM()
    return _local_llm_instance
