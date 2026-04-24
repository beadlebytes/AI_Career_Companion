#!/usr/bin/env python3
"""bin/vault_audit.py — Drift detection across the vault.

Cheap structural audits, no LLM:
  * orphans      — Applications/<slug>/ with no Job_Analysis.md
  * stale        — applications stuck in 'Tailoring' > 14 days (default)
  * dupes        — multiple folders with same company_slug
  * follow-ups   — follow_up_date <= today AND follow_up_sent == false
  * dangling     — Job_Analysis.md referencing missing JD.md / artifacts

Input:  { "stale_days": 14 }   (optional)
Output: data = { orphans, stale, dupes, follow_ups, dangling, totals }
"""
from __future__ import annotations

import datetime as _dt
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402
from runtime.kernel import load_kernel                      # noqa: E402
from runtime.state import read_frontmatter                  # noqa: E402


def audit(params: dict) -> ScriptResult:
    k = load_kernel()
    base = k.applications_dir()
    stale_days = int(params.get("stale_days", 14))
    today = _dt.date.today()

    if not base.is_dir():
        return ScriptResult(success=True,
                            message=f"applications dir does not exist yet: {base}",
                            data={"orphans": [], "stale": [], "dupes": [], "follow_ups": [], "dangling": [],
                                  "totals": {"folders": 0, "with_analysis": 0}})

    orphans: list[str] = []
    stale: list[dict] = []
    dupes: dict[str, list[str]] = defaultdict(list)
    follow_ups: list[dict] = []
    dangling: list[dict] = []
    folders = 0
    with_analysis = 0

    for folder in sorted(p for p in base.iterdir() if p.is_dir()):
        folders += 1
        ja = folder / "Job_Analysis.md"
        if not ja.is_file():
            orphans.append(str(folder))
            continue
        with_analysis += 1
        try:
            fm, _ = read_frontmatter(ja)
        except Exception as e:
            dangling.append({"path": str(ja), "issue": f"frontmatter parse error: {e}"})
            continue

        slug = fm.get("company_slug", folder.name)
        dupes[slug].append(str(folder))

        # Stale-in-tailoring detection.
        status = (fm.get("status") or "").strip()
        if "Tailoring" in status:
            mtime = _dt.date.fromtimestamp(ja.stat().st_mtime)
            age = (today - mtime).days
            if age >= stale_days:
                stale.append({"path": str(ja), "age_days": age, "status": status})

        # Follow-up due.
        fud = fm.get("follow_up_date")
        sent = bool(fm.get("follow_up_sent"))
        if fud and not sent:
            try:
                d = _dt.date.fromisoformat(str(fud))
                if d <= today:
                    follow_ups.append({"path": str(ja), "follow_up_date": str(d),
                                       "company": fm.get("company"),
                                       "contact_person": fm.get("contact_person")})
            except ValueError:
                dangling.append({"path": str(ja), "issue": f"unparseable follow_up_date: {fud}"})

        # JD.md presence.
        if not (folder / "JD.md").is_file():
            dangling.append({"path": str(ja), "issue": "JD.md missing"})

    duplicates = {slug: paths for slug, paths in dupes.items() if len(paths) > 1}

    issues = len(orphans) + len(stale) + len(duplicates) + len(dangling)
    return ScriptResult(
        success=True,
        message=f"audit: {folders} folder(s), {issues} issue(s), {len(follow_ups)} follow-up(s) due",
        data={
            "orphans": orphans,
            "stale": stale,
            "dupes": duplicates,
            "follow_ups": follow_ups,
            "dangling": dangling,
            "totals": {"folders": folders, "with_analysis": with_analysis},
        },
        warnings=([f"{len(follow_ups)} follow-up(s) due"] if follow_ups else [])
                 + ([f"{len(stale)} stale tailoring"] if stale else [])
                 + ([f"{len(orphans)} orphan(s)"] if orphans else []),
    )


if __name__ == "__main__":
    sys.exit(run_script(audit))
