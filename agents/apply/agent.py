"""agents.apply.agent — Full end-to-end application pipeline.

Skill chain (v3, per ARCHITECTURE_v3_BLUEPRINT §7):
  step 0  (optional) intake            run_intake() if no slug supplied
  step 1  go-no-go check               read verdict from Job_Analysis (set by intake)
  step 2  tailor                        run_tailor()
  step 3  evaluate                      run_evaluate() — ATS scoring loop
  step 4  cover-letter-write   (LLM t2) via run_skill(); writes cover-letter.md
  step 5  package-application           bin/package_application.py — zip folder

Flags:
  jd_text          str | None  raw JD (triggers intake); mutually exclusive with company_slug
  company_slug     str | None  use existing intaked application (skip intake)
  source           str         intake source label (default "Unknown")
  url              str | None  JD URL for intake
  no_cover_letter  bool        skip step 4 (cover-letter-write)
  no_package       bool        skip step 5 (package_application)
  skip_llm         bool        propagate --skip-llm to intake + evaluate
  max_eval_cycles  int         max evaluate→tailor cycles (default 3)
  force_intake     bool        bypass salary gate in intake

Exit / result codes:
  success=True, stage="done"         → 0  full pipeline completed
  success=False, stage="no-go"       → 2  skills-check Hard Pass — not worth applying
  success=False, stage="eval-fail"   → 3  evaluate never reached PASS/BORDERLINE
  success=False, stage="error"       → 1  unexpected error

Outputs (written to vault/300-Applications/<slug>/):
  cover-letter.md         (if not no_cover_letter)
  <slug>_application_<date>.zip  (if not no_package)
  Job_Analysis.md frontmatter: status → 📦 Ready to Apply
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


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------
@dataclass
class ApplyResult:
    success: bool
    run_id: str
    company_slug: str | None
    stage: str = "pending"        # pending | intake | no-go | tailor | evaluate | cover-letter | package | done
    verdict: str | None = None    # PASS | BORDERLINE | FAIL | None (no-go short-circuit)
    ats_score: float = 0.0
    cover_letter_path: str | None = None
    zip_path: str | None = None
    job_analysis_path: str | None = None
    cost_usd: float = 0.0
    messages: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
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


def _read_star_stories(k: Kernel) -> list[dict]:
    """Load STAR story seeds from vault/200-Profile/ if they exist."""
    stories: list[dict] = []
    stories_dir = k.vault_dir() / "200-Profile" / "STAR_Stories"
    if not stories_dir.is_dir():
        return stories
    for p in sorted(stories_dir.glob("*.md"))[:10]:  # cap at 10 to stay within token budget
        fm = _read_frontmatter(p)
        if fm:
            stories.append({
                "title": fm.get("title") or p.stem,
                "context": fm.get("context") or fm.get("situation") or "",
                "result": fm.get("result") or fm.get("outcome") or "",
                "tags": fm.get("tags") or [],
            })
    return stories


def _read_company_research(app_dir: Path) -> str:
    """Return company research text if it exists in the application folder."""
    for candidate in ["Company_Research.md", "company-research.md", "Research.md"]:
        p = app_dir / candidate
        if p.is_file():
            return _strip_frontmatter(p.read_text(encoding="utf-8")).strip()
    return ""


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------
def run_apply(
    *,
    jd_text: str | None = None,
    company_slug: str | None = None,
    source: str = "Unknown",
    url: str | None = None,
    no_cover_letter: bool = False,
    no_package: bool = False,
    skip_llm: bool = False,
    max_eval_cycles: int = 3,
    force_intake: bool = False,
) -> ApplyResult:
    """Run the full apply pipeline for one job."""
    if not jd_text and not company_slug:
        return ApplyResult(
            False, "none", None, stage="error",
            messages=["Either jd_text or company_slug must be provided."],
        )

    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    slug = company_slug

    log.info("apply.start", run_id=k.run_id, slug=slug, has_jd=bool(jd_text),
             no_cover_letter=no_cover_letter, no_package=no_package,
             skip_llm=skip_llm, max_eval_cycles=max_eval_cycles)

    # ---- Step 0: intake (if raw JD provided) --------------------------------
    if jd_text:
        msgs.append("--- step 0: intake ---")
        from agents.intake.agent import run_intake
        intake_res = run_intake(
            jd_text=jd_text,
            source=source,
            url=url,
            force=force_intake,
            skip_llm=skip_llm,
        )
        total_cost += float(intake_res.cost_usd or 0.0)
        if intake_res.salary_gate_triggered:
            msgs.append("intake: salary gate triggered — aborting")
            msgs.extend(intake_res.messages[:3])
            return ApplyResult(False, k.run_id, None, stage="no-go",
                               messages=msgs, cost_usd=round(total_cost, 6))
        if not intake_res.success:
            msgs.append(f"intake failed: {'; '.join(intake_res.messages[:2])}")
            return ApplyResult(False, k.run_id, None, stage="error",
                               messages=msgs, cost_usd=round(total_cost, 6))
        slug = intake_res.company_slug
        msgs.append(f"intake ok: slug={slug!r}, verdict={intake_res.verdict}, "
                    f"match={intake_res.match_score}")

    assert slug, "slug must be set by this point"

    # ---- Step 1: Go/No-Go check (read existing Job_Analysis verdict) --------
    app_dir = k.applications_dir() / slug
    ja_path = app_dir / "Job_Analysis.md"
    if not ja_path.is_file():
        return ApplyResult(False, k.run_id, slug, stage="error",
                           messages=[f"Job_Analysis.md not found: {ja_path}. "
                                     f"Did you run `career intake` first?"],
                           cost_usd=round(total_cost, 6))

    ja_fm = _read_frontmatter(ja_path)
    go_no_go_verdict = ja_fm.get("go_no_go_verdict") or ja_fm.get("verdict") or "Green"

    if go_no_go_verdict == "Hard Pass":
        rationale = ja_fm.get("go_no_go_rationale") or "skills-check returned Hard Pass"
        msgs.append(f"step 1: Hard Pass — {rationale}")
        return ApplyResult(False, k.run_id, slug, stage="no-go",
                           messages=msgs, job_analysis_path=str(ja_path),
                           cost_usd=round(total_cost, 6))

    msgs.append(f"step 1: go/no-go = {go_no_go_verdict} → proceeding")

    # ---- Step 2: tailor -----------------------------------------------------
    msgs.append("--- step 2: tailor ---")
    from agents.tailor.agent import run_tailor
    tailor_res = run_tailor(company_slug=slug, skip_rewrite=skip_llm)
    total_cost += float(tailor_res.cost_usd or 0.0)
    if not tailor_res.success:
        msgs.append(f"tailor failed: {'; '.join(tailor_res.messages[:2])}")
        return ApplyResult(False, k.run_id, slug, stage="tailor",
                           messages=msgs, job_analysis_path=str(ja_path),
                           cost_usd=round(total_cost, 6))
    msgs.append(f"tailor ok: kept={tailor_res.bullets_kept} "
                f"rewrit={tailor_res.bullets_rewrit} dropped={tailor_res.bullets_dropped}")

    # ---- Step 3: evaluate ---------------------------------------------------
    msgs.append("--- step 3: evaluate ---")
    from agents.evaluate.agent import run_evaluate
    eval_res = run_evaluate(
        company_slug=slug,
        max_cycles=max_eval_cycles,
        skip_llm=skip_llm,
        no_retailor=skip_llm,          # when --skip-llm, one-shot evaluate
    )
    total_cost += float(eval_res.cost_usd or 0.0)
    if not eval_res.success:
        msgs.append(f"evaluate failed: {'; '.join(eval_res.messages[:2])}")
        return ApplyResult(False, k.run_id, slug, stage="evaluate",
                           messages=msgs, job_analysis_path=str(ja_path),
                           cost_usd=round(total_cost, 6))

    verdict = eval_res.verdict or "FAIL"
    msgs.append(f"evaluate ok: {verdict} score={eval_res.score}/100 "
                f"cycles={eval_res.cycles}")

    if verdict == "FAIL":
        msgs.append("evaluate FAIL — pipeline stopping (resume needs manual review)")
        return ApplyResult(False, k.run_id, slug, stage="eval-fail",
                           verdict=verdict, ats_score=eval_res.score,
                           messages=msgs, job_analysis_path=str(ja_path),
                           cost_usd=round(total_cost, 6))

    # ---- Step 4: cover-letter-write -----------------------------------------
    cover_letter_path: str | None = None
    if no_cover_letter:
        msgs.append("--- step 4: cover-letter-write skipped (--no-cover-letter) ---")
    else:
        msgs.append("--- step 4: cover-letter-write ---")

        # Gather inputs
        company = ja_fm.get("company", "")
        role = ja_fm.get("role", "")
        jd_keywords = ja_fm.get("jd_keywords") or {}
        jd_summary = (ja_fm.get("jd_summary") or "").strip()
        if not jd_summary:
            # Fall back to first non-empty paragraph of the JD body
            body = _strip_frontmatter(ja_path.read_text(encoding="utf-8"))
            paras = [p.strip() for p in body.split("\n\n") if p.strip()]
            jd_summary = paras[0][:600] if paras else "(no JD summary available)"

        resume_path = app_dir / "resume-tailored.md"
        resume_body = ""
        if resume_path.is_file():
            resume_body = _strip_frontmatter(resume_path.read_text(encoding="utf-8"))

        company_research = _read_company_research(app_dir)
        star_stories = _read_star_stories(k)

        # User persona from user.yaml
        user_career = k.user.raw.get("career") or {}
        persona = user_career.get("persona") or "Stabilizer"
        user_name = k.user.name or "Applicant"

        # Tone hint: enterprise by default; startup if company research mentions
        # "series", "seed", "startup", "early-stage"
        tone_hint = "enterprise"
        if company_research:
            if re.search(r"\b(series [abc]|seed|startup|early.stage|pre.ipo)\b",
                         company_research, re.I):
                tone_hint = "startup"
            elif re.search(r"\b(growth.stage|scale.up|series [de]|post.ipo)\b",
                           company_research, re.I):
                tone_hint = "growth-stage"

        cl_res = run_skill(
            k, skill_name="cover-letter-write", step=40, agent="apply",
            inputs={
                "company": company,
                "role": role,
                "user_name": user_name,
                "persona": persona,
                "tone_hint": tone_hint,
                "jd_summary": jd_summary,
                "jd_keywords_json": json.dumps(jd_keywords, indent=2),
                "tailored_resume_body": resume_body,
                "company_research": company_research or "(none provided)",
                "star_stories_json": json.dumps(star_stories, indent=2),
            },
        )
        total_cost += float(cl_res.get("cost_usd", 0.0))
        msgs.extend(cl_res.get("warnings") or [])

        if not cl_res.get("success"):
            msgs.append(f"cover-letter-write warning: {cl_res.get('message')} "
                        f"— continuing without cover letter")
        else:
            payload = (cl_res.get("data") or {}).get("payload") or {}
            body_text = payload.get("cover_letter_body") or ""
            tone_used = payload.get("tone") or "enterprise"
            anchor_stories = payload.get("anchor_stories") or []
            word_count = payload.get("word_count") or 0
            # wc-check: warn if outside 250-420 word target range
            if word_count and word_count < 250:
                msgs.append(f"cover-letter wc-check: {word_count}w is below 250 — "
                            f"real LLM should produce 280-380w; mock output expected")
            elif word_count and word_count > 420:
                msgs.append(f"cover-letter wc-check: {word_count}w exceeds 420 — "
                            f"consider trimming")

            if body_text:
                # Write cover-letter.md with frontmatter
                cl_fm = {
                    "type": "cover_letter",
                    "company": company,
                    "role": role,
                    "tone": tone_used,
                    "word_count": word_count,
                    "anchor_stories": anchor_stories,
                    "created_date": _dt.date.today().isoformat(),
                    "run_id": k.run_id,
                    "tags": ["cover_letter"],
                }
                cl_out = f"---\n{yaml.safe_dump(cl_fm, sort_keys=False, allow_unicode=True)}---\n\n"
                cl_out += body_text.strip() + "\n"

                cl_path = app_dir / "cover-letter.md"
                cl_path.write_text(cl_out, encoding="utf-8")
                cover_letter_path = str(cl_path)
                msgs.append(f"cover-letter-write ok: tone={tone_used} "
                             f"words={word_count} stories={anchor_stories} "
                             f"→ cover-letter.md")
            else:
                msgs.append("cover-letter-write: empty body returned — skipping write")

    # ---- Step 5: package-application ----------------------------------------
    zip_path_str: str | None = None
    if no_package:
        msgs.append("--- step 5: package-application skipped (--no-package) ---")
    else:
        msgs.append("--- step 5: package-application ---")
        pkg_res, _env = run_script(
            k, script="package_application",
            payload={"company_slug": slug},
            skill_name="package-application", step=50, agent="apply",
        )
        if not pkg_res.get("success"):
            msgs.append(f"package-application warning: {pkg_res.get('message')} "
                        f"— zip not created")
        else:
            zip_path_str = (pkg_res.get("data") or {}).get("zip_path")
            files_in = (pkg_res.get("data") or {}).get("files_included") or []
            msgs.append(f"package ok: {len(files_in)} files → {zip_path_str}")

    # ---- Step 6: update Job_Analysis frontmatter ----------------------------
    lock_key = f"app:{slug}"
    try:
        with acquire(k, lock_key, holder="apply-agent"):
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            prior_runs = ja_fm.get("run_history") or []
            if not isinstance(prior_runs, list):
                prior_runs = []
            updates = {
                "status": "📦 Ready to Apply",
                "last_run_id": k.run_id,
                "run_history": prior_runs + [{
                    "run_id":     k.run_id,
                    "agent":      "apply",
                    "started_at": ts,
                    "ended_at":   ts,
                    "status":     "ok",
                    "verdict":    verdict,
                    "ats_score":  round(eval_res.score, 1),
                    "cover_letter": bool(cover_letter_path),
                    "packaged":   bool(zip_path_str),
                    "cost_usd":   round(total_cost, 6),
                }],
            }
            if cover_letter_path:
                updates["cover_letter_path"] = cover_letter_path
            if zip_path_str:
                updates["zip_path"] = zip_path_str

            fm_res, _fenv = run_script(
                k, script="frontmatter_set",
                payload={"path": str(ja_path), "updates": updates},
                skill_name="frontmatter-set", step=60, agent="apply",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        msgs.append(f"frontmatter-set: lock held: {e}")

    log.info("apply.done", run_id=k.run_id, slug=slug,
             verdict=verdict, ats_score=eval_res.score,
             cover_letter=bool(cover_letter_path),
             packaged=bool(zip_path_str),
             cost_usd=round(total_cost, 6))

    return ApplyResult(
        success=True,
        run_id=k.run_id,
        company_slug=slug,
        stage="done",
        verdict=verdict,
        ats_score=round(eval_res.score, 1),
        cover_letter_path=cover_letter_path,
        zip_path=zip_path_str,
        job_analysis_path=str(ja_path),
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
