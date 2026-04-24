"""Adapter base contract — every model adapter implements this."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class AdapterError(RuntimeError):
    pass


@dataclass
class ModelCall:
    """The normalized request envelope every adapter receives."""
    system: str = ""
    user: str = ""
    max_tokens: int = 2048
    temperature: float = 0.0
    response_format: str = "text"   # "text" | "json"
    metadata: dict = field(default_factory=dict)


@dataclass
class ModelResponse:
    """The normalized response envelope every adapter returns."""
    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    raw: Any = None
    finish_reason: str | None = None


class BaseAdapter:
    name = "base"

    def __init__(self, *, provider_name: str, spec: dict):
        self.provider_name = provider_name
        self.spec = spec
        self.model_id = spec["model_id"]

    # ---- public API every adapter must implement ----
    def call(self, req: ModelCall) -> ModelResponse:
        raise NotImplementedError

    # ---- shared cost helper ----
    def _cost(self, in_tokens: int, out_tokens: int) -> float:
        ci = float(self.spec.get("cost_per_1k_input", 0.0))
        co = float(self.spec.get("cost_per_1k_output", 0.0))
        return round((in_tokens / 1000.0) * ci + (out_tokens / 1000.0) * co, 6)
