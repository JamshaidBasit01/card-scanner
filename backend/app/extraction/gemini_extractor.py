import base64
import json

import httpx

from .base import ExtractionError, LLMExtractor
from .schema import CARD_SCHEMA


class GeminiExtractor(LLMExtractor):
    def __init__(self, api_key: str, model: str, verify: bool = True, client: httpx.Client | None = None):
        super().__init__(verify)
        self.key, self.model = api_key, model
        self.http = client or httpx.Client(timeout=90.0)
        self.name = f"gemini:{model}"

    def _call(self, jpeg: bytes, system: str, user_text: str) -> dict:
        system = f"{system}\n\nReturn ONLY a JSON object that follows this JSON Schema:\n{json.dumps(CARD_SCHEMA)}"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [
                {"text": user_text},
                {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(jpeg).decode()}},
            ]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
        }
        try:
            r = self.http.post(url, json=body, headers={"x-goog-api-key": self.key})
            r.raise_for_status()
            return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError) as exc:
            raise ExtractionError(f"Gemini API error: {exc}") from exc
