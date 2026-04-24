"""Claude adapter — calls the Anthropic Messages API.

Lazy-imports the SDK so the rest of the stack still runs without it installed.
Falls back gracefully if no API key is set.
"""
from __future__ import annotations

import os

from .base import BaseAdapter, ModelCall, ModelResponse, AdapterError


class ClaudeAdapter(BaseAdapter):
    name = "claude"

    def __init__(self, *, provider_name: str, spec: dict):
        super().__init__(provider_name=provider_name, spec=spec)
        self.api_key_env = spec.get("api_key_env", "ANTHROPIC_API_KEY")

    def _client(self):
        try:
            import anthropic   # type: ignore
        except ImportError as e:
            raise AdapterError(
                "anthropic SDK not installed. `pip install anthropic` or use the mock provider."
            ) from e
        api_key = os.environ.get(self.api_key_env)
        if not api_key:
            raise AdapterError(
                f"No API key — set {self.api_key_env} or switch default_provider in models.yaml."
            )
        return anthropic.Anthropic(api_key=api_key)

    def call(self, req: ModelCall) -> ModelResponse:
        client = self._client()
        kwargs: dict = {
            "model": self.model_id,
            "max_tokens": req.max_tokens,
            "temperature": req.temperature,
            "messages": [{"role": "user", "content": req.user}],
        }
        if req.system:
            kwargs["system"] = req.system
        resp = client.messages.create(**kwargs)
        text_parts = []
        for block in getattr(resp, "content", []) or []:
            if getattr(block, "type", None) == "text":
                text_parts.append(block.text)
        text = "".join(text_parts).strip()
        usage = getattr(resp, "usage", None)
        in_tok  = getattr(usage, "input_tokens",  0) if usage else 0
        out_tok = getattr(usage, "output_tokens", 0) if usage else 0
        return ModelResponse(
            text=text,
            model=self.model_id,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=self._cost(in_tok, out_tok),
            raw=resp,
            finish_reason=getattr(resp, "stop_reason", None),
        )
