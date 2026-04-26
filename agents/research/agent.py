"""agents.research.agent — Fetch web content + LLM analysis → Company_Research.md.

Skill chain (v3):
  step 1  web-fetch           (script)     bin/web_fetch.py — HTTP fetch of company URL
                                           (gracefully stubs offline)
  step 2  company-research    (LLM tier1)  structured dossier from content + JD
  step 3  frontmatter-set     (script)     update Job_Analysis with research metadata

Inputs:
  company_slug   str             identifies vault/300-Applications/<slug>/
  url            str | None      company homepage or Glassdoor URL (optional)
  skip_fetch     bool            skip web_fetch (use JD context only)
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
class ResearchResult:
    success: bool
    run_id: str
    company_slug: str | None
    culture_signal: str | None = None
    layoff_risk: str | None = None
    research_path: str | None = None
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


def run_research(
    *,
    company_slug: str,
    url: str | None = None,
    skip_fetch: bool = False,
) -> ResearchResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("research.start", run_id=k.run_id, slug=company_slug, url=url)

    app_dir = k.applications_dir() / company_slug
    ja_path = app_dir / "Job_Analysis.md"
    if not ja_path.is_file():
        return ResearchResult(False, k.run_id, company_slug,
                              messages=[f"Job_Analysis.md not found: {ja_path}"])

    ja_fm = _read_frontmatter(ja_path)
    company = ja_fm.get("company", company_slug)
    role = ja_fm.get("role", "")

    # JD context: first 1000 chars of JD body for the skill
    jd_body = _strip_frontmatter(ja_path.read_text(encoding="utf-8"))
    jd_context = jd_body[:1000].strip()

    # ---- Step 1: web-fetch (optional) ---------------------------------------
    web_content = ""
    fetch_url = url or ja_fm.get("url") or ""
    if skip_fetch or not fetch_url:
        msgs.append("step 1: web-fetch skipped — no URL or --skip-fetch set")
    else:
        msgs.append(f"step 1: fetching {fetch_url}")
        fetch_res, _env = run_script(
            k, script="web_fetch",
            payload={"url": fetch_url, "max_chars": 6000},
            skill_name="web-fetch", step=1, agent="research",
        )
        msgs.extend(fetch_res.get("warnings") or [])
        if fetch_res.get("success"):
            web_content = (fetch_res.get("data") or {}).get("text") or ""
            msgs.append(f"fetched {len(web_content)} chars from {fetch_url}")
        else:
            msgs.append(f"web-fetch failed: {fetch_res.get('message')} — continuing without")

    # ---- Step 2: company-research LLM ---------------------------------------
    skill_res = run_skill(
        k, skill_name="company-research", step=2, agent="research",
        inputs={
            "company": company,
            "role": role,
            "jd_context": jd_context,
            "web_content": web_content or "(none provided)",
        },
    )
    total_cost += float(skill_res.get("cost_usd", 0.0))
    msgs.extend(skill_res.get("warnings") or [])

    if not skill_res.get("success"):
        return ResearchResult(False, k.run_id, company_slug,
                              messages=msgs + [f"company-research failed: {skill_res.get('message')}"],
                              cost_usd=round(total_cost, 6))

    payload = (skill_res.get("data") or {}).get("payload") or {}
    culture_signal = payload.get("culture_signal") or "Mixed"
    layoff_risk = payload.get("layoff_risk") or "Unknown"
    dossier_body = payload.get("dossier_md") or ""
    msgs.append(f"company-research: signal={culture_signal} layoff_risk={layoff_risk}")

    # ---- Write Company_Research.md -----------------------------------------
    research_path: str | None = None
    if dossier_body:
        fm_dict = {
            "type": "company_research",
            "company": company,
            "research_date": _dt.date.today().isoformat(),
            "culture_signal": culture_signal,
            "layoff_risk": layoff_risk,
            "glassdoor_rating": payload.get("glassdoor_rating"),
            "run_id": k.run_id,
            "tags": ["research"],
        }
        out = f"---\n{yaml.safe_dump(fm_dict, sort_keys=False, allow_unicode=True)}---\n\n"
        out += dossier_body.strip() + "\n"
        cr_path = app_dir / "Company_Research.md"
        try:
            cr_path.write_text(out, encoding="utf-8")
            research_path = str(cr_path)
            msgs.append(f"wrote Company_Research.md ({len(out)} bytes)")
        except OSError as e:
            msgs.append(f"could not write Company_Research.md: {e}")

    # ---- Step 3: update Job_Analysis frontmatter ----------------------------
    lock_key = f"app:{company_slug}"
    try:
        with acquire(k, lock_key, holder="research-agent"):
            ts = _dt.datetime.utcnow().isoformat() + "Z"
            prior_runs = ja_fm.get("run_history") or []
            if not isinstance(prior_runs, list):
                prior_runs = []
            updates = {
                "culture_signal": culture_signal,
                "layoff_risk": layoff_risk,
                "research_date": _dt.date.today().isoformat(),
                "last_run_id": k.run_id,
                "run_history": prior_runs + [{
                    "run_id":     k.run_id,
                    "agent":      "research",
                    "started_at": ts,
                    "ended_at":   ts,
                    "status":     "ok",
                    "culture_signal": culture_signal,
                    "cost_usd":   round(total_cost, 6),
                }],
            }
            if research_path:
                updates["company_research_path"] = research_path
            fm_res, _env = run_script(
                k, script="frontmatter_set",
                payload={"path": str(ja_path), "updates": updates},
                skill_name="frontmatter-set", step=3, agent="research",
            )
            if not fm_res.get("success"):
                msgs.append(f"frontmatter-set warning: {fm_res.get('message')}")
    except LockHeld as e:
        msgs.append(f"lock held: {e}")

    log.info("research.done", run_id=k.run_id, slug=company_slug,
             signal=culture_signal, cost_usd=round(total_cost, 6))

    return ResearchResult(
        success=True,
        run_id=k.run_id,
        company_slug=company_slug,
        culture_signal=culture_signal,
        layoff_risk=layoff_risk,
        research_path=research_path,
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
