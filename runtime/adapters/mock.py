"""Mock adapter — deterministic, offline, free.

Used in tests and when no API key is set so the entire stack runs end-to-end
without spending a cent. Returns canned responses keyed off the user prompt.
"""
from __future__ import annotations

import hashlib
import json
import re

from .base import BaseAdapter, ModelCall, ModelResponse


class MockAdapter(BaseAdapter):
    name = "mock"

    def call(self, req: ModelCall) -> ModelResponse:
        digest = hashlib.sha256((req.system + "|" + req.user).encode("utf-8")).hexdigest()[:8]
        if req.response_format == "json":
            text = json.dumps({
                "ok": True,
                "echo_chars": len(req.user),
                "digest": digest,
                "note": "mock-adapter response",
            })
        else:
            # Heuristic: if user asked for keywords, give a small list.
            if re.search(r"keyword", req.user, re.I):
                text = "active directory, entra id, powershell, intune, jamf"
            else:
                text = f"[mock-{digest}] " + req.user[:200]
        in_tok = max(1, len(req.user) // 4)
        out_tok = max(1, len(text) // 4)
        return ModelResponse(
            text=text,
            model=self.model_id,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=self._cost(in_tok, out_tok),
            raw={"mock": True, "digest": digest},
            finish_reason="stop",
        )
