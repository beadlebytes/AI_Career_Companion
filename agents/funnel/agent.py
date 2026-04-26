"""agents.funnel.agent — Aggregate pipeline → funnel analysis → _funnel.md.

Skill chain (v3):
  step 1  funnel-aggregate   (script)     bin/funnel_aggregate.py
  step 2  funnel-analyze     (LLM tier1)  strategic analysis
  step 3  write _funnel.md   (inline)     vault/300-Applications/_funnel.md

Outputs:
  vault/300-Applications/_funnel.md  — human-readable funnel view
  FunnelResult.analysis              — structured analysis dict (for director)
"""
from __future__ import annotations

import datetime as _dt
import json
from dataclasses import dataclass, field
from pathlib import Path

from runtime.kernel import load_kernel, Kernel
from runtime.logger import get_logger
from agents._runner import run_script, run_skill


@dataclass
class FunnelResult:
    success: bool
    run_id: str
    funnel_path: str | None = None
    pipeline_health: str | None = None
    top_priority: str | None = None
    action_items: list[dict] = field(default_factory=list)
    application_count: int = 0
    cost_usd: float = 0.0
    messages: list[str] = field(default_factory=list)
    analysis: dict = field(default_factory=dict)


def _render_funnel_md(
    *,
    analysis: dict,
    aggregate: dict,
    run_id: str,
) -> str:
    ts = _dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    apps = aggregate.get("applications") or []
    counts = aggregate.get("counts") or {}
    as_of = aggregate.get("as_of") or _dt.date.today().isoformat()

    health_icon = {
        "strong": "💪", "adequate": "👍", "thin": "⚠️", "stalled": "🔴",
    }.get(analysis.get("pipeline_health") or "", "❓")

    lines = [
        "---",
        "type: funnel",
        f"generated: '{ts}'",
        f"run_id: {run_id}",
        f"pipeline_health: {analysis.get('pipeline_health') or 'unknown'}",
        "---",
        "",
        f"# Application Funnel — {as_of}",
        "",
        f"_Generated {ts} · run `career funnel` to refresh_",
        "",
        f"## {health_icon} Pipeline Health: {(analysis.get('pipeline_health') or 'unknown').title()}",
        "",
        analysis.get("summary") or "",
        "",
        "## 🎯 Priority Actions",
        "",
    ]
    for item in (analysis.get("action_items") or []):
        urgency_icon = {"today": "🔥", "this-week": "📅", "next-week": "🗓️"}.get(
            item.get("urgency") or "", "•")
        lines.append(f"- {urgency_icon} **{item.get('slug')}** — {item.get('action')}")
    lines.append("")

    if analysis.get("risks"):
        lines.append("## ⚠️ Risks")
        lines.append("")
        for r in analysis["risks"]:
            lines.append(f"- {r}")
        lines.append("")

    # ---- Follow-Ups Due section ---------------------------------------------
    follow_ups_due = aggregate.get("follow_ups_due") or []
    if follow_ups_due:
        lines.append("## 📬 Follow-Ups Due")
        lines.append("")
        lines.append(f"_{len(follow_ups_due)} application(s) need a follow-up today or earlier:_")
        lines.append("")
        for fu_app in follow_ups_due:
            fu_slug = fu_app.get("slug") or fu_app.get("company") or "unknown"
            fu_company = fu_app.get("company") or fu_slug
            fu_role = fu_app.get("role") or ""
            fu_date = fu_app.get("follow_up_date") or "?"
            fu_status = fu_app.get("status") or ""
            lines.append(
                f"- **{fu_company}** ({fu_role}) — due {fu_date} · {fu_status}  "
            )
            lines.append(
                f"  `career follow-up --slug {fu_slug}`  "
                f"  _(then `career follow-up --mark-sent --slug {fu_slug}`)_"
            )
        lines.append("")

    lines += [
        "## 📊 Applications",
        "",
        f"Total: {counts.get('total', 0)}  ·  "
        f"Active: {counts.get('active', 0)}  ·  "
        f"Follow-ups pending: {len(follow_ups_due)}",
        "",
        "| Company | Role | Status | Tier | ATS | Match | Follow-up | Sent |",
        "|---------|------|--------|------|-----|-------|-----------|------|",
    ]
    for a in apps:
        ats = f"{a['ats_score']:.0f}" if a.get("ats_score") else "—"
        match = str(a.get("match_score") or "—")
        fu = a.get("follow_up_date") or "—"
        sent = "✅" if a.get("follow_up_sent") else ("📅" if a.get("follow_up_date") else "—")
        lines.append(
            f"| {a['company']} | {a['role']} | {a['status']} | "
            f"{a['tier']} | {ats} | {match} | {fu} | {sent} |"
        )
    lines.append("")
    return "\n".join(lines)


def run_funnel() -> FunnelResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("funnel.start", run_id=k.run_id)

    # ---- Step 1: aggregate --------------------------------------------------
    agg_res, _env = run_script(
        k, script="funnel_aggregate",
        payload={},
        skill_name="funnel-aggregate", step=1, agent="funnel",
    )
    if not agg_res.get("success"):
        return FunnelResult(False, k.run_id,
                            messages=[f"funnel_aggregate failed: {agg_res.get('message')}"])
    aggregate = agg_res.get("data") or {}
    apps = aggregate.get("applications") or []
    msgs.append(f"aggregated {len(apps)} applications")
    msgs.extend(agg_res.get("warnings") or [])

    # ---- Step 2: funnel-analyze LLM -----------------------------------------
    counts = aggregate.get("counts") or {}
    follow_ups = aggregate.get("follow_ups_due") or []
    stale = aggregate.get("stale") or []

    skill_res = run_skill(
        k, skill_name="funnel-analyze", step=2, agent="funnel",
        inputs={
            "as_of": aggregate.get("as_of") or _dt.date.today().isoformat(),
            "applications_json": json.dumps(apps, indent=2),
            "counts_json": json.dumps(counts, indent=2),
            "follow_ups_count": len(follow_ups),
            "stale_count": len(stale),
        },
    )
    total_cost += float(skill_res.get("cost_usd", 0.0))
    msgs.extend(skill_res.get("warnings") or [])

    analysis: dict = {}
    if not skill_res.get("success"):
        msgs.append(f"funnel-analyze warning: {skill_res.get('message')} — writing raw table only")
    else:
        analysis = (skill_res.get("data") or {}).get("payload") or {}

    msgs.append(f"funnel-analyze: health={analysis.get('pipeline_health')} "
                f"top={analysis.get('top_priority')}")

    # ---- Step 3: write _funnel.md ------------------------------------------
    funnel_md = _render_funnel_md(analysis=analysis, aggregate=aggregate, run_id=k.run_id)
    funnel_path = k.applications_dir() / "_funnel.md"
    try:
        funnel_path.write_text(funnel_md, encoding="utf-8")
        msgs.append(f"wrote _funnel.md ({len(funnel_md)} bytes)")
    except OSError as e:
        msgs.append(f"could not write _funnel.md: {e}")
        funnel_path = None  # type: ignore[assignment]

    log.info("funnel.done", run_id=k.run_id, apps=len(apps),
             health=analysis.get("pipeline_health"),
             cost_usd=round(total_cost, 6))

    return FunnelResult(
        success=True,
        run_id=k.run_id,
        funnel_path=str(funnel_path) if funnel_path else None,
        pipeline_health=analysis.get("pipeline_health"),
        top_priority=analysis.get("top_priority"),
        action_items=analysis.get("action_items") or [],
        application_count=len(apps),
        cost_usd=round(total_cost, 6),
        messages=msgs,
        analysis=analysis,
    )
