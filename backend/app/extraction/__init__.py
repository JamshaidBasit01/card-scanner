from functools import lru_cache

from ..config import get_settings
from .base import ExtractionError, ExtractorNotConfigured
from .claude_extractor import ClaudeExtractor
from .gemini_extractor import GeminiExtractor
from .openai_extractor import OpenAIExtractor

__all__ = ["ExtractionError", "ExtractorNotConfigured", "get_extractor", "peek_extractor_name"]


@lru_cache
def get_extractor():
    """FastAPI dependency (tests override it). 'auto' picks the first provider that has a key."""
    s = get_settings()
    builders = {
        "claude": (s.anthropic_api_key, lambda: ClaudeExtractor(s.anthropic_api_key, s.claude_model, s.verify_pass)),
        "openai": (s.openai_api_key, lambda: OpenAIExtractor(s.openai_api_key, s.openai_model, s.verify_pass)),
        "gemini": (s.gemini_api_key, lambda: GeminiExtractor(s.gemini_api_key, s.gemini_model, s.verify_pass)),
    }
    mode = s.extractor.lower()
    order = list(builders) if mode == "auto" else [mode]
    for name in order:
        if name not in builders:
            raise ExtractorNotConfigured(f"Unknown EXTRACTOR '{mode}'. Use auto, claude, openai or gemini.")
        key, build = builders[name]
        if key:
            return build()
    raise ExtractorNotConfigured("No AI key is set. Add ANTHROPIC_API_KEY (or OPENAI_API_KEY / GEMINI_API_KEY) to your .env file.")


def peek_extractor_name() -> str | None:
    try:
        return get_extractor().name
    except ExtractionError:
        return None
