"""agents.red-team-audit.agent — FORCE adversarial audit before submission.

Skill chain (v3):
  step 1  red-team-audit      (LLM tier2)  adversarial failure-point analysis
  step 2  frontmatter-set     (script)     persist verdict + trust_score to Job_Analysis.md

Inputs:
  company_slug   str   identifies vault/300-Applications/<slug>/

Prerequisites:
  - vault/300-Applications/<slug>/resume-tailored.md  (tailored resume)
  - vault/300-Applications/<slug>/Job_Analysis.md     (JD metadata + ATS score)
  - vault/300-Applications/<slug>/ats-report.md       (optional: ATS report for context)
  - vault/200-Profile/Skills_Master.md                (skills credibility reference)

Outputs:
  vault/300-Applications/<slug>/red-team-report.md  — adversarial audit report
  Job_Analysis.md frontmatter: red_team_verdict, red_team_trust_score, run_history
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
class RedTeamResult:
    success: bool
    run_id: str
    company_slug: str | None
    verdict: str | None = None          # "viable" | "borderline" | "doubtful"
    trust_score: int | None = None      # 0-100
    failure_count: int = 0
    mandatory_fix_count: int = 0
    report_path: str | None = None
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
    if not path.is_file():
        return "(Skills_Master.md not found)"
    body = _strip_frontmatter(path.read_text(encoding="utf-8"))
    return body[:1200].strip()


def _render_report_md(
    company: str,
    role: str,
    payload: dict,
    run_id: str,
    audit_date: str,
) -> str:
    v = payload

    trust = v.get("trust_score", 0)
    verdict = v.get("verdict", "")
    verdict_label = {
        "viable":     "[+]  VIABLE",
        "borderline": "[!]  BORDERLINE",
        "doubtful":   "[!!] DOUBTFUL",
    }.get(verdict, "[?]  UNKNOWN")

    # Trust score bar (ASCII)
    filled = round(trust / 10)
    bar = "[" + "#" * filled + "-" * (10 - filled) + "]"

    lines: list[str] = []
    lines.append(f"# Red Team Audit — {company} ({role})")
    lines.append(f"\n**Date:** {audit_date}  ")
    lines.append(f"**Run ID:** {run_id}  ")
    lines.append(f"**Verdict:** {verdict_label}  ")
    lines.append(f"**Trust Score:** {bar} {trust}/100\n")
    lines.append("---\n")

    # Failure points
    failure_points = v.get("failure_points") or []
    if failure_points:
        lines.append("## Failure Points\n")
        cat_label = {
            "seniority_mismatch": "Seniority Mismatch",
            "skill_gap":          "Skill Gap",
            "narrative_weakness": "Narrative Weakness",
            "fabrication_risk":   "Fabrication Risk",
            "culture_mismatch":   "Culture Mismatch",
            "structural_flaw":    "Structural Flaw",
        }
        for i, fp in enumerate(failure_points, 1):
            cat = cat_label.get(fp.get("category", ""), fp.get("category", ""))
            lines.append(f"### {i}. {cat}")
            lines.append(f"**Claim:** \"{fp.get('claim', '')}\"")
            lines.append(f"**This fails because:** {fp.get('reason', '')}\n")

    # Fabrication risks
    fab_risks = v.get("fabrication_risks") or []
    if fab_risks:
        lines.append("## Fabrication Risks\n")
        for fr in fab_risks:
            risk_tag = {"high": "[!!]", "medium": "[!]", "low": "[ ]"}.get(
                fr.get("risk_level", ""), "[?]")
            lines.append(f"- {risk_tag} **{fr.get('claim', '')}**  ")
            lines.append(f"  {fr.get('recommendation', '')}")
        lines.append("")

    # Unknowns
    unknowns = v.get("unknowns") or []
    if unknowns:
        lines.append("## Do Not Trust Without Verifying\n")
        for u in unknowns:
            lines.append(f"- **{u.get('item', '')}** — {u.get('why_uncertain', '')}")
        lines.append("")

    # Mandatory fixes
    fixes = v.get("mandatory_fixes") or []
    if fixes:
        lines.append("## Mandatory Fixes Before Submission\n")
        priority_tag = {"critical": "[!!]", "high": "[!]", "medium": "[ ]"}
        for fx in fixes:
            tag = priority_tag.get(fx.get("priority", ""), "[?]")
            lines.append(f"- {tag} {fx.get('fix', '')}")
        lines.append("")

    # Warnings
    warnings = v.get("warnings") or []
    if warnings:
        lines.append("## Audit Warnings\n")
        for w in warnings:
            lines.append(f"- {w}")
        lines.append("")

    lines.append("---\n")
    lines.append(
        f"*Red Team Audit (FORCE protocol) — trust {trust}/100. "
        f"80+=submit, 60-79=fix first, <60=rework.  "
        f"Generated by red-team-audit agent (v3)*\n"
    )
    return "\n".join(lines)


def run_red_team(
    *,
    company_slug: str,
) -> RedTeamResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("red_team.start", run_id=k.run_id, slug=company_slug)

    app_dir = k.applications_dir() / company_slug
    ja_path = app_dir / "Job_Analysis.md"
    if not ja_path.is_file():
        return RedTeamResult(False, k.run_id, company_slug,
                             messages=[f"Job_Analysis.md not found: {ja_path}"])

    resume_path = app_dir / "resume-tailored.md"
    if not resume_path.is_file():
        return RedTeamResult(False, k.run_id, company_slug,
                             messages=[f"resume-tailored.md not found: {resume_path}. "
                                       "Run `career tailor --slug {company_slug}` first."])

    # --- Read inputs ----------------------------------------------------------
    ja_fm = _read_frontmatter(ja_path)
    company = ja_fm.get("company", company_slug)
    role = ja_fm.get("role", "")
    ats_score = ja_fm.get("ats_score") or ja_fm.get("score") or "unknown"
    jd_keywords = ja_fm.get("jd_keywords") or {}

    tailored_body = _strip_frontmatter(resume_path.read_text(encoding="utf-8"))

    # ATS report (optional)
    ats_report_path = app_dir / "ats-report.md"
    ats_report_summary = ""
    if ats_report_path.is_file():
        ats_report_summary = ats_report_path.read_text(encoding="utf-8")[:1500].strip()
        msgs.append("loaded ats-report.md for adversarial context")
    else:
        msgs.append("ats-report.md not found — proceeding without (run `career evaluate` for richer audit)")

    # Skills_Master
    skills_pointer = (k.user.raw.get("profile_pointers") or {}).get(
        "skills_master", "vault/200-Profile/Skills_Master.md"
    )
    skills_path = (k.root / skills_pointer) if not Path(skills_pointer).is_absolute() \
        else Path(skills_pointer)
    skills_summary = _summarize_skills_master(skills_path)
    if "(not found)" in skills_summary:
        msgs.append("Skills_Master.md not found — fabrication check will be limited")

    # ---- Step 1: red-team-audit LLM skill -----------------------------------
    msgs.append("step 1: running FORCE adversarial audit (Tier-2)")
    skill_res = run_skill(
        k, skill_name="red-team-audit", step=1, agent="red-team-audit",
        inputs={
            "company": company,
            "role": role,
            "ats_score": str(ats_score),
            "jd_keywords_json": json.dumps(jd_keywords, ensure_ascii=False),
            "tailored_resume_body": tailored_body[:4000],
            "ats_report_summary": ats_report_summary or "(not available)",
            "skills_master_summary": skills_summary,
        },
    )
    total_cost += float(skill_res.get("cost_usd", 0.0))
    msgs.extend(skill_res.get("warnings") or [])

    if not skill_res.get("success"):
        return RedTeamResult(False, k.run_id, company_slug,
                             messages=msgs + [f"red-team-audit skill failed: {skill_res.get('message')}"],
                             cost_usd=round(total_cost, 6))

    payload = (skill_res.get("data") or {}).get("payload") or {}
    verdict = payload.get("verdict") or "borderline"
    trust_score = int(payload.get("trust_score") or 50)
    failure_points = payload.get("failure_points") or []
    mandatory_fixes = payload.get("mandatory_fixes") or []

    msgs.append(
        f"red-team-audit: verdict={verdict} trust={trust_score} "
        f"failures={len(failure_points)} fixes={len(mandatory_fixes)}"
    )

    # ---- Write red-team-report.md -------------------------------------------
    audit_date = _dt.date.today().isoformat()
    report_body = _render_report_md(company, role, payload, k.run_id, audit_date)

    fm_dict = {
        "type": "red_team_report",
        "company": company,
        "role": role,
        "audit_date": audit_date,
        "verdict": verdict,
        "trust_score": trust_score,
        "failure_count": len(failure_points),
        "mandatory_fix_count": len(mandatory_fixes),
        "run_id": k.run_id,
        "tags": ["red-team"],
    }
    doc = f"---\n{yaml.safe_dump(fm_dict, sort_keys=False, allow_unicode=True)}---\n\n"
    doc += report_body

    report_md_path = app_dir / "red-team-report.md"
    report_path_str: str | None = None
    try:
        report_md_path.write_text(doc, encoding="utf-8")
        report_path_str = str(report_md_path)
        msgs.append(f"wrote red-team-report.md ({len(doc)} bytes)")
    except OSError as e:
        msgs.append(f"could not write red-team-report.md: {e}")

    # ---- Step 2: update Job_Analysis frontmatter ----------------------------
    lock_key = f"app:{company_slug}"
    try:
        with acquire(k, lock_key, holder="red-team-agent"):
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            prior_runs = ja_fm.get("run_history") or []
            if not isinstance(prior_runs, list):
                prior_runs = []
            updates = {
                "red_team_verdict": verdict,
                "red_team_trust_score": trust_score,
                "red_team_date": audit_date,
                "last_run_id": k.run_id,
                "run_history": prior_runs + [{
                    "run_id":         k.run_id,
                    "agent":          "red-team-audit",
                    "started_at":     ts,
                    "ended_at":       ts,
                    "status":         "ok",
                    "verdict":        verdict,
                    "trust_score":    trust_score,
                    "failure_count":  len(failure_points),
                    "cost_usd":       round(total_cost, 6),
                }],
            }
            if report_path_str:
                updates["red_team_report_path"] = report_path_str

            fm_res, _env = run_script(
                k, script="frontmatter_set",
                payload={"path": str(ja_path), "updates": updates},
                skill_name="frontmatter-set", step=2, agent="red-team-audit",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        msgs.append(f"lock held: {e}")

    log.info(
        "red_team.done",
        run_id=k.run_id, slug=company_slug,
        verdict=verdict, trust_score=trust_score, cost_usd=round(total_cost, 6),
    )

    return RedTeamResult(
        success=True,
        run_id=k.run_id,
        company_slug=company_slug,
        verdict=verdict,
        trust_score=trust_score,
        failure_count=len(failure_points),
        mandatory_fix_count=len(mandatory_fixes),
        report_path=report_path_str,
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
