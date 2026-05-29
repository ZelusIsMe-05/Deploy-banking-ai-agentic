"""
app/nodes/language_node.py - Language Detection and Translation Node.

Pipeline role:
  BEFORE intent detection:
    1. Detect the language of the customer message.
    2. If not English, translate it to English so that all downstream nodes
       (Intent, Priority, Policy, Draft) work correctly.

  AFTER response drafting:
    3. Translate the final reply / clarification question / escalation reason
       back to the customer's original language.

Detection:  langdetect (lightweight, offline, ~2 MB)
Translation: Ollama LLM (already in the stack — no new API required)

Fallback behaviour:
  - If langdetect is not installed or detection fails → assume English.
  - If Ollama is unavailable → skip translation (process in original language).
    Intent accuracy may be lower for non-English input but the pipeline
    will still run without crashing.
"""
from __future__ import annotations

from typing import Optional

from app.clients.ollama_client import OllamaClient
from app.core.schemas import LanguageResult


# ---------------------------------------------------------------------------
# ISO 639-1 → human-readable name mapping used in Ollama translation prompts
# ---------------------------------------------------------------------------
LANGUAGE_NAMES: dict[str, str] = {
    "af": "Afrikaans", "ar": "Arabic", "bg": "Bulgarian", "bn": "Bengali",
    "ca": "Catalan", "cs": "Czech", "cy": "Welsh", "da": "Danish",
    "de": "German", "el": "Greek", "en": "English", "es": "Spanish",
    "et": "Estonian", "fa": "Persian", "fi": "Finnish", "fr": "French",
    "ga": "Irish", "gl": "Galician", "gu": "Gujarati", "he": "Hebrew",
    "hi": "Hindi", "hr": "Croatian", "hu": "Hungarian", "hy": "Armenian",
    "id": "Indonesian", "is": "Icelandic", "it": "Italian", "ja": "Japanese",
    "ka": "Georgian", "ko": "Korean", "lt": "Lithuanian", "lv": "Latvian",
    "mk": "Macedonian", "ml": "Malayalam", "mr": "Marathi", "ms": "Malay",
    "mt": "Maltese", "nl": "Dutch", "no": "Norwegian", "pl": "Polish",
    "pt": "Portuguese", "ro": "Romanian", "ru": "Russian", "sk": "Slovak",
    "sl": "Slovenian", "sq": "Albanian", "sr": "Serbian", "sv": "Swedish",
    "sw": "Swahili", "ta": "Tamil", "te": "Telugu", "th": "Thai",
    "tl": "Filipino", "tr": "Turkish", "uk": "Ukrainian", "ur": "Urdu",
    "vi": "Vietnamese", "zh-cn": "Chinese (Simplified)",
    "zh-tw": "Chinese (Traditional)", "zh": "Chinese",
}


class LanguageNode:
    """
    Detect the language of the input and translate it to/from English.

    Usage in orchestrator:
        lang = self.language_node.detect_and_translate(request.message)
        english_text = lang.english_message  # use this for all downstream nodes

        # After drafting, translate outputs back:
        localized_reply = self.language_node.translate_to_original(
            text=english_reply,
            language_result=lang,
        )
    """

    def __init__(self, ollama_client: OllamaClient | None = None) -> None:
        self._client = ollama_client or OllamaClient()

    
    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _detect_language(self, text: str) -> str:
        """
        Use langdetect to identify the language.
        Falls back to "en" if the library is not installed or detection fails.
        """

        try:
            from langdetect import detect
            code: str = detect(text)
            return code.lower()
        except Exception:  # noqa: BLE001
            return "en"  # safe fallback — process as English

    def _translate_to_english(self, text: str, source_language: str) -> str:
        """Ask Ollama to translate *text* from *source_language* to English."""

        if not self._client.is_available():
            # Ollama not reachable — return original and let downstream handle it
            return text

        prompt = (
            f"Translate the following {source_language} text to English.\n"
            "Output ONLY the translated text. Do not add explanations, "
            "notes, or quotation marks.\n\n"
            f"Text:\n{text}"
        )

        translated = self._client.safe_generate(
            prompt=prompt,
            system_prompt=(
                "You are a professional translator. "
                "Translate accurately and output only the translated text."
            ),
            temperature=0.1,
            max_tokens=256,
            fallback=text,  # return original if Ollama fails
        )
        
        # If Ollama returned the fallback sentinel or empty string, use original
        return translated.strip() or text

    def _translate_from_english(self, text: str, target_language_name: str) -> str:
        """Ask Ollama to translate English *text* to *target_language_name*."""

        if not self._client.is_available():
            return text

        prompt = (
            f"Translate the following English text to {target_language_name}.\n"
            "Output ONLY the translated text. Do not add explanations, "
            "notes, or quotation marks.\n\n"
            f"Text:\n{text}"
        )
        translated = self._client.safe_generate(
            prompt=prompt,
            system_prompt=(
                "You are a professional translator. "
                "Translate accurately and output only the translated text."
            ),
            temperature=0.1,
            max_tokens=512,
            fallback=text,
        )
        return translated.strip() or text

    # ------------------------------------------------------------------
    # Step 1: Detect language + translate input to English
    # ------------------------------------------------------------------

    def detect_and_translate(self, message: str) -> LanguageResult:
        """
        Detect the language of *message* and translate it to English if needed.

        Returns a LanguageResult with:
          - detected_language      : ISO code, e.g. "vi"
          - detected_language_name : human-readable, e.g. "Vietnamese"
          - is_english             : True when no translation is needed
          - english_message        : English text to pass to downstream nodes
          - original_message       : the unmodified input
        """
        lang_code = self._detect_language(message)
        lang_name = LANGUAGE_NAMES.get(lang_code, lang_code.capitalize())
        is_english = lang_code == "en"

        if is_english:
            english_message = message
        else:
            english_message = self._translate_to_english(message, lang_name)

        return LanguageResult(
            detected_language=lang_code,
            detected_language_name=lang_name,
            is_english=is_english,
            original_message=message,
            english_message=english_message,
        )

    # ------------------------------------------------------------------
    # Step 2: Translate output back to the original language
    # ------------------------------------------------------------------

    def translate_to_original(
        self,
        text: str,
        language_result: LanguageResult,
    ) -> str:
        """
        Translate *text* (English) back to the customer's original language.

        Returns the original *text* unchanged if:
          - The original language was English.
          - Ollama is unavailable.
          - The translation call fails.
        """
        if language_result.is_english or not text:
            return text

        return self._translate_from_english(
            text=text,
            target_language_name=language_result.detected_language_name,
        )