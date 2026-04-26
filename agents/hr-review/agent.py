"""agents.hr-review.agent — Three-persona hiring panel evaluation before submission.

Skill chain (v3):
  step 1  hr-review           (LLM tier2)  recruiter/manager/vp panel review
  step 2  frontmatter-set     (script)     persist verdict + metadata to Job_Analysis.md

Inputs:
  company_slug   str   identifies vault/300-Applications/<slug>/

Prerequisites:
  - vault/300-Applications/<slug>/resume-tailored.md  (tailored resume)
  - vault/300-Applications/<slug>/Job_Analysis.md     (JD metadata + keywords)
  - vault/200-Profile/Skills_Master.md                (skills credibility reference)

Outputs:
  vault/300-Applications/<slug>/hr-review.md  — human-readable panel report
  Job_Analysis.md frontmatter: hr_verdict, hr_review_date, run_history
"""
from __future__ import annotations

import datetime as _dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from runtime.kernel import load_kernel, Kernel
from runtime.lockfile import acquire, LockHeld
from runtime.logger import get_logger
from agents._runner import run_script, run_skill


@dataclass
class HRReviewResult:
    success: bool
    run_id: str
    company_slug: str | None
    overall_verdict: str | None = None    # "submit" | "fix" | "rework"
    recruiter_verdict: str | None = None
    manager_verdict: str | None = None
    vp_verdict: str | None = None
    action_count: int = 0
    differentiator: str | None = None
    review_path: str | None = None
    cost_usd: float = 0.0
    messages: list[str] = field(default_factory=list)


_FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


def _read_frontmatter(p: Path) -> dict:
    text = p.read_text(encoding="utf-8")
    m = _FM_RE.match(text)
    if not m:
        return {}
    try:
        return yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        return {}


def _strip_frontmatter(md: str) -> str:
    return _FM_RE.sub("", md, count=1)


def _summarize_skills_master(path: Path) -> str:
    """Extract a compact Green/Yellow/Red summary from Skills_Master.md."""
    if not path.is_file():
        return "(Skills_Master.md not found)"
    text = path.read_text(encoding="utf-8")
    # Try to extract first 1200 chars of the body (enough for panel context)
    body = _strip_frontmatter(text)
    return body[:1200].strip()


def _render_review_md(
    company: str,
    role: str,
    payload: dict,
    run_id: str,
    review_date: str,
) -> str:
    """Render hr-review.md from the skill payload."""
    v = payload

    verdict_label = {
        "submit": "[++] SUBMIT AS-IS",
        "fix":    "[!]  FIX BEFORE SUBMITTING",
        "rework": "[!!] MAJOR REWORK NEEDED",
    }.get(v.get("overall_verdict", ""), "[?] UNKNOWN")

    recruiter_icon = {"advance": "[+]", "borderline": "[~]", "screen_out": "[-]"}.get(
        v.get("recruiter_verdict", ""), "[?]")
    manager_icon = {"advance": "[+]", "concerns": "[~]", "pass": "[-]"}.get(
        v.get("manager_verdict", ""), "[?]")
    vp_icon = {"fit": "[+]", "questions": "[~]", "misalignment": "[-]"}.get(
        v.get("vp_verdict", ""), "[?]")

    lines: list[str] = []
    lines.append(f"# HR Panel Review — {company} ({role})")
    lines.append(f"\n**Date:** {review_date}  ")
    lines.append(f"**Run ID:** {run_id}  ")
    lines.append(f"**Overall Verdict:** {verdict_label}\n")
    lines.append("---\n")

    # Panel table
    lines.append("## Panel Summary\n")
    lines.append("| Persona | Verdict | Top Concern |")
    lines.append("|---------|---------|-------------|")
    lines.append(
        f"| HR Recruiter | {recruiter_icon} {v.get('recruiter_verdict', '')} "
        f"| {v.get('recruiter_top_concern', '—')} |"
    )
    lines.append(
        f"| Hiring Manager | {manager_icon} {v.get('manager_verdict', '')} "
        f"| {v.get('manager_top_concern', '—')} |"
    )
    lines.append(
        f"| VP/HRBP | {vp_icon} {v.get('vp_verdict', '')} "
        f"| {v.get('vp_top_concern', '—')} |"
    )
    lines.append("")

    # Individual assessments
    lines.append("## Recruiter Assessment (30-Second Scan)\n")
    lines.append(f"{v.get('recruiter_notes', '')}\n")

    lines.append("## Hiring Manager Assessment (2-Minute Read)\n")
    lines.append(f"{v.get('manager_notes', '')}\n")

    lines.append("## VP / HRBP Assessment\n")
    lines.append(f"{v.get('vp_notes', '')}\n")

    # Differentiator
    if v.get("differentiator"):
        lines.append("## Differentiator (Strongest Proof Point)\n")
        lines.append(f"> {v['differentiator']}\n")

    # Action items
    action_items = v.get("action_items") or []
    if action_items:
        lines.append("## Action Items\n")
        priority_tag = {"high": "[!!]", "medium": "[!]", "low": "[ ]"}
        for item in action_items:
            tag = priority_tag.get(item.get("priority", ""), "[?]")
            lines.append(f"- {tag} {item.get('edit', '')}")
        lines.append("")

    # Warnings
    warnings = v.get("warnings") or []
    if warnings:
        lines.append("## Panel Warnings\n")
        for w in warnings:
            lines.append(f"- {w}")
        lines.append("")

    lines.append("---\n")
    lines.append("*Generated by hr-review agent (v3)*\n")

    return "\n".join(lines)


def run_hr_review(
    *,
    company_slug: str,
) -> HRReviewResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("hr_review.start", run_id=k.run_id, slug=company_slug)

    app_dir = k.applications_dir() / company_slug
    ja_path = app_dir / "Job_Analysis.md"
    if not ja_path.is_file():
        return HRReviewResult(False, k.run_id, company_slug,
                              messages=[f"Job_Analysis.md not found: {ja_path}"])

    resume_path = app_dir / "resume-tailored.md"
    if not resume_path.is_file():
        return HRReviewResult(False, k.run_id, company_slug,
                              messages=[f"resume-tailored.md not found: {resume_path}. "
                                        "Run `career tailor --slug {company_slug}` first."])

    # --- Read inputs ----------------------------------------------------------
    ja_fm = _read_frontmatter(ja_path)
    company = ja_fm.get("company", company_slug)
    role = ja_fm.get("role", "")
    tier = ja_fm.get("tier", "")
    salary_range = ja_fm.get("salary_range") or ja_fm.get("salary") or "not specified"
    go_no_go = ja_fm.get("go_no_go_verdict") or ja_fm.get("verdict") or "not set"
    jd_keywords = ja_fm.get("jd_keywords") or {}

    tailored_body = _strip_frontmatter(resume_path.read_text(encoding="utf-8"))

    # Skills_Master
    skills_pointer = (k.user.raw.get("profile_pointers") or {}).get(
        "skills_master", "vault/200-Profile/Skills_Master.md"
    )
    skills_path = (k.root / skills_pointer) if not Path(skills_pointer).is_absolute() \
        else Path(skills_pointer)
    skills_summary = _summarize_skills_master(skills_path)
    if "(not found)" in skills_summary:
        msgs.append("Skills_Master.md not found — panel will evaluate without credibility cross-check")

    # ---- Step 1: hr-review LLM skill ----------------------------------------
    msgs.append("step 1: running hr-review panel (Tier-2)")
    skill_res = run_skill(
        k, skill_name="hr-review", step=1, agent="hr-review",
        inputs={
            "company": company,
            "role": role,
            "jd_keywords_json": json.dumps(jd_keywords, ensure_ascii=False),
            "tailored_resume_body": tailored_body[:4000],
            "skills_master_summary": skills_summary,
            "tier": str(tier),
            "salary_range": str(salary_range),
            "go_no_go_verdict": str(go_no_go),
        },
    )
    total_cost += float(skill_res.get("cost_usd", 0.0))
    msgs.extend(skill_res.get("warnings") or [])

    if not skill_res.get("success"):
        return HRReviewResult(False, k.run_id, company_slug,
                              messages=msgs + [f"hr-review skill failed: {skill_res.get('message')}"],
                              cost_usd=round(total_cost, 6))

    payload = (skill_res.get("data") or {}).get("payload") or {}
    overall_verdict = payload.get("overall_verdict") or "fix"
    recruiter_verdict = payload.get("recruiter_verdict")
    manager_verdict = payload.get("manager_verdict")
    vp_verdict = payload.get("vp_verdict")
    differentiator = payload.get("differentiator") or ""
    action_items = payload.get("action_items") or []

    msgs.append(
        f"hr-review: overall={overall_verdict} "
        f"recruiter={recruiter_verdict} manager={manager_verdict} vp={vp_verdict} "
        f"actions={len(action_items)}"
    )

    # ---- Write hr-review.md --------------------------------------------------
    review_date = _dt.date.today().isoformat()
    review_body = _render_review_md(company, role, payload, k.run_id, review_date)

    fm_dict = {
        "type": "hr_review",
        "company": company,
        "role": role,
        "review_date": review_date,
        "overall_verdict": overall_verdict,
        "recruiter_verdict": recruiter_verdict,
        "manager_verdict": manager_verdict,
        "vp_verdict": vp_verdict,
        "action_count": len(action_items),
        "run_id": k.run_id,
        "tags": ["hr-review"],
    }
    doc = f"---\n{yaml.safe_dump(fm_dict, sort_keys=False, allow_unicode=True)}---\n\n"
    doc += review_body

    review_md_path = app_dir / "hr-review.md"
    review_path_str: str | None = None
    try:
        review_md_path.write_text(doc, encoding="utf-8")
        review_path_str = str(review_md_path)
        msgs.append(f"wrote hr-review.md ({len(doc)} bytes)")
    except OSError as e:
        msgs.append(f"could not write hr-review.md: {e}")

    # ---- Step 2: update Job_Analysis frontmatter ----------------------------
    lock_key = f"app:{company_slug}"
    try:
        with acquire(k, lock_key, holder="hr-review-agent"):
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            prior_runs = ja_fm.get("run_history") or []
            if not isinstance(prior_runs, list):
                prior_runs = []
            updates = {
                "hr_verdict": overall_verdict,
                "hr_review_date": review_date,
                "last_run_id": k.run_id,
                "run_history": prior_runs + [{
                    "run_id":           k.run_id,
                    "agent":            "hr-review",
                    "started_at":       ts,
                    "ended_at":         ts,
                    "status":           "ok",
                    "overall_verdict":  overall_verdict,
                    "recruiter":        recruiter_verdict,
                    "manager":          manager_verdict,
                    "vp":               vp_verdict,
                    "cost_usd":         round(total_cost, 6),
                }],
            }
            if review_path_str:
                updates["hr_review_path"] = review_path_str

            fm_res, _env = run_script(
                k, script="frontmatter_set",
                payload={"path": str(ja_path), "updates": updates},
                skill_name="frontmatter-set", step=2, agent="hr-review",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        msgs.append(f"lock held: {e}")

    log.info(
        "hr_review.done",
        run_id=k.run_id, slug=company_slug,
        verdict=overall_verdict, cost_usd=round(total_cost, 6),
    )

    return HRReviewResult(
        success=True,
        run_id=k.run_id,
        company_slug=company_slug,
        overall_verdict=overall_verdict,
        recruiter_verdict=recruiter_verdict,
        manager_verdict=manager_verdict,
        vp_verdict=vp_verdict,
        action_count=len(action_items),
        differentiator=differentiator,
        review_path=review_path_str,
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
