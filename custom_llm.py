"""
MindLog Custom LLM Engine — Distilled Student Model

Architecture:
  Student Model: distilgpt2 (82M params)
  Distilled From: Google Gemini 2.5 Flash
  Weights: custom_model/saved_model/distilled_llm/model.safetensors
  Inference: Local CPU / GPU (0 external network calls)
"""
from __future__ import annotations

import os
import re
import random
from pathlib import Path
from typing import Optional

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = Path(__file__).parent
DISTILLED_MODEL_DIR = HERE / "custom_model" / "saved_model" / "distilled_llm"
FALLBACK_BASE = "distilbert/distilgpt2"

# ── Safety filter patterns (blocks medical diagnosis/prescriptions) ───────────
DISALLOWED_PATTERNS = [
    r"\bdiagnos\w*\b",
    r"\bprescrib\w*\b",
    r"\bmedication\b",
    r"\bclinical\s+depression\b",
    r"\bbipolar\b",
    r"\bschizophren\w*\b",
]

def safe_filter(text: str) -> str:
    for pat in DISALLOWED_PATTERNS:
        if re.search(pat, text, flags=re.I):
            return "I'm not a medical professional, but I'm here to listen. What's on your mind right now?"
    return text

class DistilledCustomLLM:
    """Local inference engine using the distilled student LLM trained from Gemini Flash."""

    def __init__(self):
        if DISTILLED_MODEL_DIR.exists() and (DISTILLED_MODEL_DIR / "model.safetensors").exists():
            model_path = str(DISTILLED_MODEL_DIR)
            self.model_status = "Fine-Tuned Distilled LLM (Gemini Flash Teacher)"
        else:
            model_path = FALLBACK_BASE
            self.model_status = "Base distilgpt2 (fallback)"

        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if self.device == "cuda" else torch.float32

        self.tokenizer = AutoTokenizer.from_pretrained(model_path, use_fast=True)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=dtype,
            low_cpu_mem_usage=True,
        ).to(self.device)
        self.model.eval()

        self._recent_replies: list[str] = []
        print(f"[DistilledCustomLLM] Initialized on {self.device.upper()} ({self.model_status})")

    def generate_reply(
        self,
        user_message: str,
        history: Optional[list[dict]] = None,
        max_new_tokens: int = 90,
    ) -> str:
        prompt = f"User: {user_message.strip()}\nAssistant:"
        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=256,
        ).to(self.device)

        with torch.no_grad():
            output_ids = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=0.72,
                top_p=0.88,
                top_k=40,
                repetition_penalty=1.2,
                pad_token_id=self.tokenizer.eos_token_id,
                no_repeat_ngram_size=3,
            )

        new_tokens = output_ids[:, inputs["input_ids"].shape[-1]:]
        raw_text = self.tokenizer.decode(new_tokens[0], skip_special_tokens=True).strip()

        # Isolate the first complete assistant turn
        if "User:" in raw_text:
            raw_text = raw_text.split("User:")[0].strip()

        # Cleanup & Safety
        clean_text = safe_filter(raw_text)
        if not clean_text or len(clean_text) < 15:
            clean_text = "That sounds like a lot to hold right now. When you look at what's happening today, what part feels the heaviest to you?"

        # Ensure sentence completion
        if not clean_text.endswith((".", "!", "?")):
            clean_text += "."

        return clean_text

# Singleton
_custom_llm_instance: Optional[DistilledCustomLLM] = None

def get_custom_llm() -> DistilledCustomLLM:
    global _custom_llm_instance
    if _custom_llm_instance is None:
        _custom_llm_instance = DistilledCustomLLM()
    return _custom_llm_instance
