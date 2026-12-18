import base64
import json

import httpx

from .base import ExtractionError, LLMExtractor
from .schema import CARD_SCHEMA


class OpenAIExtractor(LLMExtractor):
    URL = "https://api.openai.com/v1/chat/completions"

    def __init__(self, api_key: str, model: str, verify: bool = True, client: httpx.Client | None = None):
        super().__init__(verify)
        self.key, self.model = api_key, model
        self.http = client or httpx.Client(timeout=90.0)
        self.name = f"openai:{model}"

    def _call(self, jpeg: bytes, system: str, user_text: str) -> dict:
        system = f"{system}\n\nReturn ONLY a JSON object that follows this JSON Schema:\n{json.dumps(CARD_SCHEMA)}"
        body = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": [
                    {"type": "text", "text": user_text},
                    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode(), "detail": "high"}},
                ]},
            ],
        }
        try:
            r = self.http.post(self.URL, json=body, headers={"Authorization": f"Bearer {self.key}"})
            r.raise_for_status()
            return json.loads(r.json()["choices"][0]["message"]["content"])
        except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError) as exc:
            raise ExtractionError(f"OpenAI API error: {exc}") from exc
