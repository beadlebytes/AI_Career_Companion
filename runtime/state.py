"""runtime.state — Two-tier state.

  * Canonical state lives in vault Markdown frontmatter (durable, schema-validated).
  * Scratch state lives in .runs/<run_id>/NN_step.yaml (ephemeral, idempotent).

This module owns the scratch tier and the helpers to read/write canonical
frontmatter without ever stomping unrelated keys.
"""
from __future__ import annotations

import datetime as _dt
import io
import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

import yaml


# ---------------------------------------------------------------------------
# Scratch (.runs/...) tier
# ---------------------------------------------------------------------------
@dataclass
class StateEnvelope:
    envelope_version: int = 1
    run_id: str = ""
    step: int = 0
    skill: str = ""
    agent: str | None = None
    schema: str = ""
    status: str = "running"   # ok | warn | error | skipped | running
    started_at: str = field(default_factory=lambda: _dt.datetime.utcnow().isoformat() + "Z")
    ended_at: str | None = None
    duration_ms: int = 0
    cost_usd: float = 0.0
    model: str | None = None
    tier: str | None = None
    inputs: dict = field(default_factory=dict)
    payload: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    next: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def write_step(runs_dir: Path, env: StateEnvelope) -> Path:
    """Atomically write a step file. Returns the on-disk path."""
    if not env.run_id:
        raise ValueError("envelope.run_id is required")
    if env.ended_at is None and env.status != "running":
        env.ended_at = _dt.datetime.utcnow().isoformat() + "Z"
    rdir = runs_dir / env.run_id
    rdir.mkdir(parents=True, exist_ok=True)
    fname = f"{env.step:02d}_{env.skill}.yaml"
    out = rdir / fname
    tmp = out.with_suffix(out.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(env.to_dict(), fh, sort_keys=False, allow_unicode=True)
    tmp.replace(out)
    return out


def read_step(path: Path) -> StateEnvelope:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return StateEnvelope(**data)


def list_steps(runs_dir: Path, run_id: str) -> list[Path]:
    rdir = runs_dir / run_id
    if not rdir.is_dir():
        return []
    return sorted(p for p in rdir.iterdir() if p.suffix == ".yaml")


# ---------------------------------------------------------------------------
# Canonical (vault) tier — frontmatter helpers
# ---------------------------------------------------------------------------
_FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.DOTALL)


def read_frontmatter(path: Path) -> tuple[dict, str]:
    """Return (frontmatter_dict, body_text). Empty dict if none present."""
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    fm_raw, body = m.group(1), m.group(2)
    fm = yaml.safe_load(fm_raw) or {}
    if not isinstance(fm, dict):
        raise ValueError(f"Frontmatter in {path} is not a mapping.")
    return fm, body


def write_frontmatter(path: Path, fm: dict, body: str) -> None:
    """Atomic write of frontmatter + body."""
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    buf.write("---\n")
    yaml.safe_dump(fm, buf, sort_keys=False, allow_unicode=True)
    buf.write("---\n")
    if body and not body.startswith("\n"):
        buf.write("\n")
    buf.write(body)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(buf.getvalue(), encoding="utf-8")
    tmp.replace(path)


def update_frontmatter(path: Path, updates: dict) -> dict:
    """Shallow-merge updates into existing frontmatter, preserving other keys."""
    fm, body = read_frontmatter(path)
    fm.update(updates)
    write_frontmatter(path, fm, body)
    return fm
