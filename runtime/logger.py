"""runtime.logger — JSONL structured logging.

Writes one JSON object per line to logs/{app,ai-calls,runs,errors}.log.
Console output is decorative; log files are the source of truth.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import sys
from pathlib import Path
from typing import Any


_LEVELS = {"DEBUG": 10, "INFO": 20, "WARN": 30, "ERROR": 40}


class JsonlLogger:
    def __init__(self, log_path: Path, *, level: str = "INFO", echo: bool = False):
        self.path = log_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.level = _LEVELS.get(level.upper(), 20)
        self.echo = echo

    def _write(self, level: str, event: str, **fields: Any) -> None:
        if _LEVELS[level] < self.level:
            return
        payload = {
            "ts": _dt.datetime.utcnow().isoformat() + "Z",
            "level": level,
            "event": event,
            "pid": os.getpid(),
            **fields,
        }
        line = json.dumps(payload, ensure_ascii=False, default=str)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        if self.echo:
            print(f"[{level}] {event}: " + ", ".join(f"{k}={v}" for k, v in fields.items()),
                  file=sys.stderr)

    def debug(self, event: str, **f): self._write("DEBUG", event, **f)
    def info(self,  event: str, **f): self._write("INFO",  event, **f)
    def warn(self,  event: str, **f): self._write("WARN",  event, **f)
    def error(self, event: str, **f): self._write("ERROR", event, **f)


_loggers: dict[str, JsonlLogger] = {}


def get_logger(kernel, name: str = "app") -> JsonlLogger:
    """Returns (and caches) one of the four standard loggers."""
    if name in _loggers:
        return _loggers[name]
    log_files = kernel.app.logging.get("files", {})
    rel = log_files.get(name) or f"logs/{name}.log"
    path = Path(rel)
    if not path.is_absolute():
        path = kernel.root / path
    level = kernel.app.logging.get("level", "INFO")
    echo = bool(kernel.app.cli.get("color"))   # echo = quick-and-dirty stderr mirror
    _loggers[name] = JsonlLogger(path, level=level, echo=False)
    return _loggers[name]
