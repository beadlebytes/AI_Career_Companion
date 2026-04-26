"""agents.outcome.agent — Natural-language outcome → Job_Analysis frontmatter update.

Skill chain (v3):
  step 1  outcome-process   (LLM tier1)  parse NL message → structured updates
  step 2  frontmatter-set   (script)     persist updates to Job_Analysis.md

Inputs:
  company_slug     str   identifies vault/300-Applications/<slug>/
  outcome_message  str   free-text: "got phone screen Tuesday 2pm", "rejected", etc.

Outputs:
  Job_Analysis.md frontmatter updated: status, interview_date, follow_up_date, etc.
  OutcomeResult.suggest_interview_prep flag — caller can surface interview-prep offer.
"""
from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from runtime.kernel import load_kernel, Kernel
from runtime.lockfile import acquire, LockHeld
from runtime.logger import get_logger
from agents._runner import run_script, run_skill


@dataclass
class OutcomeResult:
    success: bool
    run_id: str
    company_slug: str | None
    new_status: str | None = None
    interview_date: str | None = None
    follow_up_date: str | None = None
    suggest_interview_prep: bool = False
    confidence: str = "high"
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


def run_outcome(
    *,
    company_slug: str,
    outcome_message: str,
) -> OutcomeResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0

    log.info("outcome.start", run_id=k.run_id, slug=company_slug,
             message_len=len(outcome_message))

    app_dir = k.applications_dir() / company_slug
    ja_path = app_dir / "Job_Analysis.md"
    if not ja_path.is_file():
        return OutcomeResult(False, k.run_id, company_slug,
                             messages=[f"Job_Analysis.md not found: {ja_path}"])

    ja_fm = _read_frontmatter(ja_path)
    company = ja_fm.get("company", "")
    role = ja_fm.get("role", "")
    current_status = ja_fm.get("status", "")
    current_date = _dt.date.today().isoformat()

    # ---- Step 1: outcome-process LLM ----------------------------------------
    skill_res = run_skill(
        k, skill_name="outcome-process", step=1, agent="outcome",
        inputs={
            "current_date": current_date,
            "company": company,
            "role": role,
            "current_status": current_status,
            "outcome_message": outcome_message,
        },
    )
    total_cost += float(skill_res.get("cost_usd", 0.0))
    msgs.extend(skill_res.get("warnings") or [])

    if not skill_res.get("success"):
        return OutcomeResult(False, k.run_id, company_slug,
                             messages=msgs + [f"outcome-process failed: {skill_res.get('message')}"],
                             cost_usd=round(total_cost, 6))

    payload = (skill_res.get("data") or {}).get("payload") or {}
    new_status = payload.get("status")
    interview_date = payload.get("interview_date")
    interview_type = payload.get("interview_type")
    follow_up_date = payload.get("follow_up_date")
    outcome_notes = payload.get("outcome_notes") or outcome_message[:120]
    suggest_prep = bool(payload.get("suggest_interview_prep"))
    confidence = payload.get("confidence") or "medium"

    msgs.append(f"outcome-process: status={new_status!r} confidence={confidence} "
                f"interview={interview_date} follow_up={follow_up_date}")

    # ---- Step 2: frontmatter-set --------------------------------------------
    lock_key = f"app:{company_slug}"
    try:
        with acquire(k, lock_key, holder="outcome-agent"):
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            prior_runs = ja_fm.get("run_history") or []
            if not isinstance(prior_runs, list):
                prior_runs = []

            updates: dict = {
                "last_run_id": k.run_id,
                "run_history": prior_runs + [{
                    "run_id":     k.run_id,
                    "agent":      "outcome",
                    "started_at": ts,
                    "ended_at":   ts,
                    "status":     "ok",
                    "outcome_message": outcome_message[:200],
                    "outcome_notes": outcome_notes,
                    "cost_usd":   round(total_cost, 6),
                }],
            }
            if new_status:
                updates["status"] = new_status
            if interview_date:
                updates["interview_date"] = interview_date
            if interview_type:
                updates["interview_type"] = interview_type
            if follow_up_date:
                updates["follow_up_date"] = follow_up_date
            # Auto-set applied_date when status transitions to Applied
            if new_status == "🔵 Applied" and not ja_fm.get("applied_date"):
                updates["applied_date"] = current_date
                msgs.append(f"auto-set applied_date={current_date}")
            if outcome_notes:
                # Append to outcome_log list
                prior_log = ja_fm.get("outcome_log") or []
                if not isinstance(prior_log, list):
                    prior_log = []
                updates["outcome_log"] = prior_log + [{
                    "date": current_date,
                    "note": outcome_notes,
                }]

            fm_res, _env = run_script(
                k, script="frontmatter_set",
                payload={"path": str(ja_path), "updates": updates},
                skill_name="frontmatter-set", step=2, agent="outcome",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        msgs.append(f"lock held: {e}")

    log.info("outcome.done", run_id=k.run_id, slug=company_slug,
             new_status=new_status, suggest_prep=suggest_prep,
             cost_usd=round(total_cost, 6))

    return OutcomeResult(
        success=True,
        run_id=k.run_id,
        company_slug=company_slug,
        new_status=new_status,
        interview_date=interview_date,
        follow_up_date=follow_up_date,
        suggest_interview_prep=suggest_prep,
        confidence=confidence,
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
