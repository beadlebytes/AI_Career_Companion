#!/usr/bin/env python3
"""bin/health_check.py — `career doctor` self-diagnostic.

Reports python version, configs, vault layout, adapter availability, dir
write-access, and optional dep presence. Pure Python; no LLM.
"""
from __future__ import annotations

import importlib
import os
import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402


def _check(fn, name):
    try:
        ok, detail = fn()
        return {"name": name, "status": "ok" if ok else "warn", "detail": detail}
    except Exception as e:
        return {"name": name, "status": "error", "detail": f"{type(e).__name__}: {e}"}


def main(_params: dict) -> ScriptResult:
    from runtime.kernel import load_kernel

    checks: list = []

    def py_check():
        v = sys.version_info
        ok = v.major == 3 and v.minor >= 10
        return ok, f"python {platform.python_version()} (need 3.10+)"
    checks.append(_check(py_check, "python_version"))

    k = None
    def kernel_check():
        nonlocal k
        k = load_kernel()
        return True, f"{k.app.name} v{k.app.version} from {k.root}"
    checks.append(_check(kernel_check, "load_kernel"))

    if k is None:
        return ScriptResult(
            success=False,
            message="kernel failed to load",
            data={"checks": checks, "summary": {"ok": 0, "warn": 0, "error": 1}},
        )

    def writable_check():
        results = []
        for d in (k.runs_dir(), k.logs_dir(), k.backups_dir()):
            d.mkdir(parents=True, exist_ok=True)
            # Unprefixed probe filename — some Windows-mounted FSs reject
            # dot-prefixed file creation and raise FileNotFoundError on write.
            probe = d / "write_probe.tmp"
            wrote = False
            cleanup = False
            try:
                probe.write_text("ok")
                wrote = probe.is_file()
            except (PermissionError, OSError):
                # Fallback: assert OS-level write permission on the directory.
                wrote = os.access(d, os.W_OK)
            try:
                if probe.is_file():
                    probe.unlink()
                cleanup = True
            except (PermissionError, OSError):
                cleanup = False
            tag = "rw" if wrote else "FAIL"
            tag += "/clean" if cleanup else "/no-unlink"
            results.append(f"{d.name}={tag}")
        return True, ", ".join(results)
    checks.append(_check(writable_check, "writable_dirs"))

    def vault_check():
        v = k.vault_dir()
        if not v.is_dir():
            return False, f"vault dir not found: {v}"
        wanted = ["100-Strategy", "200-Profile", "300-Applications",
                  "400-Recruiters", "500-Journal", "_meta"]
        missing = [w for w in wanted if not (v / w).is_dir()]
        if missing:
            return False, f"missing subdirs: {', '.join(missing)}"
        return True, f"all {len(wanted)} top-level vault dirs present"
    checks.append(_check(vault_check, "vault_layout"))

    def adapter_check():
        from runtime.adapters import get_adapter
        a = get_adapter(k, "jd-keywords")
        if a is None:
            return False, "skill resolved to tier 'none' (unexpected)"
        return True, f"adapter={a.name} model={a.model_id}"
    checks.append(_check(adapter_check, "adapter_resolves"))

    def opt(mod_name):
        def fn():
            try:
                importlib.import_module(mod_name)
                return True, f"{mod_name} installed"
            except ImportError:
                return False, f"{mod_name} not installed (optional)"
        return fn
    for m in ("jsonschema", "anthropic", "weasyprint", "docx", "rich"):
        checks.append(_check(opt(m), f"optional:{m}"))

    def setup_check():
        if k.user.setup_complete:
            return True, "setup_complete=true"
        return False, "setup_complete=false (edit config/user.yaml)"
    checks.append(_check(setup_check, "user_setup_complete"))

    summary = {
        "ok":    sum(1 for c in checks if c["status"] == "ok"),
        "warn":  sum(1 for c in checks if c["status"] == "warn"),
        "error": sum(1 for c in checks if c["status"] == "error"),
    }
    overall_ok = summary["error"] == 0
    msg = f"doctor: {summary['ok']} ok / {summary['warn']} warn / {summary['error']} error"

    return ScriptResult(
        success=overall_ok,
        message=msg,
        data={
            "checks": checks,
            "summary": summary,
            "host": {"os": platform.system(), "release": platform.release()},
        },
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
