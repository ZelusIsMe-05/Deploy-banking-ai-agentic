"""
app/clients/ollama_client.py - Ollama API client.

Talks to Ollama's HTTP API (local or tunnelled via Pinggy) and returns
plain generated text. The is_available() check verifies both that the
server is reachable AND that the configured model is loaded.
"""
from __future__ import annotations

from typing import Any, Optional

import requests

from app.clients.base import BaseModelClient
from app.core.settings import settings


class OllamaClient(BaseModelClient):
    """Small wrapper around Ollama's local or tunneled HTTP API."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: int | None = None,
    ) -> None:
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        self.timeout = timeout or settings.OLLAMA_TIMEOUT

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
        **kwargs: Any,
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

        if kwargs:
            payload.update(kwargs)

        response = requests.post(
            f"{self.base_url}/api/chat",
            json=payload,
            timeout=self.timeout,
        )
        
        response.raise_for_status()
        data = response.json()
        return str(data.get("message", {}).get("content", "")).strip()

    def is_available(self) -> bool:
        """
        Return True only when:
          1. The Ollama server responds to GET /api/tags (server is up), AND
          2. The configured model (self.model) is listed in the loaded models.

        This prevents the draft node from attempting a generate call when the
        model has not been pulled yet (which would result in a 404 error).
        """

        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if not response.ok:
                return False

            data = response.json()
            loaded_models: list[dict] = data.get("models", [])

            # Normalise both names: remove colons, dashes for flexible matching
            # e.g. "gpt-oss-20b" and "gpt-oss:20b" both → "gptoss20b"
            def _norm(name: str) -> str:
                return name.split(":")[0].lower().replace("-", "").replace("_", "")

            configured_norm = _norm(self.model)
            for m in loaded_models:
                loaded_norm = _norm(m.get("name", ""))
                if configured_norm == loaded_norm or configured_norm in loaded_norm:
                    return True

            # Model not found in the loaded list
            return False

        except requests.RequestException:
            return False
