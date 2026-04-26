"""bin/detect_ai.py — Probe the system for available AI tools and API keys.

Usage (standalone):
    python bin/detect_ai.py          # pretty-prints detection results
    python bin/detect_ai.py --json   # machine-readable JSON

Returns a dict with:
    available   list of detected tool dicts (binary found OR api key set)
    unavailable list of tool IDs that were not found
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from typing import Optional


# ---------------------------------------------------------------------------
# Known tool registry
# ---------------------------------------------------------------------------
# Each entry describes one AI option.  The detection logic checks each one.
#
# Keys:
#   id          unique identifier used in models.yaml family names
#   display     human-readable label shown in TUI
#   binary      CLI binary name to look up via shutil.which (None = API-only)
#   api_key_env env-var that holds the API key (None = CLI/subscription, no key)
#   family      models.yaml family name to activate when this option is selected
#   tier1       default tier1 model label (for display)
#   tier2       default tier2 model label (for display)
# ---------------------------------------------------------------------------

KNOWN_TOOLS: list[dict] = [
    {
        "id":          "claude-cli",
        "display":     "Claude  (CLI — uses your logged-in claude account)",
        "binary":      "claude",
        "api_key_env": None,
        "family":      "claude-cli",
        "tier1":       "claude-cli",
        "tier2":       "claude-cli",
    },
    {
        "id":          "gemini-cli",
        "display":     "Gemini  (CLI — uses your logged-in gemini account)",
        "binary":      "gemini",
        "api_key_env": None,
        "family":      "gemini-cli",
        "tier1":       "gemini-cli",
        "tier2":       "gemini-cli",
    },
    {
        "id":          "claude-api",
        "display":     "Claude  (API — requires ANTHROPIC_API_KEY)",
        "binary":      None,
        "api_key_env": "ANTHROPIC_API_KEY",
        "family":      "claude-cheap",
        "tier1":       "claude-haiku",
        "tier2":       "claude-opus",
    },
    {
        "id":          "gemini-api",
        "display":     "Gemini  (API — requires GOOGLE_API_KEY)",
        "binary":      None,
        "api_key_env": "GOOGLE_API_KEY",
        "family":      "gemini",
        "tier1":       "gemini-flash",
        "tier2":       "gemini-flash",
    },
    {
        "id":          "openai-api",
        "display":     "OpenAI  (API — requires OPENAI_API_KEY)",
        "binary":      None,
        "api_key_env": "OPENAI_API_KEY",
        "family":      "openai",
        "tier1":       "gpt-4o-mini",
        "tier2":       "gpt-4o",
    },
    {
        "id":          "ollama",
        "display":     "Ollama  (local — free, private)",
        "binary":      "ollama",
        "api_key_env": None,
        "family":      "local",
        "tier1":       "llama3.1:8b",
        "tier2":       "llama3.1:8b",
    },
    {
        "id":          "mock",
        "display":     "Mock    (offline test mode — no real AI)",
        "binary":      None,
        "api_key_env": None,
        "family":      "mock",
        "tier1":       "mock",
        "tier2":       "mock",
        "always_available": True,    # always shown as an option
    },
]


# ---------------------------------------------------------------------------
# Detection helpers
# ---------------------------------------------------------------------------

def _find_binary(name: str) -> Optional[str]:
    """Return binary path or None.  On Windows checks .cmd/.ps1 wrappers too."""
    path = shutil.which(name)
    if path:
        return path
    if sys.platform == "win32":
        for ext in (".cmd", ".bat", ".ps1"):
            path = shutil.which(name + ext)
            if path:
                return path
    return None


def _get_version(binary_path: str, tool: dict) -> Optional[str]:
    """Try to get version string; return None on failure."""
    try:
        # Gemini .ps1 needs PowerShell wrapper
        low = binary_path.lower()
        if sys.platform == "win32" and low.endswith(".ps1"):
            cmd = ["powershell", "-ExecutionPolicy", "Bypass",
                   "-File", binary_path, "--version"]
        else:
            cmd = [binary_path, "--version"]

        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=5,
            encoding="utf-8",
            errors="replace",
        )
        out = (r.stdout or r.stderr or "").strip()
        # Grab first non-empty line
        for line in out.splitlines():
            line = line.strip()
            if line:
                return line[:80]
    except Exception:
        pass
    return None


def _get_ollama_models(binary_path: str) -> list[str]:
    """Run `ollama list` and return model name list."""
    try:
        r = subprocess.run(
            [binary_path, "list"],
            capture_output=True, text=True, timeout=5,
        )
        models = []
        for line in r.stdout.splitlines()[1:]:   # skip header
            parts = line.split()
            if parts:
                models.append(parts[0])
        return models
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Main detection function
# ---------------------------------------------------------------------------

def detect() -> dict:
    """Return detection manifest: {available: [...], unavailable: [...]}."""
    available   = []
    unavailable = []

    for tool in KNOWN_TOOLS:
        entry: dict = {
            "id":      tool["id"],
            "display": tool["display"],
            "family":  tool["family"],
            "tier1":   tool["tier1"],
            "tier2":   tool["tier2"],
        }

        # Always-available entries (mock)
        if tool.get("always_available"):
            available.append(entry)
            continue

        found = False

        # Check binary
        if tool["binary"]:
            path = _find_binary(tool["binary"])
            if path:
                entry["binary_path"] = path
                entry["version"]     = _get_version(path, tool)
                if tool["id"] == "ollama":
                    entry["models"] = _get_ollama_models(path)
                found = True

        # Check API key
        if tool["api_key_env"]:
            key_set = bool(os.environ.get(tool["api_key_env"]))
            entry["api_key_env"] = tool["api_key_env"]
            entry["api_key_set"] = key_set
            if key_set:
                found = True

        if found:
            available.append(entry)
        else:
            unavailable.append(tool["id"])

    return {"available": available, "unavailable": unavailable}


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    as_json = "--json" in sys.argv
    result  = detect()

    if as_json:
        print(json.dumps(result, indent=2))
        return

    print("\n  AI Tools Detected on This Machine")
    print("  " + "─" * 40)
    for entry in result["available"]:
        label = entry["display"]
        extra_parts = []
        if entry.get("version"):
            extra_parts.append(f"v{entry['version']}")
        if entry.get("binary_path"):
            extra_parts.append(entry["binary_path"])
        if entry.get("api_key_env"):
            status = "key set ✔" if entry.get("api_key_set") else "key missing ✗"
            extra_parts.append(f"{entry['api_key_env']}: {status}")
        if entry.get("models"):
            extra_parts.append(f"models: {', '.join(entry['models'][:3])}")
        extra = f"  [{',  '.join(extra_parts)}]" if extra_parts else ""
        print(f"  ✔  {label}{extra}")

    if result["unavailable"]:
        print()
        print("  Not found:", ", ".join(result["unavailable"]))
    print()


if __name__ == "__main__":
    main()
