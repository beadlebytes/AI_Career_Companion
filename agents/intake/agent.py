"""agents.intake.agent — Pasted JD -> structured Application folder.

Skill chain (v3.2):
  step 0  parse-jd         (deterministic)  bin/parse_jd.py
  step 1  folder-init      (deterministic)  bin/folder_init.py
  step 2  jd-keywords      (LLM tier1)      via bin/run_skill.py
  step 3  skills-check     (LLM tier1)      via bin/run_skill.py — Go/No-Go
  step 4  frontmatter-set  (deterministic)  bin/frontmatter_set.py — persist verdict + run_history

Hard pre-filter: salary gate from user.yaml (blocks intake unless --force).
LLM steps degrade gracefully — if the runner returns an error or schema
violation, we record warnings on the envelope but the intake itself succeeds
so the deterministic outputs are still useful.
"""
from __future__ import annotations

import datetime as _dt
import json
from dataclasses import dataclass
from pathlib import Path

from runtime.kernel import load_kernel, Kernel
from runtime.lockfile import acquire, LockHeld
from runtime.logger import get_logger
from agents._runner import run_script, run_skill


@dataclass
class IntakeResult:
    success: bool
    company_slug: str | None
    folder: str | None
    job_analysis_path: str | None
    salary_gate_triggered: bool
    messages: list[str]
    run_id: str
    verdict: str | None = None
    match_score: int | None = None
    cost_usd: float = 0.0


def _detect_listed_salary(salary_listed: str | None) -> int | None:
    """Best-effort: pull the LOWER bound from a salary string like '$95,000 - $115,000'."""
    if not salary_listed: return None
    import re
    digits = re.findall(r"(\d[\d,]*)", salary_listed)
    if not digits: return None
    try:
        return int(digits[0].replace(",", ""))
    except ValueError:
        return None


def _read_skills_master(k: Kernel) -> str:
    """Return contents of vault/200-Profile/Skills_Master.md, or '' if absent."""
    pointer = (k.user.raw.get("profile_pointers") or {}).get(
        "skills_master", "vault/200-Profile/Skills_Master.md"
    )
    p = (k.root / pointer) if not Path(pointer).is_absolute() else Path(pointer)
    if p.is_file():
        return p.read_text(encoding="utf-8")
    return ""


def run_intake(
    *,
    jd_text: str,
    source: str = "Unknown",
    url: str | None = None,
    force: bool = False,
    contact_person: str | None = None,
    skip_llm: bool = False,
) -> IntakeResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("intake.start", run_id=k.run_id, source=source, url=url, len=len(jd_text or ""))

    # ----- Step 0: parse-jd ----------------------------------------------
    parsed, _env0 = run_script(
        k,
        script="parse_jd",
        payload={"jd_text": jd_text, "source": source, "url": url},
        skill_name="parse-jd",
        step=0,
        agent="intake",
    )
    if not parsed.get("success"):
        return IntakeResult(False, None, None, None, False,
                            [parsed.get("message", "parse-jd failed")], k.run_id)

    pdata = parsed.get("data", {})
    msgs.extend(parsed.get("warnings", []) or [])

    # ----- salary pre-filter ---------------------------------------------
    floor = k.user.salary_floor
    listed_low = _detect_listed_salary(pdata.get("salary_listed"))
    if listed_low is not None and listed_low < floor and not force:
        log.warn("intake.salary_gate", run_id=k.run_id, listed_low=listed_low, floor=floor)
        return IntakeResult(
            success=False,
            company_slug=pdata.get("company_slug"),
            folder=None,
            job_analysis_path=None,
            salary_gate_triggered=True,
            messages=[
                f"Salary gate: listed ${listed_low:,} < floor ${floor:,}.",
                "Re-run with force=True to override.",
            ],
            run_id=k.run_id,
        )

    # ----- Step 1: folder-init -------------------------------------------
    slug = pdata["company_slug"]
    lock_key = f"app:{slug}"
    verdict_str: str | None = None
    match_score: int | None = None
    folder = None
    ja_path = None

    try:
        with acquire(k, lock_key, holder="intake-agent"):
            init_payload = {
                "company": pdata["company"],
                "role": pdata["role"],
                "company_slug": slug,
                "jd_text": pdata["jd_text"],
                "location": pdata.get("location"),
                "remote": pdata.get("remote"),
                "salary_listed": pdata.get("salary_listed"),
                "source": pdata.get("source", source),
                "url": pdata.get("url", url),
                "salary_floor": floor,
            }
            init_res, _env1 = run_script(
                k, script="folder_init", payload=init_payload,
                skill_name="folder-init", step=1, agent="intake",
            )
            if not init_res.get("success"):
                return IntakeResult(False, slug, None, None, False,
                                    [init_res.get("message", "folder-init failed")], k.run_id)
            msgs.extend(init_res.get("warnings", []) or [])
            ja_path = init_res["data"]["job_analysis"]
            folder   = init_res["data"]["folder"]

            # ----- Step 2: jd-keywords (LLM tier1) -----------------------
            jd_keywords_payload: dict = {}
            if not skip_llm:
                kw_res = run_skill(
                    k,
                    skill_name="jd-keywords",
                    step=2,
                    agent="intake",
                    inputs={
                        "company": pdata["company"],
                        "role": pdata["role"],
                        "source_url": pdata.get("url") or "",
                        "jd_text": pdata["jd_text"],
                    },
                )
                total_cost += float(kw_res.get("cost_usd", 0.0))
                if kw_res.get("success"):
                    jd_keywords_payload = kw_res.get("data", {}).get("payload") or {}
                    if not isinstance(jd_keywords_payload, dict):
                        jd_keywords_payload = {}
                else:
                    msgs.append(f"jd-keywords warning: {kw_res.get('message')}")
                msgs.extend(kw_res.get("warnings", []) or [])
            else:
                msgs.append("jd-keywords: skipped (skip_llm=True)")

            # ----- Step 3: skills-check (LLM tier1) ----------------------
            skills_check_payload: dict = {}
            if not skip_llm:
                gng = (k.career.raw.get("go_no_go") or {})
                sc_res = run_skill(
                    k,
                    skill_name="skills-check",
                    step=3,
                    agent="intake",
                    inputs={
                        "company": pdata["company"],
                        "role": pdata["role"],
                        "jd_keywords_json": json.dumps(jd_keywords_payload, indent=2)
                                            if jd_keywords_payload else "{}",
                        "skills_master_text": _read_skills_master(k) or "(no Skills_Master.md found)",
                        "hard_pass_list": "\n".join(f"- {x}" for x in gng.get("hard_pass_keywords", [])),
                        "green_list":     "\n".join(f"- {x}" for x in gng.get("green_keywords", [])),
                        "yellow_list":    "\n".join(f"- {x}" for x in gng.get("yellow_keywords", [])),
                    },
                )
                total_cost += float(sc_res.get("cost_usd", 0.0))
                if sc_res.get("success"):
                    skills_check_payload = sc_res.get("data", {}).get("payload") or {}
                    if isinstance(skills_check_payload, dict):
                        verdict_str = skills_check_payload.get("verdict")
                        ms = skills_check_payload.get("match_score")
                        if isinstance(ms, int):
                            match_score = ms
                else:
                    msgs.append(f"skills-check warning: {sc_res.get('message')}")
                msgs.extend(sc_res.get("warnings", []) or [])
            else:
                msgs.append("skills-check: skipped (skip_llm=True)")

            # ----- Step 4: frontmatter-set -------------------------------
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            updates: dict = {
                "run_history": [{
                    "run_id":     k.run_id,
                    "agent":      "intake",
                    "started_at": ts,
                    "ended_at":   ts,
                    "status":     "ok",
                    "cost_usd":   round(total_cost, 6),
                }],
            }
            if contact_person:
                updates["contact_person"] = contact_person
            # Persist verdict + score + selected keyword sets to Job_Analysis frontmatter
            if verdict_str:
                updates["verdict"] = verdict_str
            if match_score is not None:
                updates["match_score"] = match_score
            if isinstance(jd_keywords_payload, dict) and jd_keywords_payload:
                # Keep top-level frontmatter compact: drop empty keys.
                updates["jd_keywords"] = {
                    kk: vv for kk, vv in jd_keywords_payload.items()
                    if vv not in (None, [], "", {})
                }
            if isinstance(skills_check_payload, dict) and skills_check_payload:
                if skills_check_payload.get("gaps"):
                    updates["gaps"] = skills_check_payload["gaps"]
                if skills_check_payload.get("strengths"):
                    updates["strengths"] = skills_check_payload["strengths"]
                if skills_check_payload.get("bridge_strategy"):
                    updates["bridge_strategy"] = skills_check_payload["bridge_strategy"]
                if skills_check_payload.get("confidence"):
                    updates["confidence"] = skills_check_payload["confidence"]

            fm_res, _env2 = run_script(
                k, script="frontmatter_set",
                payload={"path": ja_path, "updates": updates},
                skill_name="frontmatter-set", step=4, agent="intake",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        log.error("intake.lock_held", run_id=k.run_id, key=lock_key, error=str(e))
        return IntakeResult(False, slug, None, None, False, [str(e)], k.run_id)

    log.info("intake.done", run_id=k.run_id, company_slug=slug, folder=folder,
             verdict=verdict_str, match_score=match_score, cost_usd=round(total_cost, 6))
    return IntakeResult(
        success=True,
        company_slug=slug,
        folder=folder,
        job_analysis_path=ja_path,
        salary_gate_triggered=False,
        messages=msgs,
        run_id=k.run_id,
        verdict=verdict_str,
        match_score=match_score,
        cost_usd=round(total_cost, 6),
    )
