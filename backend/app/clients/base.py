"""
app/clients/base.py - Abstract base class for all model-calling clients.

Defines the common interface that every LLM/ML client must implement.
Using an abstraction layer ensures that swapping out the underlying model
provider (e.g., replacing Ollama with another service) requires only a new
implementation of this class, with no changes to the nodes themselves.
"""
from abc import ABC, abstractmethod
from typing import Any, Optional


class BaseModelClient(ABC):
    """
    Abstract base client for sending prompts to a generative model.

    All concrete clients (e.g., OllamaClient) must subclass this and
    implement the `generate` method.
    """

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
        **kwargs: Any,
    ) -> str:
        """
        Send a prompt to the model and return the generated text.

        Args:
            prompt:        The user-facing prompt or instruction.
            system_prompt: Optional system-level instruction prepended to the conversation.
            temperature:   Sampling temperature (lower = more deterministic).
            max_tokens:    Maximum number of tokens to generate.
            **kwargs:      Additional provider-specific parameters.

        Returns:
            The raw text response from the model.

        Raises:
            RuntimeError: If the model call fails.
        """

    @abstractmethod
    def is_available(self) -> bool:
        """
        Check whether the underlying model service is reachable.

        Returns:
            True if the service responds to a health/ping check, False otherwise.
        """

    def safe_generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        fallback: str = "[Model unavailable. Please try again later.]",
        **kwargs: Any,
    ) -> str:
        """
        Wrapper around `generate` that catches exceptions and returns a
        fallback string instead of propagating the error.

        Args:
            prompt:        The user-facing prompt.
            system_prompt: Optional system instruction.
            fallback:      String returned when `generate` raises an exception.
            **kwargs:      Forwarded to `generate`.

        Returns:
            Generated text or the fallback string.
        """
        try:
            return self.generate(prompt, system_prompt=system_prompt, **kwargs)
        except Exception as exc:  # noqa: BLE001
            return f"{fallback} (Error: {exc})"
