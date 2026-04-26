"""agents.import.agent — Existing resume -> populated 200-Profile vault.

Skill chain (v3):
  step 0  read-resume         (deterministic)  bin/read_resume.py
  step 1  normalize-resume    (LLM tier1)      via bin/run_skill.py
  step 2  write-profile       (deterministic)  inline (writes 3+ vault files)

Inputs : path to a resume file (.md / .txt / .docx / .pdf)
Outputs: vault/200-Profile/Master_Resume.md
         vault/200-Profile/Skills_Master.md
         vault/200-Profile/stories/<slug>.md   (one per story_seed)

Idempotent: re-running OVERWRITES Master_Resume.md and Skills_Master.md
unless --no-overwrite is passed (in which case existing files are preserved
and a warning is logged). story seeds always append (never overwrite) because
the user may have edited them.
"""
from __future__ import annotations

import datetime as _dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from runtime.kernel import load_kernel, Kernel
from runtime.logger import get_logger
from agents._runner import run_script, run_skill


@dataclass
class ImportResult:
    success: bool
    run_id: str
    source_path: str | None
    master_resume_path: str | None = None
    skills_master_path: str | None = None
    story_paths: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)
    cost_usd: float = 0.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _slugify(text: str, max_len: int = 60) -> str:
    s = (text or "").lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = s.strip("-") or "story"
    return s[:max_len].rstrip("-")


def _atomic_write(p: Path, content: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    try:
        tmp.replace(p)
    except OSError:
        # Windows-mount FS may reject replace; fall back to direct write.
        p.write_text(content, encoding="utf-8")
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def _yaml_block(data: dict) -> str:
    """Return a YAML frontmatter block (---\\n...\\n---)."""
    body = yaml.safe_dump(data, sort_keys=False, allow_unicode=True).strip()
    return f"---\n{body}\n---\n"


# ---------------------------------------------------------------------------
# Writers
# ---------------------------------------------------------------------------
def _write_master_resume(k: Kernel, payload: dict, source_path: str) -> Path:
    contact = payload.get("contact") or {}
    summary = (payload.get("summary") or "").strip()
    core_expertise = payload.get("core_expertise") or []
    work_history = payload.get("work_history") or []
    education = payload.get("education") or []
    certifications = payload.get("certifications") or []

    fm = {
        "type": "master_resume",
        "schema_version": 1,
        "name": contact.get("name") or "",
        "imported_from": source_path,
        "imported_at": _dt.datetime.utcnow().isoformat() + "Z",
        "tags": ["resume", "master"],
    }
    out: list[str] = [_yaml_block(fm)]

    name_line = contact.get("name") or "Your Name"
    parts: list[str] = []
    if contact.get("location"): parts.append(contact["location"])
    if contact.get("phone"):    parts.append(contact["phone"])
    if contact.get("email"):    parts.append(contact["email"])
    if contact.get("linkedin"): parts.append(contact["linkedin"])
    if contact.get("website"):  parts.append(contact["website"])
    out.append(f"# {name_line}\n")
    if parts:
        out.append(" | ".join(parts) + "\n")

    if summary:
        out.append("\n## Summary\n\n" + summary + "\n")

    if core_expertise:
        out.append("\n## Core Expertise\n")
        for item in core_expertise:
            out.append(f"- {item}")
        out.append("")

    if work_history:
        out.append("\n## Experience\n")
        for role in work_history:
            company = role.get("company", "")
            title = role.get("title", "")
            loc = role.get("location") or ""
            start = role.get("start") or ""
            end = role.get("end") or ""
            header = f"### {title} — {company}"
            sub_parts = [x for x in (loc, f"{start} – {end}".strip(" –")) if x]
            out.append(header)
            if sub_parts:
                out.append("*" + " · ".join(sub_parts) + "*")
            out.append("")
            for b in role.get("bullets", []) or []:
                out.append(f"- {b}")
            out.append("")

    if education:
        out.append("\n## Education\n")
        for ed in education:
            line = f"- **{ed.get('credential', '')}** — {ed.get('institution', '')}"
            if ed.get("year"):
                line += f" ({ed['year']})"
            out.append(line)
        out.append("")

    if certifications:
        out.append("\n## Certifications\n")
        for c in certifications:
            out.append(f"- {c}")
        out.append("")

    target = k.vault_dir() / "200-Profile" / "Master_Resume.md"
    _atomic_write(target, "\n".join(out).rstrip() + "\n")
    return target


def _write_skills_master(k: Kernel, payload: dict) -> Path:
    skills = payload.get("skills") or {}
    hard = skills.get("hard_skills") or []
    soft = skills.get("soft_skills") or []
    tools = skills.get("tools") or []
    domains = skills.get("domains") or []
    certs = payload.get("certifications") or []

    fm = {
        "type": "skills_master",
        "schema_version": 1,
        "imported_at": _dt.datetime.utcnow().isoformat() + "Z",
        "tags": ["skills", "master"],
    }
    out: list[str] = [_yaml_block(fm), "# Skills Master\n"]

    def section(title: str, items: list[str]) -> None:
        if not items:
            return
        out.append(f"\n## {title}\n")
        for it in items:
            out.append(f"- {it}")
        out.append("")

    section("Hard Skills", hard)
    section("Tools & Platforms", tools)
    section("Domains", domains)
    section("Soft Skills", soft)
    section("Certifications", certs)

    target = k.vault_dir() / "200-Profile" / "Skills_Master.md"
    _atomic_write(target, "\n".join(out).rstrip() + "\n")
    return target


def _write_story_seeds(k: Kernel, payload: dict) -> list[Path]:
    seeds = payload.get("story_seeds") or []
    written: list[Path] = []
    stories_dir = k.vault_dir() / "200-Profile" / "stories"
    stories_dir.mkdir(parents=True, exist_ok=True)
    for seed in seeds:
        title = (seed.get("title") or "").strip()
        if not title:
            continue
        slug = _slugify(title)
        path = stories_dir / f"{slug}.md"
        if path.is_file():
            # Don't clobber user-edited stories — append a timestamped suffix.
            ts = _dt.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
            path = stories_dir / f"{slug}-{ts}.md"
        fm = {
            "type": "story_seed",
            "schema_version": 1,
            "tags": ["story", "seed"] + list(seed.get("tags") or []),
            "imported_at": _dt.datetime.utcnow().isoformat() + "Z",
        }
        body = [
            _yaml_block(fm),
            f"# {title}\n",
            "## Context\n",
            (seed.get("context") or "").strip() + "\n",
            "## Situation\n_(elaborate)_\n",
            "## Task\n_(elaborate)_\n",
            "## Action\n_(elaborate)_\n",
            "## Result\n_(elaborate, prefer metrics)_\n",
        ]
        _atomic_write(path, "\n".join(body))
        written.append(path)
    return written


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------
def run_import(*, resume_path: str, skip_llm: bool = False,
               overwrite: bool = True) -> ImportResult:
    k: Kernel = load_kernel(mint_run=True)
    log = get_logger(k, "runs")
    msgs: list[str] = []
    total_cost = 0.0
    log.info("import.start", run_id=k.run_id, path=resume_path, skip_llm=skip_llm)

    # ----- Step 0: read-resume -------------------------------------------
    rd_res, _env0 = run_script(
        k, script="read_resume",
        payload={"path": resume_path},
        skill_name="read-resume", step=0, agent="import",
    )
    if not rd_res.get("success"):
        return ImportResult(
            success=False, run_id=k.run_id, source_path=resume_path,
            messages=[rd_res.get("message", "read-resume failed")] + (rd_res.get("warnings") or []),
        )
    rd_data = rd_res.get("data") or {}
    resume_text = rd_data.get("text") or ""
    fmt = rd_data.get("format")
    abs_source = rd_data.get("source_path") or resume_path
    msgs.extend(rd_res.get("warnings") or [])
    msgs.append(f"read {fmt}: {len(resume_text)} chars from {abs_source}")

    # Existing-file overwrite gate
    target_master = k.vault_dir() / "200-Profile" / "Master_Resume.md"
    target_skills = k.vault_dir() / "200-Profile" / "Skills_Master.md"
    if not overwrite and (target_master.is_file() or target_skills.is_file()):
        return ImportResult(
            success=False, run_id=k.run_id, source_path=abs_source,
            messages=msgs + [
                "Refusing to overwrite existing 200-Profile/Master_Resume.md "
                "or Skills_Master.md. Pass --overwrite to replace."
            ],
        )

    # ----- Step 1: normalize-resume (LLM tier1) ---------------------------
    payload: dict = {}
    if skip_llm:
        msgs.append("normalize-resume: skipped (skip_llm=True). "
                    "Profile files NOT written; raw text only.")
        log.info("import.skip_llm", run_id=k.run_id)
        return ImportResult(
            success=True, run_id=k.run_id, source_path=abs_source,
            messages=msgs, cost_usd=0.0,
        )
    nr_res = run_skill(
        k, skill_name="normalize-resume", step=1, agent="import",
        inputs={
            "user_name": k.user.name or "",
            "source_path": abs_source,
            "resume_text": resume_text,
        },
    )
    total_cost += float(nr_res.get("cost_usd", 0.0))
    msgs.extend(nr_res.get("warnings") or [])
    if not nr_res.get("success"):
        msgs.append(f"normalize-resume error: {nr_res.get('message')}")
        return ImportResult(
            success=False, run_id=k.run_id, source_path=abs_source,
            messages=msgs, cost_usd=round(total_cost, 6),
        )
    payload = (nr_res.get("data") or {}).get("payload") or {}
    if not isinstance(payload, dict) or not payload:
        msgs.append("normalize-resume returned empty/invalid payload — "
                    "profile files NOT written.")
        return ImportResult(
            success=False, run_id=k.run_id, source_path=abs_source,
            messages=msgs, cost_usd=round(total_cost, 6),
        )

    # ----- Step 2: write-profile (deterministic, inline) ------------------
    mr_path = _write_master_resume(k, payload, abs_source)
    sm_path = _write_skills_master(k, payload)
    story_paths = _write_story_seeds(k, payload)

    log.info(
        "import.done", run_id=k.run_id,
        master=str(mr_path), skills=str(sm_path),
        n_stories=len(story_paths),
        cost_usd=round(total_cost, 6),
    )
    return ImportResult(
        success=True, run_id=k.run_id, source_path=abs_source,
        master_resume_path=str(mr_path),
        skills_master_path=str(sm_path),
        story_paths=[str(p) for p in story_paths],
        messages=msgs, cost_usd=round(total_cost, 6),
    )
