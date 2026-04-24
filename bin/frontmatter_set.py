#!/usr/bin/env python3
"""bin/frontmatter_set.py — Shallow-merge updates into a file's frontmatter.

Preserves all keys not in the updates payload.

Input:  { "path": "...", "updates": { ... } }
Output: data = merged frontmatter
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402
from runtime.state import update_frontmatter                # noqa: E402


def main(params: dict) -> ScriptResult:
    rel = params.get("path")
    updates = params.get("updates")
    if not rel:
        return ScriptResult(success=False, message="path is required")
    if not isinstance(updates, dict) or not updates:
        return ScriptResult(success=False, message="updates (dict) is required")
    p = Path(rel)
    if not p.is_file():
        return ScriptResult(success=False, message=f"file not found: {p}")
    merged = update_frontmatter(p, updates)
    return ScriptResult(
        success=True,
        message=f"updated {len(updates)} key(s) in {p.name}",
        output_path=str(p),
        data=merged,
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
