#!/usr/bin/env python3
"""bin/funnel_aggregate.py — Aggregate all Job_Analysis.md files into a summary dict.

Reads JSON from stdin: {} (no inputs required)

Walks vault/300-Applications/*/Job_Analysis.md, extracts key frontmatter fields,
and emits a JSON summary for the funnel-analyze skill and director agent.

stdout JSON:
{
  "success": true,
  "message": "aggregated N applications",
  "data": {
    "applications": [...],
    "counts": { "total": N, "by_status": {...}, "by_tier": {...} },
    "follow_ups_due": [...],
    "stale": [...]
  },
  "warnings": []
}
"""
from __future__ import annotations

import datetime
import json
import re
import sys
from pathlib import Path


_FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)

STATUS_ORDER = [
    "📋 Intake Complete", "📝 Tailored", "🎯 Evaluated", "📦 Ready to Apply",
    "🔵 Applied", "👤 Phone Screen", "🔴 Interview", "🤝 Offer",
    "✅ Accepted", "❌ Rejected", "🚫 Withdrawn", "⚠️ Needs Tailoring",
]

ACTIVE_STATUSES = {
    "📋 Intake Complete", "📝 Tailored", "🎯 Evaluated", "📦 Ready to Apply",
    "🔵 Applied", "👤 Phone Screen", "🔴 Interview", "🤝 Offer",
}


def _read_fm(p: Path) -> dict:
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return {}
    m = _FM_RE.match(text)
    if not m:
        return {}
    try:
        import yaml
        return yaml.safe_load(m.group(1)) or {}
    except Exception:
        return {}


def main() -> None:
    raw = sys.stdin.read().strip()
    # inputs ignored — we walk the vault

    root = Path(__file__).resolve().parent.parent
    try:
        import yaml
        cfg = yaml.safe_load((root / "config" / "app.yaml").read_text(encoding="utf-8"))
        apps_rel = cfg.get("paths", {}).get("applications", "vault/300-Applications")
        apps_dir = (root / apps_rel).resolve()
    except Exception:
        apps_dir = root / "vault" / "300-Applications"

    applications = []
    warnings = []
    today = datetime.date.today()

    for slug_dir in sorted(apps_dir.iterdir()):
        if not slug_dir.is_dir() or slug_dir.name.startswith("_"):
            continue
        ja = slug_dir / "Job_Analysis.md"
        if not ja.is_file():
            warnings.append(f"no Job_Analysis.md in {slug_dir.name}")
            continue
        fm = _read_fm(ja)
        if fm.get("type") not in ("job_analysis", None):
            continue

        status = fm.get("status") or "📋 Intake Complete"
        tier = fm.get("tier", 0)
        follow_up_raw = fm.get("follow_up_date")
        follow_up = None
        follow_up_overdue = False
        if follow_up_raw:
            try:
                follow_up = str(follow_up_raw)[:10]
                fu_date = datetime.date.fromisoformat(follow_up)
                follow_up_overdue = fu_date <= today and not bool(fm.get("follow_up_sent"))
            except (ValueError, TypeError):
                pass

        # Age since intake
        created_raw = fm.get("created_date") or fm.get("intake_date")
        age_days = None
        if created_raw:
            try:
                created = datetime.date.fromisoformat(str(created_raw)[:10])
                age_days = (today - created).days
            except (ValueError, TypeError):
                pass

        app = {
            "slug":            slug_dir.name,
            "company":         fm.get("company") or slug_dir.name,
            "role":            fm.get("role") or "",
            "status":          status,
            "tier":            int(tier) if tier is not None else 0,
            "match_score":     fm.get("match_score"),
            "ats_score":       fm.get("ats_score"),
            "ats_verdict":     fm.get("ats_verdict"),
            "go_no_go_verdict": fm.get("go_no_go_verdict") or fm.get("verdict"),
            "follow_up_date":  follow_up,
            "follow_up_overdue": follow_up_overdue,
            "follow_up_sent":  bool(fm.get("follow_up_sent")),
            "interview_date":  fm.get("interview_date"),
            "age_days":        age_days,
            "is_active":       status in ACTIVE_STATUSES,
        }
        applications.append(app)

    # Sort by status order then company
    status_rank = {s: i for i, s in enumerate(STATUS_ORDER)}
    applications.sort(key=lambda a: (status_rank.get(a["status"], 99), a["company"]))

    # Counts
    by_status: dict[str, int] = {}
    by_tier: dict[str, int] = {}
    for a in applications:
        by_status[a["status"]] = by_status.get(a["status"], 0) + 1
        tk = str(a["tier"])
        by_tier[tk] = by_tier.get(tk, 0) + 1

    follow_ups_due = [a for a in applications if a["follow_up_overdue"]]
    stale = [a for a in applications
             if a["is_active"] and a["age_days"] is not None and a["age_days"] >= 14
             and a["status"] in {"📋 Intake Complete", "📝 Tailored", "🎯 Evaluated"}]

    print(json.dumps({
        "success": True,
        "message": f"aggregated {len(applications)} application(s)",
        "data": {
            "applications": applications,
            "counts": {
                "total": len(applications),
                "active": sum(1 for a in applications if a["is_active"]),
                "by_status": by_status,
                "by_tier": by_tier,
            },
            "follow_ups_due": follow_ups_due,
            "stale": stale,
            "as_of": today.isoformat(),
        },
        "warnings": warnings,
    }))


if __name__ == "__main__":
    main()
