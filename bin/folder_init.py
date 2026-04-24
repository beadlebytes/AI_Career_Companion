#!/usr/bin/env python3
"""bin/folder_init.py — Create Applications/<slug>/ with JD.md + Job_Analysis.md.

Idempotent: if the folder already exists, returns success with a warning
and does NOT overwrite Job_Analysis.md (frontmatter is canonical state).

Input (stdin JSON):
  {
    "company": str, "role": str, "company_slug": str,
    "jd_text": str,                # raw JD body
    "location": str | null,
    "remote": bool | null,
    "salary_listed": str | null,
    "source": str,
    "url": str | null,
    "salary_floor": int            # from user.yaml
  }

Output: ScriptResult with output_path = applications/<slug>/Job_Analysis.md
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402
from runtime.kernel import load_kernel                      # noqa: E402
from runtime.state import write_frontmatter, read_frontmatter  # noqa: E402


_REQUIRED = ("company", "role", "company_slug", "jd_text")


def _build_jd_md(company: str, role: str, jd_text: str) -> str:
    fm = {
        "type": "raw_jd",
        "source_file": True,
        "do_not_reference": True,
    }
    body = f"# Job Description: {role} at {company}\n\n{jd_text}\n"
    return fm, body


def _build_job_analysis(params: dict, jd_rel: str) -> tuple[dict, str]:
    fm = {
        "type": "job_analysis",
        "company": params["company"],
        "role": params["role"],
        "company_slug": params["company_slug"],
        "status": "📋 Intake Complete",
        "tier": 0,
        "verdict": "Pending",
        "match_score": "",
        "ats_score": 0,
        "ats_cycles": 0,
        "salary_target": params.get("salary_target", ""),
        "salary_floor": params.get("salary_floor", 110000),
        "salary_listed": params.get("salary_listed"),
        "location": params.get("location"),
        "remote": params.get("remote"),
        "source": params.get("source", "Unknown"),
        "url": params.get("url"),
        "contact_person": None,
        "jd_file": jd_rel,
        "follow_up_date": None,
        "follow_up_sent": False,
        "applied_date": None,
        "tags": ["job_analysis", "application"],
        "run_history": [],
    }
    body = (
        f"# Job Analysis: {params['role']} at {params['company']}\n\n"
        "*Intake complete. Awaiting skills-check and company-research.*\n"
    )
    return fm, body


def init(params: dict) -> ScriptResult:
    missing = [k for k in _REQUIRED if not params.get(k)]
    if missing:
        return ScriptResult(success=False, message=f"missing required: {', '.join(missing)}")

    k = load_kernel()
    apps = k.applications_dir()
    apps.mkdir(parents=True, exist_ok=True)

    slug = params["company_slug"]
    target = apps / slug
    target.mkdir(parents=True, exist_ok=True)

    jd_path = target / "JD.md"
    ja_path = target / "Job_Analysis.md"

    warnings: list[str] = []
    created: list[str] = []

    # JD.md is rewritten if shorter on disk; otherwise preserved (idempotent re-import).
    fm_jd, body_jd = _build_jd_md(params["company"], params["role"], params["jd_text"])
    if not jd_path.exists():
        write_frontmatter(jd_path, fm_jd, body_jd)
        created.append("JD.md")
    else:
        existing = jd_path.read_text(encoding="utf-8")
        if len(existing) < len(body_jd):
            write_frontmatter(jd_path, fm_jd, body_jd)
            warnings.append("JD.md replaced (existing was shorter)")
        else:
            warnings.append("JD.md already exists — preserved")

    # Job_Analysis.md is canonical state — do NOT overwrite if exists.
    if not ja_path.exists():
        # use forward-slash relative path so the link works in Obsidian on any OS
        rel_jd = f"[[Applications/{slug}/JD]]"
        fm_ja, body_ja = _build_job_analysis({**params, "salary_target": params.get("salary_target", "")}, rel_jd)
        write_frontmatter(ja_path, fm_ja, body_ja)
        created.append("Job_Analysis.md")
    else:
        warnings.append("Job_Analysis.md already exists — preserved (canonical state)")

    return ScriptResult(
        success=True,
        message=f"folder-init OK for {params['company_slug']}",
        output_path=str(ja_path),
        data={
            "folder":          str(target),
            "jd_path":         str(jd_path),
            "job_analysis":    str(ja_path),
            "created":         created,
            "company_slug":    slug,
        },
        warnings=warnings,
    )


if __name__ == "__main__":
    sys.exit(run_script(init))
