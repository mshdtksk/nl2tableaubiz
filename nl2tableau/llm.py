"""Provider-agnostic LLM seam.

Only step [1] (NL -> VizSpec) uses this. Swap providers by changing config;
nothing else in the pipeline imports an SDK directly.
"""
from __future__ import annotations

import json
from typing import Any


class LLM:
    def __init__(self, provider: str, model: str, api_key: str):
        self.provider = provider
        self.model = model
        self._api_key = api_key
        self._client = self._make_client()

    def _make_client(self):
        if self.provider == "anthropic":
            import anthropic
            return anthropic.Anthropic(api_key=self._api_key)
        if self.provider == "openai":
            import openai
            return openai.OpenAI(api_key=self._api_key)
        raise ValueError(f"Unsupported provider: {self.provider}")

    def json(self, system: str, user: str, max_tokens: int = 1500) -> dict[str, Any]:
        """Return the model's reply parsed as a single JSON object."""
        if self.provider == "anthropic":
            msg = self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            text = msg.content[0].text
        else:  # openai
            resp = self._client.chat.completions.create(
                model=self.model,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            text = resp.choices[0].message.content
        return json.loads(_strip_fence(text))


def _strip_fence(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t
        t = t.rsplit("```", 1)[0]
    return t.strip()
