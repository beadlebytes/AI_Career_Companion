#!/usr/bin/env python3
"""bin/frontmatter_get.py — Read YAML frontmatter from a Markdown file.

Input:  { "path": "..." } or { "path": "...", "key": "status" }
Output: data = full frontmatter dict (or just {key: value} if key was given)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402
from runtime.state import read_frontmatter                  # noqa: E402


def main(params: dict) -> ScriptResult:
    rel = params.get("path")
    if not rel:
        return ScriptResult(success=False, message="path is required")
    p = Path(rel)
    if not p.is_file():
        return ScriptResult(success=False, message=f"file not found: {p}")
    fm, _body = read_frontmatter(p)
    if "key" in params:
        k = params["key"]
        return ScriptResult(success=True, data={k: fm.get(k)}, output_path=str(p))
    return ScriptResult(success=True, data=fm, output_path=str(p))


if __name__ == "__main__":
    sys.exit(run_script(main))
