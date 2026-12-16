"""Pluggable LLM backends for standalone CLI execution (Gemini, OpenAI, Anthropic, Ollama)."""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


class LLMBackend(ABC):
    @abstractmethod
    async def generate_json(self, system_prompt: str, user_payload: Any, schema: dict[str, Any]) -> dict[str, Any]:
        """Run structured JSON generation against the configured provider."""


class GeminiBackend(LLMBackend):
    def __init__(self, api_key: str | None = None, model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
        self.model = model
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY / GOOGLE_API_KEY is not set.")

    @retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1.5, min=2, max=25))
    async def generate_json(self, system_prompt: str, user_payload: Any, schema: dict[str, Any]) -> dict[str, Any]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        body = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": json.dumps(user_payload, ensure_ascii=False)}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
                "temperature": 0.7,
            },
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(url, json=body)
            resp.raise_for_status()
            data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)


class OpenAICompatBackend(LLMBackend):
    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gpt-4.1-mini",
        base_url: str = "https://api.openai.com/v1",
    ) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or "ollama"
        self.model = model
        self.base_url = base_url.rstrip("/")

    @retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1.5, min=2, max=25))
    async def generate_json(self, system_prompt: str, user_payload: Any, schema: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        body = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": f"{system_prompt}\n\nReturn strictly valid JSON matching this schema:\n{json.dumps(schema)}"},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
            "temperature": 0.7,
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
        text = data["choices"][0]["message"]["content"]
        return json.loads(text)


def create_backend(name: str = "auto", model: str | None = None) -> LLMBackend:
    if name == "auto":
        if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
            name = "gemini"
        elif os.getenv("OPENAI_API_KEY"):
            name = "openai"
        elif os.getenv("OLLAMA_HOST"):
            name = "ollama"
        else:
            raise RuntimeError(
                "No API key detected (GEMINI_API_KEY, OPENAI_API_KEY, or OLLAMA_HOST). "
                "Use the Antigravity workflow bridge (--backend workflow) or export an API key."
            )
    if name == "gemini":
        return GeminiBackend(model=model or "gemini-2.5-flash")
    if name == "openai":
        return OpenAICompatBackend(model=model or "gpt-4.1-mini")
    if name == "ollama":
        host = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        return OpenAICompatBackend(api_key="ollama", model=model or "qwen2.5:14b", base_url=f"{host}/v1")
    raise ValueError(f"Unsupported backend: {name}")
