"""
Abstract base class shared by all agents.
Handles LLM client setup with automatic mock fallback when no API key is set.
"""
from __future__ import annotations
import os
import logging
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")


class BaseAgent:
    """Provides LLM access with rule-based fallback if no GROQ_API_KEY is set."""

    def __init__(self) -> None:
        self.logger       = logging.getLogger(self.__class__.__name__)
        api_key           = os.getenv("GROQ_API_KEY", "")
        self.llm_enabled  = bool(api_key and api_key != "your_groq_key_here")

        if self.llm_enabled:
            from groq import Groq
            self.client = Groq(api_key=api_key)
            self.logger.info("LLM enabled (Groq)")
        else:
            self.logger.info("LLM disabled — running in rule-based mock mode")

    # ── Public helpers ────────────────────────────────────────────────

    def call_llm(
        self,
        system_prompt: str,
        user_prompt:   str,
        model:         str = "llama-3.3-70b-versatile",
        temperature:   float = 0.7,
    ) -> str:
        """
        Call the Groq chat completion API.
        Falls back to `mock_response()` if LLM is not enabled.
        """
        if not self.llm_enabled:
            return self.mock_response(user_prompt)

        response = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt},
            ],
            temperature=temperature,
        )
        return response.choices[0].message.content.strip()

    def mock_response(self, prompt: str) -> str:
        """Override in subclasses to provide rule-based fallback output."""
        raise NotImplementedError(f"{self.__class__.__name__} must implement mock_response()")
