"""agents.intake.agent — Pasted JD -> structured Application folder.

Skill chain (v3.1):
  parse-jd      (deterministic)  bin/parse_jd.py
  folder-init   (deterministic)  bin/folder_init.py
  frontmatter-set (deterministic) bin/frontmatter_set.py — bumps run_history

Hard pre-filter: salary gate from user.yaml (blocks intake unless --force).
Future: append jd-keywords (Tier-1 LLM) once skills are wired through the kernel.
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass

from runtime.kernel import load_kernel, Kernel
from runtime.lockfile import acquire, LockHeld
from runtime.logger import get_logger
from agents._runner import run_script


@dataclass
class IntakeResult:
    success: bool
    company_slug: str | None
    folder: str | None
    job_analysis_path: str | None
    salary_gate_triggered: bool
    messages: list[str]
    run_id: str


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


def run_intake(
    *,
    jd_text: str,
    source: str = "Unknown",
    url: str | None = None,
    force: bool = False,
    contact_person: str | None = None,
) -> IntakeResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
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
        return IntakeResult(False, None, None, None, False, [parsed.get("message", "parse-jd failed")], k.run_id)

    pdata = parsed.get("data", {})
    msgs.extend(parsed.get("warnings", []) or [])

    # ----- salary pre-filter ---------------------------------------------
    floor = k.user.salary_floor
    listed_low = _detect_listed_salary(pdata.get("salary_listed"))
    salary_gate_triggered = False
    if listed_low is not None and listed_low < floor and not force:
        salary_gate_triggered = True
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
            folder = init_res["data"]["folder"]

            # ----- Step 2: frontmatter-set (record run + contact) --------
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            updates: dict = {
                "run_history": [{
                    "run_id":     k.run_id,
                    "agent":      "intake",
                    "started_at": ts,
                    "ended_at":   ts,
                    "status":     "ok",
                    "cost_usd":   0.0,
                }],
            }
            if contact_person:
                updates["contact_person"] = contact_person
            fm_res, _env2 = run_script(
                k, script="frontmatter_set",
                payload={"path": ja_path, "updates": updates},
                skill_name="frontmatter-set", step=2, agent="intake",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        log.error("intake.lock_held", run_id=k.run_id, key=lock_key, error=str(e))
        return IntakeResult(False, slug, None, None, False, [str(e)], k.run_id)

    log.info("intake.done", run_id=k.run_id, company_slug=slug, folder=folder)
    return IntakeResult(
        success=True,
        company_slug=slug,
        folder=folder,
        job_analysis_path=ja_path,
        salary_gate_triggered=False,
        messages=msgs,
        run_id=k.run_id,
    )
