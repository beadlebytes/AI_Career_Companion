"""agents.interview_prep.agent — Generate interview cheat sheet from application context.

Skill chain (v3):
  step 1  interview-prep      (LLM tier2)  map STAR stories to likely questions
  step 2  frontmatter-set     (script)     persist prep metadata to Job_Analysis.md

Inputs:
  company_slug   str   identifies vault/300-Applications/<slug>/

Prerequisites:
  - vault/300-Applications/<slug>/resume-tailored.md  (tailored resume)
  - vault/300-Applications/<slug>/Job_Analysis.md     (JD metadata + keywords)
  - vault/200-Profile/stories/*.md                    (optional STAR stories)
  - vault/300-Applications/<slug>/Company_Research.md (optional research notes)

Outputs:
  vault/300-Applications/<slug>/interview-prep.md  — cheat sheet
  Job_Analysis.md frontmatter: interview_prep_date, interview_ready: true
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
class InterviewPrepResult:
    success: bool
    run_id: str
    company_slug: str | None
    question_count: int = 0
    story_count: int = 0
    prep_path: str | None = None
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


def _load_star_stories(stories_dir: Path) -> list[dict]:
    """Load STAR stories from vault/200-Profile/stories/*.md.

    Each file's frontmatter provides id/title/situation/task/action/result.
    Falls back to reading the body if frontmatter is sparse.
    """
    stories: list[dict] = []
    if not stories_dir.is_dir():
        return stories
    for md_file in sorted(stories_dir.glob("*.md")):
        # Skip timestamped duplicates (e.g. foo-20260425-020452.md)
        if re.search(r"-\d{8}-\d{6}\.md$", md_file.name):
            continue
        fm = _read_frontmatter(md_file)
        body = _strip_frontmatter(md_file.read_text(encoding="utf-8")).strip()
        story = {
            "id": fm.get("id") or md_file.stem,
            "title": fm.get("title") or fm.get("name") or md_file.stem,
            "summary": body[:400],
        }
        for key in ("situation", "task", "action", "result", "impact"):
            if fm.get(key):
                story[key] = fm[key]
        stories.append(story)
    return stories


def _load_research_notes(research_path: Path) -> str:
    if not research_path.is_file():
        return "(no company research available)"
    body = _strip_frontmatter(research_path.read_text(encoding="utf-8"))
    return body[:800].strip()


def _render_prep_md(
    company: str,
    role: str,
    payload: dict,
    run_id: str,
    prep_date: str,
) -> str:
    """Render the final interview-prep.md document."""
    v = payload

    lines: list[str] = []
    lines.append(f"# Interview Prep — {company} ({role})")
    lines.append(f"\n**Date:** {prep_date}  ")
    lines.append(f"**Run ID:** {run_id}  ")
    lines.append(f"**Questions mapped:** {len(v.get('likely_questions') or [])}  ")
    lines.append(f"**Stories used:** {len(v.get('story_map') or [])}\n")
    lines.append("---\n")

    # Embed the cheat sheet at top for quick read
    cheat = (v.get("cheat_sheet_md") or "").strip()
    if cheat:
        lines.append("## Cheat Sheet (Read This Before the Call)\n")
        lines.append(cheat)
        lines.append("\n---\n")

    # Likely questions
    questions = v.get("likely_questions") or []
    if questions:
        lines.append("## Likely Questions\n")
        cat_icon = {
            "behavioral":  "[B]",
            "technical":   "[T]",
            "situational": "[S]",
            "cultural":    "[C]",
            "competency":  "[K]",
        }
        for i, q in enumerate(questions, 1):
            icon = cat_icon.get(q.get("category", ""), "[?]")
            lines.append(f"### {i}. {icon} {q.get('question', '')}")
            lines.append(f"*{q.get('why_likely', '')}*\n")

    # Story map
    story_map = v.get("story_map") or []
    if story_map:
        lines.append("## Story Map\n")
        for sm in story_map:
            headline = sm.get("headline") or sm.get("star_id") or "Story"
            lines.append(f"### {headline}")
            lines.append(f"**Category:** {sm.get('question_category', '')}")
            if sm.get("star_id"):
                lines.append(f"**Story ID:** {sm['star_id']}")
            for pt in sm.get("talking_points") or []:
                lines.append(f"- {pt}")
            if sm.get("template"):
                lines.append(f"\n*Template:* {sm['template']}")
            lines.append("")

    # Technical prep
    tech_prep = v.get("technical_prep") or []
    if tech_prep:
        lines.append("## Technical Watch-Outs\n")
        depth_tag = {"deep": "[!!]", "working": "[!]", "awareness": "[ ]"}
        for tp in tech_prep:
            tag = depth_tag.get(tp.get("depth_required", ""), "[?]")
            lines.append(f"### {tag} {tp.get('topic', '')}")
            lines.append(f"*Depth:* {tp.get('depth_required', '')}  ")
            lines.append(f"*Your angle:* {tp.get('your_angle', '')}\n")

    # Culture prep
    culture = v.get("culture_prep") or {}
    if culture:
        lines.append("## Culture Fit\n")
        lines.append(f"**Tone:** {culture.get('tone', '')}  ")
        lines.append(f"**Emphasize:** {culture.get('what_to_emphasize', '')}")
        for sig in culture.get("key_signals") or []:
            lines.append(f"- {sig}")
        lines.append("")

    # Questions to ask
    qthem = v.get("questions_for_them") or []
    if qthem:
        lines.append("## Questions to Ask Them\n")
        for qt in qthem:
            lines.append(f"- {qt}")
        lines.append("")

    # Warnings
    warnings = v.get("warnings") or []
    if warnings:
        lines.append("## Prep Notes\n")
        for w in warnings:
            lines.append(f"- {w}")
        lines.append("")

    lines.append("---\n")
    lines.append("*Generated by interview-prep agent (v3)*\n")
    return "\n".join(lines)


def run_interview_prep(
    *,
    company_slug: str,
) -> InterviewPrepResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("interview_prep.start", run_id=k.run_id, slug=company_slug)

    app_dir = k.applications_dir() / company_slug
    ja_path = app_dir / "Job_Analysis.md"
    if not ja_path.is_file():
        return InterviewPrepResult(False, k.run_id, company_slug,
                                   messages=[f"Job_Analysis.md not found: {ja_path}"])

    resume_path = app_dir / "resume-tailored.md"
    if not resume_path.is_file():
        return InterviewPrepResult(False, k.run_id, company_slug,
                                   messages=[f"resume-tailored.md not found: {resume_path}. "
                                             f"Run `career tailor --slug {company_slug}` first."])

    # --- Load inputs ----------------------------------------------------------
    ja_fm = _read_frontmatter(ja_path)
    company = ja_fm.get("company", company_slug)
    role = ja_fm.get("role", "")
    ats_score = ja_fm.get("ats_score") or ja_fm.get("score") or "unknown"
    jd_keywords = ja_fm.get("jd_keywords") or {}

    tailored_body = _strip_frontmatter(resume_path.read_text(encoding="utf-8"))

    # STAR stories
    stories_pointer = (k.user.raw.get("profile_pointers") or {}).get(
        "stories", "vault/200-Profile/stories"
    )
    stories_dir = (k.root / stories_pointer) if not Path(stories_pointer).is_absolute() \
        else Path(stories_pointer)
    star_stories = _load_star_stories(stories_dir)
    if star_stories:
        msgs.append(f"loaded {len(star_stories)} STAR stories from {stories_dir}")
    else:
        msgs.append("no STAR stories found — skill will generate templates from resume")

    # Company research
    research_notes = _load_research_notes(app_dir / "Company_Research.md")
    if "(no company" not in research_notes:
        msgs.append("loaded Company_Research.md for culture context")

    # ---- Step 1: interview-prep LLM skill ------------------------------------
    msgs.append("step 1: running interview-prep (Tier-2)")
    skill_res = run_skill(
        k, skill_name="interview-prep", step=1, agent="interview-prep",
        inputs={
            "company": company,
            "role": role,
            "ats_score": str(ats_score),
            "jd_keywords_json": json.dumps(jd_keywords, ensure_ascii=False),
            "tailored_resume_body": tailored_body[:2000],
            "star_stories_json": json.dumps(star_stories, ensure_ascii=False) if star_stories else "(none)",
            "company_research_notes": research_notes,
        },
    )
    total_cost += float(skill_res.get("cost_usd", 0.0))
    msgs.extend(skill_res.get("warnings") or [])

    if not skill_res.get("success"):
        return InterviewPrepResult(False, k.run_id, company_slug,
                                   messages=msgs + [f"interview-prep skill failed: {skill_res.get('message')}"],
                                   cost_usd=round(total_cost, 6))

    payload = (skill_res.get("data") or {}).get("payload") or {}
    likely_questions = payload.get("likely_questions") or []
    story_map = payload.get("story_map") or []
    msgs.append(f"interview-prep: {len(likely_questions)} questions, {len(story_map)} stories mapped")

    # ---- Write interview-prep.md --------------------------------------------
    prep_date = _dt.date.today().isoformat()
    prep_body = _render_prep_md(company, role, payload, k.run_id, prep_date)

    fm_dict = {
        "type": "interview_prep",
        "company": company,
        "role": role,
        "prep_date": prep_date,
        "question_count": len(likely_questions),
        "story_count": len(story_map),
        "run_id": k.run_id,
        "tags": ["interview-prep"],
    }
    doc = f"---\n{yaml.safe_dump(fm_dict, sort_keys=False, allow_unicode=True)}---\n\n"
    doc += prep_body

    prep_md_path = app_dir / "interview-prep.md"
    prep_path_str: str | None = None
    try:
        prep_md_path.write_text(doc, encoding="utf-8")
        prep_path_str = str(prep_md_path)
        msgs.append(f"wrote interview-prep.md ({len(doc)} bytes)")
    except OSError as e:
        msgs.append(f"could not write interview-prep.md: {e}")

    # ---- Step 2: update Job_Analysis frontmatter ----------------------------
    lock_key = f"app:{company_slug}"
    try:
        with acquire(k, lock_key, holder="interview-prep-agent"):
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            prior_runs = ja_fm.get("run_history") or []
            if not isinstance(prior_runs, list):
                prior_runs = []
            updates = {
                "interview_prep_date": prep_date,
                "interview_ready": True,
                "last_run_id": k.run_id,
                "run_history": prior_runs + [{
                    "run_id":          k.run_id,
                    "agent":           "interview-prep",
                    "started_at":      ts,
                    "ended_at":        ts,
                    "status":          "ok",
                    "question_count":  len(likely_questions),
                    "story_count":     len(story_map),
                    "cost_usd":        round(total_cost, 6),
                }],
            }
            if prep_path_str:
                updates["interview_prep_path"] = prep_path_str

            fm_res, _env = run_script(
                k, script="frontmatter_set",
                payload={"path": str(ja_path), "updates": updates},
                skill_name="frontmatter-set", step=2, agent="interview-prep",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        msgs.append(f"lock held: {e}")

    log.info("interview_prep.done", run_id=k.run_id, slug=company_slug,
             questions=len(likely_questions), cost_usd=round(total_cost, 6))

    return InterviewPrepResult(
        success=True,
        run_id=k.run_id,
        company_slug=company_slug,
        question_count=len(likely_questions),
        story_count=len(story_map),
        prep_path=prep_path_str,
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
