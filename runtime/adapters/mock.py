"""Mock adapter — deterministic, offline, free.

Used in tests and when no API key is set so the entire stack runs end-to-end
without spending a cent. For JSON requests, returns canned, schema-conforming
responses keyed off recognizable skill markers in the system prompt.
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
            text = self._canned_json(req.system, req.user, digest)
        else:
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

    @staticmethod
    def _canned_json(system: str, user: str, digest: str) -> str:
        s = (system or "").lower()
        if "must_haves" in s and "hard_skills" in s and "low_confidence" in s:
            return json.dumps({
                "hard_skills": ["active directory", "entra id", "powershell", "intune", "jamf"],
                "soft_skills": ["communication", "ownership"],
                "must_haves": ["5+ years identity engineering", "azure ad / entra id"],
                "nice_to_haves": ["scim", "saml", "scripting"],
                "seniority_signals": ["senior", "lead"],
                "domain_keywords": ["identity", "iam", "sso", "mfa"],
                "certifications": [],
                "tools": ["okta", "intune", "jamf", "powershell"],
                "low_confidence": False,
                "notes": "mock-" + digest + ": canned jd-keywords response",
            })
        if "verdict" in s and "match_score" in s and "bridge_strategy" in s:
            return json.dumps({
                "verdict": "Green",
                "match_score": 82,
                "strengths": ["azure ad / entra id", "powershell"],
                "gaps": [],
                "bridge_strategy": "Lead with identity/SSO experience.",
                "confidence": "high",
                "rationale": "mock-" + digest + ": canned skills-check Green verdict",
                "hard_pass_triggers": [],
            })
        return json.dumps({
            "ok": True,
            "echo_chars": len(user),
            "digest": digest,
            "note": "mock-adapter response",
        })
