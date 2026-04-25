"""runtime.lockfile — Per-application run locks.

Prevents two agents from mutating the same Applications/<slug>/ at once.
File-based; safe across processes on Windows + POSIX.
Failures during cleanup degrade gracefully (Windows-mounted FS unlinks can EPERM
even after a successful write — fallback writes a "released" sentinel in place).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path


class LockHeld(RuntimeError):
    pass


def _lock_path(kernel, key: str) -> Path:
    base = kernel.runs_dir() / "_locks"
    base.mkdir(parents=True, exist_ok=True)
    safe = key
    for ch in (":", "/", "\\", "*", "?", "<", ">", "|", '"'):
        safe = safe.replace(ch, "_")
    return base / f"{safe}.lock"


def _is_stale(lock_file: Path, stale_after_minutes: int) -> bool:
    if not lock_file.is_file():
        return False
    age = time.time() - lock_file.stat().st_mtime
    return age > stale_after_minutes * 60


def _safe_unlink(p: Path) -> None:
    """Unlink a lock file. On FS that rejects unlink (Windows-mounted shares),
    fall back to overwriting with a "released" sentinel so future acquire()
    calls don't see a stale holder."""
    try:
        p.unlink(missing_ok=True)
        return
    except (PermissionError, OSError):
        pass
    try:
        p.write_text(json.dumps({"released": True}), encoding="utf-8")
    except (PermissionError, OSError):
        pass


def _is_released(lock_file: Path) -> bool:
    """A lock file is considered released if it's empty, parses to a dict
    with `released: true`, or fails to parse (corrupt -> assume free)."""
    try:
        text = lock_file.read_text(encoding="utf-8").strip()
    except (PermissionError, OSError):
        return False
    if not text:
        return True
    try:
        data = json.loads(text)
    except Exception:
        return True
    return bool(data.get("released"))


@contextmanager
def acquire(kernel, key: str, *, holder: str = "unknown"):
    """Hold a lock for `key`. Failure modes degrade to no-lock so a stuck
    .lock file never permanently blocks the user."""
    cfg = kernel.app.raw.get("locks", {"enabled": True, "stale_after_minutes": 30})
    if not cfg.get("enabled", True):
        yield
        return

    lf = _lock_path(kernel, key)
    if lf.exists():
        if _is_released(lf):
            # Prior holder couldn't unlink (e.g. Windows-mount FS) but did
            # mark the file released — treat as free.
            pass
        elif _is_stale(lf, int(cfg.get("stale_after_minutes", 30))):
            _safe_unlink(lf)
        else:
            try:
                existing = json.loads(lf.read_text(encoding="utf-8"))
            except Exception:
                existing = {"holder": "unknown"}
            if existing.get("pid") == os.getpid():
                _safe_unlink(lf)
            else:
                raise LockHeld(
                    f"Lock held on {key!r} by {existing.get('holder')!r} since "
                    f"{existing.get('acquired_at')}. Use --force to override."
                )

    payload = {
        "key": key,
        "holder": holder,
        "pid": os.getpid(),
        "acquired_at": _dt.datetime.utcnow().isoformat() + "Z",
    }
    try:
        lf.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except (PermissionError, OSError):
        # Cannot write the lock file (rare FS issue); proceed without locking.
        yield
        return

    try:
        yield
    finally:
        _safe_unlink(lf)
