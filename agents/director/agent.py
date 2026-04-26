"""agents.director.agent — Strategic pipeline review via funnel + Tier-2 synthesis.

Skill chain (v3):
  step 1  funnel agent       (delegated)   run_funnel() — refresh _funnel.md
  step 2  career-director    (LLM tier2)   strategic brief from funnel data

Outputs:
  DirectorResult.brief_text  — printed to terminal by CLI
  vault/300-Applications/director-brief.md  — optional save (--save flag)
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from pathlib import Path

from runtime.kernel import load_kernel, Kernel
from runtime.logger import get_logger
from agents._runner import run_skill


@dataclass
class DirectorResult:
    success: bool
    run_id: str
    pipeline_health: str | None = None
    top_priority: str | None = None
    brief_text: str = ""
    brief_path: str | None = None
    cost_usd: float = 0.0
    messages: list[str] = field(default_factory=list)


def run_director(*, save_brief: bool = False) -> DirectorResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("director.start", run_id=k.run_id)

    # ---- Step 1: refresh funnel --------------------------------------------
    from agents.funnel.agent import run_funnel
    funnel_res = run_funnel()
    total_cost += float(funnel_res.cost_usd or 0.0)
    msgs.extend(funnel_res.messages)
    if not funnel_res.success:
        return DirectorResult(False, k.run_id,
                              messages=msgs + ["funnel failed — cannot produce director brief"],
                              cost_usd=round(total_cost, 6))

    analysis = funnel_res.analysis
    msgs.append(f"funnel: health={funnel_res.pipeline_health} "
                f"apps={funnel_res.application_count}")

    # ---- Step 2: career-director Tier-2 LLM --------------------------------
    import json
    skill_res = run_skill(
        k, skill_name="career-director", step=2, agent="director",
        inputs={
            "pipeline_health":   analysis.get("pipeline_health") or "unknown",
            "top_priority":      analysis.get("top_priority") or "none",
            "action_items_json": json.dumps(analysis.get("action_items") or [], indent=2),
            "risks_json":        json.dumps(analysis.get("risks") or [], indent=2),
            "funnel_summary":    analysis.get("summary") or "",
            "application_count": str(funnel_res.application_count),
            "as_of":             _dt.date.today().isoformat(),
        },
    )
    total_cost += float(skill_res.get("cost_usd", 0.0))
    msgs.extend(skill_res.get("warnings") or [])

    brief_text = ""
    if not skill_res.get("success"):
        msgs.append(f"career-director warning: {skill_res.get('message')} — using funnel summary")
        brief_text = analysis.get("summary") or "(no summary available)"
    else:
        payload = (skill_res.get("data") or {}).get("payload") or {}
        brief_text = payload.get("brief") or analysis.get("summary") or ""

    # ---- Optionally save brief ----------------------------------------------
    brief_path: str | None = None
    if save_brief and brief_text:
        ts = _dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        md_out = (
            f"---\ntype: director_brief\ngenerated: '{ts}'\nrun_id: {k.run_id}\n---\n\n"
            f"# Director Brief — {_dt.date.today().isoformat()}\n\n{brief_text}\n"
        )
        p = k.applications_dir() / "director-brief.md"
        try:
            p.write_text(md_out, encoding="utf-8")
            brief_path = str(p)
            msgs.append(f"saved director-brief.md")
        except OSError as e:
            msgs.append(f"could not save director-brief.md: {e}")

    log.info("director.done", run_id=k.run_id, health=funnel_res.pipeline_health,
             cost_usd=round(total_cost, 6))

    return DirectorResult(
        success=True,
        run_id=k.run_id,
        pipeline_health=funnel_res.pipeline_health,
        top_priority=funnel_res.top_priority,
        brief_text=brief_text,
        brief_path=brief_path,
        cost_usd=round(total_cost, 6),
        messages=msgs,
    )
