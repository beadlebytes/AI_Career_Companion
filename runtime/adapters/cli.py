"""runtime/adapters/cli.py — CLI subprocess adapter for Claude and Gemini.

Shells out to `claude -p <prompt>` or `gemini -p <prompt>` instead of using
an API key.  Works with any Pro/Max subscription that has the CLI installed.

Supports:
  - claude.exe   (Claude Code CLI — Anthropic)
  - gemini.ps1 / gemini.cmd  (Google Gemini CLI via npm — Windows)
  - gemini       (Gemini CLI — Linux/macOS)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from typing import Optional

from .base import BaseAdapter, AdapterError, ModelCall, ModelResponse


# ---------------------------------------------------------------------------
# Binary resolution helpers
# ---------------------------------------------------------------------------

def _find_binary(name: str) -> Optional[str]:
    """Return the full path to a CLI binary, or None if not found.

    On Windows, npm packages create three wrappers (.cmd, .ps1, no-ext).
    We prefer .cmd because Python subprocess can execute it without PowerShell.
    """
    # Direct hit (includes .cmd/.exe on Windows if PATHEXT is set correctly)
    path = shutil.which(name)
    if path:
        return path

    if sys.platform == "win32":
        # npm creates a .cmd wrapper alongside the .ps1 — prefer it
        for ext in (".cmd", ".bat", ".ps1"):
            path = shutil.which(name + ext)
            if path:
                return path

    return None


def _build_cmd(binary_path: str, prompt: str) -> list[str]:
    """Build the subprocess command list, handling Windows .ps1 wrappers."""
    low = binary_path.lower()
    if low.endswith(".ps1"):
        # PowerShell: invoke the .ps1 file directly
        return [
            "powershell",
            "-ExecutionPolicy", "Bypass",
            "-File", binary_path,
            "-p", prompt,
        ]
    # .exe / .cmd / no-extension binary — direct invocation
    return [binary_path, "-p", prompt]


# ---------------------------------------------------------------------------
# JSON extraction
# ---------------------------------------------------------------------------

def _extract_json(text: str) -> str:
    """Best-effort extraction of a JSON object from model output.

    Handles:
      - Plain JSON: { ... }
      - Fenced JSON: ```json\\n{ ... }\\n```
      - JSON with leading explanation text
    """
    text = text.strip()

    # 1. Try direct parse
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        pass

    # 2. Strip markdown fences  ```json ... ``` or ``` ... ```
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        candidate = fenced.group(1).strip()
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            pass

    # 3. Find first { ... last } in the whole string
    start = text.find("{")
    end   = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            pass

    # 4. Give up — return raw text; caller will get a JSON parse error upstream
    return text


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------

_JSON_SUFFIX = textwrap.dedent("""
    ---
    IMPORTANT: Your response MUST be a single valid JSON object.
    Do NOT include markdown code fences (```), explanation text, or anything
    outside the JSON object itself.  Start your response with { and end with }.
""").strip()


def _build_prompt(req: ModelCall) -> str:
    """Combine system + user into a single prompt string for CLI invocation."""
    parts: list[str] = []

    if req.system:
        parts.append(req.system.strip())
        parts.append("")            # blank line separator

    parts.append(req.user.strip())

    # Append JSON reminder when the skill expects JSON output
    if req.response_format == "json":
        parts.append("")
        parts.append(_JSON_SUFFIX)

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# CLI Adapter
# ---------------------------------------------------------------------------

class CLIAdapter(BaseAdapter):
    """Adapter that invokes a local AI CLI binary instead of an API."""

    name = "cli"

    # provider spec keys
    # binary_name: str  — e.g. "claude" or "gemini"
    # model_id:    str  — display only (e.g. "claude-sonnet-4-6")
    # timeout:     int  — subprocess timeout in seconds (default 120)

    def __init__(self, *, provider_name: str, spec: dict):
        super().__init__(provider_name=provider_name, spec=spec)
        self.binary_name: str = spec.get("binary_name", "claude")
        self.timeout: int     = int(spec.get("timeout", 120))
        self._binary_path: Optional[str] = None   # lazy-resolved

    def _resolve(self) -> str:
        """Lazily resolve and cache the binary path."""
        if self._binary_path:
            return self._binary_path
        path = _find_binary(self.binary_name)
        if not path:
            raise AdapterError(
                f"CLI binary '{self.binary_name}' not found in PATH. "
                f"Install the CLI or switch to an API provider in Settings."
            )
        self._binary_path = path
        return path

    def call(self, req: ModelCall) -> ModelResponse:
        binary_path = self._resolve()
        full_prompt = _build_prompt(req)
        cmd          = _build_cmd(binary_path, full_prompt)

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout,
            )
        except subprocess.TimeoutExpired:
            raise AdapterError(
                f"CLI '{self.binary_name}' timed out after {self.timeout}s. "
                "Try again or increase the timeout in models.yaml."
            )
        except FileNotFoundError as e:
            raise AdapterError(
                f"Could not launch '{self.binary_name}': {e}. "
                "Ensure the CLI is installed and on PATH."
            ) from e

        if result.returncode != 0:
            stderr = (result.stderr or "").strip()[:500]
            raise AdapterError(
                f"CLI '{self.binary_name}' exited {result.returncode}. "
                f"stderr: {stderr}"
            )

        raw_text = result.stdout.strip()
        if not raw_text:
            raise AdapterError(
                f"CLI '{self.binary_name}' returned empty output."
            )

        # Extract JSON if that's what the skill expects
        text = _extract_json(raw_text) if req.response_format == "json" else raw_text

        # Rough token estimates (CLI doesn't report usage)
        in_tokens  = len(full_prompt.split())
        out_tokens = len(text.split())

        return ModelResponse(
            text=text,
            model=self.model_id,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            cost_usd=0.0,       # CLI usage is subscription-billed, not per-token
            raw=result,
            finish_reason="stop",
        )
