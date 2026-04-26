"""agents.evaluate.agent — ATS evaluation loop with optional re-tailor.

Skill chain (v3, per ARCHITECTURE_v3_BLUEPRINT §7):
  step 0  load-context        (deterministic)  inline (read Job_Analysis + tailored)
  step 1  ats-keyword-score   (deterministic)  bin/ats_keyword_score.py — Tier-0
  step 2  ats-score           (LLM tier1)      via bin/run_skill.py — only if Tier-0
                                               score is BORDERLINE/FAIL (saves tokens)
  step 3  ats-report          (deterministic)  inline write of ats-report.md
  step 4  frontmatter-set     (deterministic)  Job_Analysis status/ats_score/cycles
  step 5+ optional re-tailor  (delegated)      run_tailor() with advice as guidance
                                               (loops back to step 1 until PASS or
                                                max_cycles reached)

Inputs:
  company_slug   str   identifies vault/300-Applications/<slug>/
  max_cycles     int   max evaluate→tailor cycles before giving up (default 3)
  skip_llm       bool  if True, run only the Tier-0 keyword scorer (no Tier-1 LLM)
  no_retailor    bool  if True, evaluate once and stop — never re-tailor on FAIL

Outputs:
  vault/300-Applications/<slug>/ats-report.md  — human-readable summary
  Job_Analysis.md frontmatter updated:
    status, ats_score, ats_verdict, ats_cycles, last_run_id, run_history++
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
class EvaluateResult:
    success: bool
    run_id: str
    company_slug: str | None
    verdict: str | None = None            # PASS | BORDERLINE | FAIL
    score: float = 0.0                    # final score (semantic if available, else deterministic)
    deterministic_score: float = 0.0
    semantic_score: float | None = None
    cycles: int = 0                       # how many evaluate cycles ran
    retailor_count: int = 0               # how many times we re-tailored
    ats_report_path: str | None = None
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


def _verdict_from_score(score: float, pass_at: float = 85.0, borderline_at: float = 60.0) -> str:
    if score >= pass_at:
        return "PASS"
    if score >= borderline_at:
        return "BORDERLINE"
    return "FAIL"


def _format_ats_report(
    *,
    company: str,
    role: str,
    cycle: int,
    deterministic: dict,
    semantic: dict | None,
    final_verdict: str,
    final_score: float,
    run_id: str,
) -> str:
    """Build the ats-report.md body. Plain Markdown, no frontmatter (the file is
    a side-output, not vault-canonical state — Job_Analysis frontmatter holds
    the durable score)."""
    ts = _dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = []
    lines.append(f"# ATS Evaluation — {company or '(unknown company)'} / {role or '(unknown role)'}")
    lines.append("")
    lines.append(f"_Run `{run_id}` · cycle {cycle} · generated {ts}_")
    lines.append("")
    lines.append(f"**Final verdict:** **{final_verdict}**  (score: **{final_score:.1f}/100**)")
    lines.append("")
    lines.append("## Tier-0 — deterministic keyword overlap")
    lines.append("")
    lines.append(f"- Score:   **{deterministic.get('score', 0):.1f}/100**")
    lines.append(f"- Verdict: **{deterministic.get('verdict', '?')}**")
    matched_all = (deterministic.get("matched") or {}).get("all") or []
    missing_all = (deterministic.get("missing") or {}).get("all") or []
    miss_hp = deterministic.get("missing_high_prio") or []
    lines.append(f"- Matched: {len(matched_all)}  ·  Missing: {len(missing_all)}  ·  Missing high-priority: {len(miss_hp)}")
    if matched_all:
        lines.append("")
        lines.append("**Matched keywords:** " + ", ".join(sorted(matched_all, key=str.lower)[:30]) +
                     (" …" if len(matched_all) > 30 else ""))
    if missing_all:
        lines.append("")
        lines.append("**Missing keywords:** " + ", ".join(sorted(missing_all, key=str.lower)[:30]) +
                     (" …" if len(missing_all) > 30 else ""))
    if miss_hp:
        lines.append("")
        lines.append("**Missing high-priority (must_haves + certifications):** " +
                     ", ".join(sorted(miss_hp, key=str.lower)))

    if semantic:
        lines.append("")
        lines.append("## Tier-1 — semantic recovery pass (LLM)")
        lines.append("")
        lines.append(f"- Semantic score: **{semantic.get('semantic_score', 0)}/100**")
        lines.append(f"- Verdict: **{semantic.get('verdict', '?')}**")

        recovered = semantic.get("recovered") or []
        if recovered:
            lines.append("")
            lines.append("### Recovered keywords (synonym/concept matches)")
            for r in recovered:
                kw = r.get("keyword", "?")
                ev = (r.get("evidence") or "").strip()
                lines.append(f"- **{kw}** — evidence: _{ev}_")

        still = semantic.get("still_missing") or []
        if still:
            lines.append("")
            lines.append("### Still missing")
            for s in still:
                kw = s.get("keyword", "?")
                pri = s.get("priority", "?")
                fr = s.get("fabrication_risk", "?")
                lines.append(f"- **{kw}**  ·  priority: {pri}  ·  fabrication-risk: {fr}")

        advice = semantic.get("advice") or []
        if advice:
            lines.append("")
            lines.append("### Advice for next tailor cycle")
            for a in advice:
                act = a.get("action", "?")
                tgt = a.get("target", "?")
                why = (a.get("why") or "").strip()
                lines.append(f"- **{act}** `{tgt}` — {why}")

        notes = (semantic.get("notes") or "").strip()
        if notes:
            lines.append("")
            lines.append("### Notes")
            lines.append("")
            lines.append(notes)
    else:
        lines.append("")
        lines.append("## Tier-1 — semantic recovery pass")
        lines.append("")
        lines.append("_Skipped — Tier-0 verdict was PASS, or `--skip-llm` was set._")

    lines.append("")
    return "\n".join(lines)


def _summarize_advice(semantic: dict | None) -> list[str]:
    """Compress LLM advice into short strings for run_history / log lines."""
    if not semantic:
        return []
    out: list[str] = []
    for a in (semantic.get("advice") or [])[:6]:
        act = a.get("action", "?")
        tgt = a.get("target", "?")
        out.append(f"{act} -> {tgt}")
    return out


# ---------------------------------------------------------------------------
# Single-pass evaluation (Tier-0 + optional Tier-1)
# ---------------------------------------------------------------------------
def _run_one_evaluation(
    *,
    k: Kernel,
    cycle: int,
    company: str,
    role: str,
    ja_path: Path,
    resume_path: Path,
    jd_keywords: dict,
    skip_llm: bool,
) -> tuple[dict, dict | None, float, list[str]]:
    """Run Tier-0 (always) and Tier-1 (if needed and not skipped).

    Returns (deterministic_payload, semantic_payload_or_None, cost_usd, messages).
    """
    msgs: list[str] = []
    cost = 0.0

    # ----- Tier-0: deterministic keyword overlap (bin/ats_keyword_score.py) ----
    # Step number is offset by cycle so successive cycles don't collide on disk.
    base_step = 1 + (cycle * 10)
    det_res, _env = run_script(
        k, script="ats_keyword_score",
        payload={
            "resume_path": str(resume_path),
            "job_analysis_path": str(ja_path),
        },
        skill_name="ats-keyword-score", step=base_step, agent="evaluate",
    )
    if not det_res.get("success"):
        msgs.append(f"ats_keyword_score failed: {det_res.get('message')}")
        return ({}, None, cost, msgs)
    det = det_res.get("data") or {}
    msgs.append(det_res.get("message", ""))

    det_score = float(det.get("score") or 0.0)
    det_verdict = det.get("verdict") or "FAIL"

    # ----- Tier-1: only if Tier-0 needs help -----------------------------------
    semantic: dict | None = None
    if det_verdict == "PASS":
        msgs.append("ats-score (Tier-1) skipped — Tier-0 PASS, no LLM needed")
    elif skip_llm:
        msgs.append("ats-score (Tier-1) skipped — --skip-llm set")
    else:
        sem_res = run_skill(
            k, skill_name="ats-score", step=base_step + 1, agent="evaluate",
            inputs={
                "company": company,
                "role": role,
                "deterministic_score": det_score,
                "deterministic_verdict": det_verdict,
                "deterministic_matched_json": json.dumps(det.get("matched") or {}, indent=2),
                "deterministic_missing_json": json.dumps(det.get("missing") or {}, indent=2),
                "jd_keywords_json": json.dumps(jd_keywords, indent=2),
                "resume_body": _strip_frontmatter(resume_path.read_text(encoding="utf-8")),
            },
        )
        cost += float(sem_res.get("cost_usd", 0.0))
        msgs.extend(sem_res.get("warnings") or [])
        if not sem_res.get("success"):
            msgs.append(f"ats-score warning: {sem_res.get('message')}")
        else:
            semantic = (sem_res.get("data") or {}).get("payload") or None

            # ----- Tier-1 verify-output (non-blocking) -------------------
            try:
                new_score = float((semantic or {}).get("semantic_score") or 0.0)
                vo_res = run_skill(
                    k, skill_name="verify-output", step=base_step + 2, agent="evaluate",
                    inputs={
                        "skill_name": "ats-score",
                        "agent_name": "evaluate",
                        "intent": (
                            f"ats-score produces a semantic score 0-100 and verdict "
                            f"(PASS/BORDERLINE/FAIL) for '{role}' at '{company}'"
                        ),
                        "before_snapshot_json": json.dumps({"cycle": cycle}),
                        "after_snapshot_json": json.dumps({
                            "ats_score": round(new_score, 1),
                            "verdict": (semantic or {}).get("verdict"),
                            "in_range": 0.0 <= new_score <= 100.0,
                        }),
                        "output_payload_json": json.dumps(semantic or {}),
                    },
                )
                cost += float(vo_res.get("cost_usd", 0.0))
                if vo_res.get("success"):
                    vo_p = (vo_res.get("data") or {}).get("payload") or {}
                    vo_verdict = vo_p.get("verdict") or "pass"
                    if vo_verdict != "pass":
                        msgs.append(
                            f"verify-output ats-score: {vo_verdict} — "
                            f"{vo_p.get('notes', '')}"
                        )
            except Exception as vo_exc:
                msgs.append(f"verify-output skipped: {vo_exc}")

    return (det, semantic, cost, msgs)


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------
def run_evaluate(
    *,
    company_slug: str,
    max_cycles: int = 3,
    skip_llm: bool = False,
    no_retailor: bool = False,
) -> EvaluateResult:
    """Score the tailored resume against the JD; loop back through tailor on FAIL.

    The loop terminates as soon as a cycle reaches PASS, or after `max_cycles`
    cycles, whichever comes first. Each cycle re-reads `resume-tailored.md`
    from disk, so the tailor agent's most recent output is always what gets
    scored next.
    """
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("evaluate.start", run_id=k.run_id, slug=company_slug,
             max_cycles=max_cycles, skip_llm=skip_llm, no_retailor=no_retailor)

    # Resolve paths
    app_dir = k.applications_dir() / company_slug
    ja_path = app_dir / "Job_Analysis.md"
    resume_path = app_dir / "resume-tailored.md"
    report_path = app_dir / "ats-report.md"

    if not ja_path.is_file():
        return EvaluateResult(False, k.run_id, company_slug,
                              messages=[f"Job_Analysis.md not found: {ja_path}. "
                                        f"Did you run `career intake` first?"])
    if not resume_path.is_file():
        return EvaluateResult(False, k.run_id, company_slug,
                              messages=[f"resume-tailored.md not found: {resume_path}. "
                                        f"Run `career tailor --slug {company_slug}` first."])

    ja_fm = _read_frontmatter(ja_path)
    company = ja_fm.get("company", "")
    role = ja_fm.get("role", "")
    jd_keywords = ja_fm.get("jd_keywords") or {}
    if not jd_keywords:
        return EvaluateResult(False, k.run_id, company_slug,
                              messages=[f"Job_Analysis.md has no jd_keywords frontmatter — "
                                        f"re-run intake without --skip-llm so the LLM "
                                        f"keyword extractor can populate it."])

    lock_key = f"app:{company_slug}"
    last_det: dict = {}
    last_sem: dict | None = None
    last_advice_lines: list[str] = []
    cycle = 0
    retailor_count = 0
    final_verdict = "FAIL"
    final_score = 0.0

    # ---- First evaluation (lock held briefly) -----------------------------
    # Note: we deliberately drop the lock between cycles so run_tailor can
    # acquire it. Cross-cycle lock holding would deadlock on re-tailor.
    try:
        with acquire(k, lock_key, holder="evaluate-agent"):
            cycle += 1
            msgs.append(f"--- evaluate cycle {cycle}/{max_cycles} ---")
            det, sem, cycle_cost, cycle_msgs = _run_one_evaluation(
                k=k, cycle=cycle - 1,
                company=company, role=role,
                ja_path=ja_path, resume_path=resume_path,
                jd_keywords=jd_keywords, skip_llm=skip_llm,
            )
            total_cost += cycle_cost
            msgs.extend(cycle_msgs)
            last_det = det
            last_sem = sem
            if not det:
                final_verdict = "FAIL"
                final_score = 0.0
            else:
                if sem:
                    final_verdict = sem.get("verdict") or _verdict_from_score(
                        float(sem.get("semantic_score") or 0.0))
                    final_score = float(sem.get("semantic_score") or 0.0)
                else:
                    final_verdict = det.get("verdict") or "FAIL"
                    final_score = float(det.get("score") or 0.0)
                last_advice_lines = _summarize_advice(sem)
    except LockHeld as e:
        log.error("evaluate.lock_held", run_id=k.run_id, error=str(e))
        return EvaluateResult(False, k.run_id, company_slug,
                              messages=[str(e)], cost_usd=round(total_cost, 6))

    # Decide whether to enter the re-tailor loop.
    if final_verdict == "PASS":
        msgs.append(f"PASS reached on cycle {cycle} — stopping.")
    elif final_verdict == "BORDERLINE":
        # Treat BORDERLINE as good-enough by default — re-tailoring rarely
        # helps from this band and burns tokens. User can force more by
        # raising thresholds or re-running intake.
        msgs.append("BORDERLINE — accepted (re-tailoring rarely helps from this band).")
    elif no_retailor:
        msgs.append("--no-retailor set — stopping after one cycle.")
    elif not last_det:
        msgs.append("Tier-0 scoring failed — cannot re-tailor without a baseline.")
    elif cycle >= max_cycles:
        msgs.append(f"Reached max_cycles={max_cycles} without PASS — stopping.")

    # ---- Re-tailor loop (lock released) ------------------------------------
    # If the in-lock loop bailed because of a FAIL with cycles remaining, we
    # land here. Continue cycling: tailor → re-acquire lock → evaluate again.
    while (not no_retailor) and final_verdict == "FAIL" and cycle < max_cycles:
        try:
            from agents.tailor.agent import run_tailor
        except ImportError as e:
            msgs.append(f"could not import tailor agent: {e}")
            break

        retailor_count += 1
        msgs.append(f"  retailor #{retailor_count}: invoking run_tailor(slug={company_slug!r})")
        tailor_res = run_tailor(company_slug=company_slug)
        total_cost += float(getattr(tailor_res, "cost_usd", 0.0) or 0.0)
        if not tailor_res.success:
            msgs.append(f"  retailor failed: {'; '.join(tailor_res.messages[:2])}")
            break
        msgs.append(f"  retailor ok: kept={tailor_res.bullets_kept} "
                    f"rewrit={tailor_res.bullets_rewrit} dropped={tailor_res.bullets_dropped}")

        # Score the freshly tailored resume.
        try:
            with acquire(k, lock_key, holder="evaluate-agent"):
                cycle += 1
                msgs.append(f"--- evaluate cycle {cycle}/{max_cycles} (post-retailor) ---")
                det, sem, cycle_cost, cycle_msgs = _run_one_evaluation(
                    k=k, cycle=cycle - 1,
                    company=company, role=role,
                    ja_path=ja_path, resume_path=resume_path,
                    jd_keywords=jd_keywords, skip_llm=skip_llm,
                )
                total_cost += cycle_cost
                msgs.extend(cycle_msgs)
                last_det = det
                last_sem = sem
                if not det:
                    final_verdict = "FAIL"
                    final_score = 0.0
                    break
                if sem:
                    final_verdict = sem.get("verdict") or _verdict_from_score(
                        float(sem.get("semantic_score") or 0.0))
                    final_score = float(sem.get("semantic_score") or 0.0)
                else:
                    final_verdict = det.get("verdict") or "FAIL"
                    final_score = float(det.get("score") or 0.0)
                last_advice_lines = _summarize_advice(sem)
                if final_verdict in ("PASS", "BORDERLINE"):
                    break
        except LockHeld as e:
            msgs.append(f"could not re-acquire lock for cycle {cycle}: {e}")
            break

    # ---- Write ats-report.md (final cycle only) -----------------------------
    if last_det:
        try:
            report_body = _format_ats_report(
                company=company, role=role, cycle=cycle,
                deterministic=last_det, semantic=last_sem,
                final_verdict=final_verdict, final_score=final_score,
                run_id=k.run_id,
            )
            report_path.write_text(report_body, encoding="utf-8")
            msgs.append(f"wrote ats-report.md ({len(report_body)} bytes)")
        except OSError as e:
            msgs.append(f"failed to write ats-report.md: {e}")
            report_path = None  # type: ignore[assignment]
    else:
        msgs.append("skipping ats-report.md (no deterministic data)")
        report_path = None  # type: ignore[assignment]

    # ---- Update Job_Analysis frontmatter ------------------------------------
    try:
        with acquire(k, lock_key, holder="evaluate-agent"):
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            prior_runs = ja_fm.get("run_history") or []
            if not isinstance(prior_runs, list):
                prior_runs = []

            status_emoji = {
                "PASS": "🎯 Evaluated",
                "BORDERLINE": "🎯 Evaluated",
                "FAIL": "⚠️ Needs Tailoring",
            }.get(final_verdict, "🎯 Evaluated")

            updates = {
                "status": status_emoji,
                "ats_score": round(final_score, 1),
                "ats_verdict": final_verdict,
                "ats_cycles": int(ja_fm.get("ats_cycles") or 0) + cycle,
                "last_run_id": k.run_id,
                "ats_report": str(report_path) if report_path else "",
                "run_history": prior_runs + [{
                    "run_id":     k.run_id,
                    "agent":      "evaluate",
                    "started_at": ts,
                    "ended_at":   ts,
                    "status":     "ok" if last_det else "error",
                    "verdict":    final_verdict,
                    "score":      round(final_score, 1),
                    "cycles":     cycle,
                    "retailored": retailor_count,
                    "cost_usd":   round(total_cost, 6),
                }],
            }
            fm_res, _env = run_script(
                k, script="frontmatter_set",
                payload={"path": str(ja_path), "updates": updates},
                skill_name="frontmatter-set", step=99, agent="evaluate",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        msgs.append(f"frontmatter-set: lock held: {e}")

    log.info("evaluate.done", run_id=k.run_id, slug=company_slug,
             verdict=final_verdict, score=final_score, cycles=cycle,
             retailored=retailor_count, cost_usd=round(total_cost, 6))

    return EvaluateResult(
        success=bool(last_det),
        run_id=k.run_id,
        company_slug=company_slug,
        verdict=final_verdict,
        score=round(final_score, 1),
        deterministic_score=round(float((last_det or {}).get("score") or 0.0), 1),
        semantic_score=(round(float(last_sem.get("semantic_score") or 0.0), 1)
                        if last_sem else None),
        cycles=cycle,
        retailor_count=retailor_count,
        ats_report_path=str(report_path) if report_path else None,
        job_analysis_path=str(ja_path),
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
