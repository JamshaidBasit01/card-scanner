import json
import logging

from .prompts import FIRST, SYSTEM, VERIFY

log = logging.getLogger("extraction")


class ExtractionError(Exception):
    """The card could not be read."""


class ExtractorNotConfigured(ExtractionError):
    """No AI provider key is configured."""


class LLMExtractor:
    """Shared two-pass logic: read the card, then (optionally) re-check the draft against the image."""

    name = "llm"

    def __init__(self, verify: bool = True):
        self.verify = verify

    def _call(self, jpeg: bytes, system: str, user_text: str) -> dict:  # implemented per provider
        raise NotImplementedError

    def extract(self, image_bytes: bytes, media_type: str = "image/jpeg") -> dict:
        draft = self._call(image_bytes, SYSTEM, FIRST)
        if not self.verify:
            return draft
        try:
            fixed = self._call(image_bytes, SYSTEM, VERIFY.format(draft=json.dumps(draft, ensure_ascii=False)))
            if isinstance(fixed, dict) and "raw_text" in fixed:
                return fixed
        except ExtractionError as exc:  # keep the first result if the second call fails
            log.warning("verify pass failed, using draft: %s", exc)
        return draft
