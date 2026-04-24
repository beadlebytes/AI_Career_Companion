#!/usr/bin/env python3
"""bin/snapshot_vault.py — Lightweight vault snapshot before any mutation.

Tarballs the vault dir (or a sub-path) into backups/snapshots/<run-id>-<label>.tar.gz.
Drift-detection layer (blueprint §14.5) uses these snapshots for mechanical revert.

Input:  { "scope": "vault" | "vault/300-Applications/<slug>", "label": "before-tailor", "run_id": "..." }
Output: data = { archive_path, bytes }
"""
from __future__ import annotations

import datetime as _dt
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402
from runtime.kernel import load_kernel                      # noqa: E402


def main(params: dict) -> ScriptResult:
    k = load_kernel()
    scope = params.get("scope") or "vault"
    label = params.get("label") or "snapshot"
    run_id = params.get("run_id") or _dt.datetime.now().strftime("manual-%Y%m%d-%H%M%S")

    src = (k.root / scope).resolve()
    if not src.exists():
        return ScriptResult(success=False, message=f"scope not found: {src}")

    out_dir = k.backups_dir() / "snapshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_label = label.replace("/", "_").replace(" ", "-")
    archive = out_dir / f"{run_id}-{safe_label}.tar.gz"

    with tarfile.open(archive, "w:gz") as tf:
        tf.add(src, arcname=src.name)

    return ScriptResult(
        success=True,
        message=f"snapshotted {scope} -> {archive.name}",
        output_path=str(archive),
        data={"archive_path": str(archive), "bytes": archive.stat().st_size, "scope": scope, "label": safe_label},
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
