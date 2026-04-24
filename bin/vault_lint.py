#!/usr/bin/env python3
"""bin/vault_lint.py — Validate Job_Analysis.md frontmatter against schema.

Walks Applications/<slug>/Job_Analysis.md, validates frontmatter against
config/schema/job-analysis.schema.json, and reports issues. Pure Python; no LLM.

Input:  { "path": "vault/300-Applications" }   (optional — defaults to applications dir)
Output: data = { checked: int, ok: [paths], issues: [{path, errors:[]}] }
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402
from runtime.kernel import load_kernel                      # noqa: E402
from runtime.state import read_frontmatter                  # noqa: E402


def _validator(schema: dict):
    try:
        import jsonschema
        return lambda inst: list(jsonschema.Draft7Validator(schema).iter_errors(inst))
    except ImportError:
        # Fallback: manual required-keys check only.
        req = schema.get("required", [])
        def fallback(inst):
            errs = []
            for k in req:
                if k not in inst:
                    errs.append(f"missing required key: {k}")
            return errs
        return fallback


def lint(params: dict) -> ScriptResult:
    k = load_kernel()
    base = Path(params["path"]) if params.get("path") else k.applications_dir()
    if not base.is_dir():
        return ScriptResult(success=False, message=f"not a directory: {base}")

    schema_path = k.root / "config" / "schema" / "job-analysis.schema.json"
    if not schema_path.is_file():
        return ScriptResult(success=False, message=f"schema not found: {schema_path}")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validate = _validator(schema)

    checked: list[str] = []
    ok: list[str] = []
    issues: list[dict] = []

    for ja in base.rglob("Job_Analysis.md"):
        checked.append(str(ja))
        try:
            fm, _ = read_frontmatter(ja)
        except Exception as e:
            issues.append({"path": str(ja), "errors": [f"frontmatter parse error: {e}"]})
            continue
        errs = validate(fm)
        if not errs:
            ok.append(str(ja))
        else:
            issues.append({
                "path": str(ja),
                "errors": [getattr(e, "message", str(e)) for e in errs],
            })

    return ScriptResult(
        success=(len(issues) == 0),
        message=f"vault-lint: {len(ok)}/{len(checked)} OK, {len(issues)} issue(s)",
        data={"checked": len(checked), "ok": ok, "issues": issues},
        warnings=[i["path"] for i in issues] if issues else [],
    )


if __name__ == "__main__":
    sys.exit(run_script(lint))
