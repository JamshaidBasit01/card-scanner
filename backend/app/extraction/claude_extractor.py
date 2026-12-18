import base64

import anthropic

from .base import ExtractionError, LLMExtractor
from .schema import CARD_SCHEMA

TOOL_NAME = "save_business_card"


class ClaudeExtractor(LLMExtractor):
    def __init__(self, api_key: str, model: str, verify: bool = True, client=None):
        super().__init__(verify)
        self.client = client or anthropic.Anthropic(api_key=api_key, timeout=90.0, max_retries=2)
        self.model = model
        self.name = f"claude:{model}"

    def _call(self, jpeg: bytes, system: str, user_text: str) -> dict:
        try:
            resp = self.client.messages.create(
                model=self.model,
                max_tokens=3000,
                system=system,
                tools=[{"name": TOOL_NAME, "description": "Store the structured data read from the business card.", "input_schema": CARD_SCHEMA}],
                tool_choice={"type": "tool", "name": TOOL_NAME},
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(jpeg).decode()}},
                        {"type": "text", "text": user_text},
                    ],
                }],
            )
        except anthropic.APIError as exc:
            raise ExtractionError(f"Claude API error: {exc}") from exc
        for block in resp.content:
            if block.type == "tool_use" and block.name == TOOL_NAME:
                return dict(block.input)
        raise ExtractionError("Claude did not return structured data.")
