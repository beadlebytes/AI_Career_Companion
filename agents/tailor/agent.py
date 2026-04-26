"""agents.tailor.agent — Master_Resume + Job_Analysis -> tailored resume.md.

Skill chain (v3):
  step 0  load-context      (deterministic)  inline (read Master_Resume + Job_Analysis)
  step 1  bullet-rank       (LLM tier1)      via bin/run_skill.py
  step 2  bullet-rewrite    (LLM tier2)      via bin/run_skill.py — only top-K
  step 3  resume-assemble   (deterministic)  bin/resume_assemble.py
  step 4  frontmatter-set   (deterministic)  on Job_Analysis (status + run_history)

Inputs:
  company_slug   str   identifies vault/300-Applications/<slug>/
  top_k          int   how many bullets to send to bullet-rewrite (default 8)
  drop_threshold float bullets scoring below this in bullet-rank are DROPPED
                       from the tailored resume (default 0.30)
  skip_rewrite   bool  if True, only run bullet-rank + assemble (no Tier 2 LLM)

Outputs:
  vault/300-Applications/<slug>/resume-tailored.md
  Job_Analysis.md frontmatter updated: status, bullets_kept, run_history++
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
class TailorResult:
    success: bool
    run_id: str
    company_slug: str | None
    tailored_resume_path: str | None = None
    job_analysis_path: str | None = None
    bullets_kept: int = 0
    bullets_dropped: int = 0
    bullets_rewrit: int = 0
    summary_replaced: bool = False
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


def _extract_bullets(master_md: str) -> tuple[list[dict], list[str]]:
    """Return ([{id, text, role, company}], core_expertise_list)."""
    body = _FM_RE.sub("", master_md, count=1)
    lines = body.splitlines()
    bullets: list[dict] = []
    core: list[str] = []

    section = None
    cur_role = None
    cur_company = None
    role_index = -1
    bullet_index = 0

    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("## "):
            label = s[3:].lower().strip()
            if label.startswith("core "):
                section = "core"
            elif label.startswith("experience") or label.startswith("work history"):
                section = "experience"
            else:
                section = None
            continue
        if section == "experience" and s.startswith("### "):
            # "### Title — Company"
            head = s[4:].strip()
            if " — " in head:
                t, c = head.split(" — ", 1)
                cur_role, cur_company = t.strip(), c.strip()
            elif " - " in head:
                t, c = head.split(" - ", 1)
                cur_role, cur_company = t.strip(), c.strip()
            else:
                cur_role, cur_company = head, ""
            role_index += 1
            bullet_index = 0
            continue
        if s.startswith("- "):
            txt = s[2:].strip()
            if section == "core":
                core.append(txt)
            elif section == "experience" and cur_role is not None:
                bullets.append({
                    "id": f"{role_index}.{bullet_index}",
                    "text": txt,
                    "role": cur_role,
                    "company": cur_company,
                })
                bullet_index += 1
    return bullets, core


def _bullet_id_to_index(bid: str) -> tuple[int, int] | None:
    try:
        a, b = bid.split(".")
        return int(a), int(b)
    except (ValueError, AttributeError):
        return None


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------
def run_tailor(
    *,
    company_slug: str,
    top_k: int = 8,
    drop_threshold: float = 0.30,
    skip_rewrite: bool = False,
) -> TailorResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("tailor.start", run_id=k.run_id, slug=company_slug, top_k=top_k)

    # Resolve paths
    app_dir = k.applications_dir() / company_slug
    ja_path = app_dir / "Job_Analysis.md"
    if not ja_path.is_file():
        return TailorResult(False, k.run_id, company_slug,
                            messages=[f"Job_Analysis.md not found: {ja_path}. "
                                      f"Did you run `career intake` first?"])

    pointer = (k.user.raw.get("profile_pointers") or {}).get(
        "master_resume", "vault/200-Profile/Master_Resume.md"
    )
    master_p = (k.root / pointer) if not Path(pointer).is_absolute() else Path(pointer)
    if not master_p.is_file():
        return TailorResult(False, k.run_id, company_slug,
                            messages=[f"Master_Resume.md not found at {master_p}. "
                                      f"Run `career import --file <resume>` first."])

    # Load context
    ja_fm = _read_frontmatter(ja_path)
    company = ja_fm.get("company", "")
    role = ja_fm.get("role", "")
    jd_keywords = ja_fm.get("jd_keywords") or {}
    if not jd_keywords:
        msgs.append("Job_Analysis has no jd_keywords frontmatter — "
                    "bullet-rank will be working blind. Re-run intake without --skip-llm "
                    "for better tailoring.")

    master_text = master_p.read_text(encoding="utf-8")
    bullets, core_expertise = _extract_bullets(master_text)
    if not bullets:
        return TailorResult(False, k.run_id, company_slug,
                            messages=[f"No bullets extracted from {master_p}. "
                                      f"Master_Resume.md may be malformed."])

    msgs.append(f"loaded {len(bullets)} bullets across "
                f"{len(set(b['id'].split('.')[0] for b in bullets))} roles")

    lock_key = f"app:{company_slug}"
    tailored_path = None
    stats = {"bullets_kept": 0, "bullets_dropped": 0, "bullets_rewrit": 0,
             "summary_replaced": False}

    try:
        with acquire(k, lock_key, holder="tailor-agent"):
            # ----- Step 1: bullet-rank (Tier 1) --------------------------
            br_res = run_skill(
                k, skill_name="bullet-rank", step=1, agent="tailor",
                inputs={
                    "company": company,
                    "role": role,
                    "jd_keywords_json": json.dumps(jd_keywords, indent=2),
                    "bullets_json": json.dumps(bullets, indent=2),
                },
            )
            total_cost += float(br_res.get("cost_usd", 0.0))
            msgs.extend(br_res.get("warnings") or [])
            if not br_res.get("success"):
                return TailorResult(False, k.run_id, company_slug,
                                    messages=msgs + [f"bullet-rank failed: {br_res.get('message')}"],
                                    cost_usd=round(total_cost, 6))
            br_payload = (br_res.get("data") or {}).get("payload") or {}
            ranked = br_payload.get("ranked") or []
            summary_focus = br_payload.get("summary_focus") or []
            if not ranked:
                return TailorResult(False, k.run_id, company_slug,
                                    messages=msgs + ["bullet-rank returned empty `ranked` list"],
                                    cost_usd=round(total_cost, 6))

            # Sort by score desc, build drop set
            ranked_sorted = sorted(ranked, key=lambda r: r.get("score", 0), reverse=True)
            drop_ids: set[str] = {
                r["id"] for r in ranked_sorted
                if isinstance(r.get("score"), (int, float)) and r["score"] < drop_threshold
            }
            top_bullets: list[dict] = []
            top_ids: set[str] = set()
            for r in ranked_sorted[:top_k]:
                bid = r["id"]
                if bid in drop_ids:
                    continue
                src = next((b for b in bullets if b["id"] == bid), None)
                if not src:
                    continue
                top_bullets.append({**src, "score": r.get("score"),
                                    "matched_keywords": r.get("matched_keywords") or []})
                top_ids.add(bid)

            msgs.append(f"bullet-rank: {len(ranked_sorted)} scored, "
                        f"{len(drop_ids)} below threshold {drop_threshold}, "
                        f"top {len(top_bullets)} sent to rewrite")

            # ----- Step 2: bullet-rewrite (Tier 2) -----------------------
            bullet_map: dict[str, str] = {}
            new_summary: str | None = None
            injected_kw_set: set[str] = set()
            if skip_rewrite or not top_bullets:
                msgs.append("bullet-rewrite: skipped" + (
                    " (skip_rewrite=True)" if skip_rewrite else " (no top bullets to rewrite)"))
            else:
                rw_res = run_skill(
                    k, skill_name="bullet-rewrite", step=2, agent="tailor",
                    inputs={
                        "company": company,
                        "role": role,
                        "jd_keywords_json": json.dumps(jd_keywords, indent=2),
                        "summary_focus": "; ".join(summary_focus) if summary_focus else "(none)",
                        "core_expertise": "; ".join(core_expertise) if core_expertise else "(none)",
                        "bullets_json": json.dumps(top_bullets, indent=2),
                    },
                )
                total_cost += float(rw_res.get("cost_usd", 0.0))
                msgs.extend(rw_res.get("warnings") or [])
                if rw_res.get("success"):
                    rw_payload = (rw_res.get("data") or {}).get("payload") or {}
                    for r in rw_payload.get("rewrites") or []:
                        bid = r.get("id")
                        new_text = (r.get("rewritten") or "").strip()
                        if bid and new_text:
                            bullet_map[bid] = new_text
                        for k_ in r.get("injected_keywords") or []:
                            injected_kw_set.add(k_)
                        risk = r.get("fabrication_risk")
                        if risk in ("medium", "high"):
                            msgs.append(f"bullet {bid} fabrication_risk={risk}: "
                                        f"{(r.get('notes') or '').strip()[:120]}")
                    new_summary = (rw_payload.get("summary") or "").strip() or None
                else:
                    msgs.append(f"bullet-rewrite warning: {rw_res.get('message')}")

            # ----- Step 3: resume-assemble (deterministic) ---------------
            tailored_path = app_dir / "resume-tailored.md"
            asm_res, _env3 = run_script(
                k, script="resume_assemble",
                payload={
                    "master_resume_path": str(master_p),
                    "output_path": str(tailored_path),
                    "bullet_map": bullet_map,
                    "drop_ids": sorted(drop_ids),
                    "summary": new_summary,
                    "company": company,
                    "role": role,
                    "job_analysis_path": str(ja_path),
                    "injected_keywords": sorted(injected_kw_set),
                },
                skill_name="resume-assemble", step=3, agent="tailor",
            )
            if not asm_res.get("success"):
                return TailorResult(False, k.run_id, company_slug,
                                    messages=msgs + [f"resume-assemble failed: {asm_res.get('message')}"],
                                    cost_usd=round(total_cost, 6))
            stats = {kk: asm_res["data"].get(kk, stats[kk]) for kk in stats}
            msgs.append(asm_res.get("message", ""))

            # ----- Step 4: frontmatter-set on Job_Analysis ---------------
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            # Preserve existing run_history (frontmatter-set is a shallow merge —
            # passing a single-element list would overwrite prior entries).
            prior_runs = ja_fm.get("run_history") or []
            if not isinstance(prior_runs, list):
                prior_runs = []
            updates = {
                "status": "📝 Tailored",
                "tailored_resume": str(tailored_path),
                "bullets_kept": stats["bullets_kept"],
                "bullets_rewritten": stats["bullets_rewrit"],
                "bullets_dropped": stats["bullets_dropped"],
                "run_history": prior_runs + [{
                    "run_id":     k.run_id,
                    "agent":      "tailor",
                    "started_at": ts,
                    "ended_at":   ts,
                    "status":     "ok",
                    "cost_usd":   round(total_cost, 6),
                }],
            }
            fm_res, _env4 = run_script(
                k, script="frontmatter_set",
                payload={"path": str(ja_path), "updates": updates},
                skill_name="frontmatter-set", step=4, agent="tailor",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")

            # ----- Step 5: verify-output (non-blocking quality gate) --------
            try:
                tailored_bytes = (tailored_path.stat().st_size
                                  if tailored_path and tailored_path.is_file() else 0)
                vo_res = run_skill(
                    k, skill_name="verify-output", step=5, agent="tailor",
                    inputs={
                        "skill_name": "bullet-rewrite + resume-assemble",
                        "agent_name": "tailor",
                        "intent": (
                            f"produce a tailored resume for '{role}' at '{company}' "
                            f"with top-{top_k} rewritten bullets from Master_Resume"
                        ),
                        "before_snapshot_json": json.dumps({
                            "company_slug": company_slug,
                            "master_bullets_available": len(bullets),
                        }),
                        "after_snapshot_json": json.dumps({
                            "tailored_exists": bool(tailored_path and tailored_path.is_file()),
                            "tailored_bytes": tailored_bytes,
                            "bullets_kept": stats["bullets_kept"],
                            "bullets_rewritten": stats["bullets_rewrit"],
                            "bullets_dropped": stats["bullets_dropped"],
                        }),
                        "output_payload_json": json.dumps(asm_res.get("data") or {}),
                    },
                )
                total_cost += float(vo_res.get("cost_usd", 0.0))
                if vo_res.get("success"):
                    vo_p = (vo_res.get("data") or {}).get("payload") or {}
                    vo_verdict = vo_p.get("verdict") or "pass"
                    vo_note = vo_p.get("notes") or ""
                    tag = "[!!]" if vo_verdict == "fail" else (
                          "[!]" if vo_verdict == "warn" else "[ ]"
                    )
                    msgs.append(f"verify-output: {tag} {vo_verdict} — {vo_note}")
                    if vo_p.get("drift_detected"):
                        for di in vo_p.get("drift_items") or []:
                            msgs.append(f"  drift: {di}")
            except Exception as vo_exc:  # verify-output must never abort tailor
                msgs.append(f"verify-output skipped: {vo_exc}")

    except LockHeld as e:
        log.error("tailor.lock_held", run_id=k.run_id, error=str(e))
        return TailorResult(False, k.run_id, company_slug,
                            messages=[str(e)], cost_usd=round(total_cost, 6))

    log.info("tailor.done", run_id=k.run_id, slug=company_slug,
             output=str(tailored_path), cost_usd=round(total_cost, 6),
             **stats)

    return TailorResult(
        success=True,
        run_id=k.run_id,
        company_slug=company_slug,
        tailored_resume_path=str(tailored_path) if tailored_path else None,
        job_analysis_path=str(ja_path),
        bullets_kept=stats["bullets_kept"],
        bullets_dropped=stats["bullets_dropped"],
        bullets_rewrit=stats["bullets_rewrit"],
        summary_replaced=stats["summary_replaced"],
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
