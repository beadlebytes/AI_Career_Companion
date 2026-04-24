"""Shared helpers for bin/ scripts.

Every script obeys the same I/O contract (blueprint §10):
  * stdin (optional): JSON object with parameters
  * stdout: JSON object {success, message, output_path, data, warnings, cost_usd, duration_ms}
  * exit code: 0 on success, 1 on validation error, 2 on runtime error
"""
from __future__ import annotations

import json
import sys
import time
import traceback
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Callable


@dataclass
class ScriptResult:
    success: bool = True
    message: str = ""
    output_path: str | None = None
    data: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    cost_usd: float = 0.0
    duration_ms: int = 0


def read_stdin_json() -> dict:
    if sys.stdin.isatty():
        return {}
    raw = sys.stdin.read().strip()
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid stdin JSON: {e}") from e


def emit(result: ScriptResult) -> None:
    sys.stdout.write(json.dumps(asdict(result), ensure_ascii=False) + "\n")
    sys.stdout.flush()


def run_script(fn: Callable[[dict], ScriptResult]) -> int:
    start = time.time()
    try:
        params = read_stdin_json()
        result = fn(params)
    except ValueError as e:
        result = ScriptResult(success=False, message=str(e))
        result.duration_ms = int((time.time() - start) * 1000)
        emit(result)
        return 1
    except Exception as e:
        tb = traceback.format_exc()
        result = ScriptResult(success=False, message=f"{type(e).__name__}: {e}",
                              data={"traceback": tb})
        result.duration_ms = int((time.time() - start) * 1000)
        emit(result)
        return 2
    if not result.duration_ms:
        result.duration_ms = int((time.time() - start) * 1000)
    emit(result)
    return 0 if result.success else 1


def slugify(text: str) -> str:
    """Filesystem-safe slug: lowercase, hyphenated, alnum only."""
    import re
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-") or "unknown"
