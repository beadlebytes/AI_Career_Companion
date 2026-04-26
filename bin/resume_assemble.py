#!/usr/bin/env python3
"""bin/resume_assemble.py — Stitch a tailored resume from master + tailoring outputs.

Inputs (stdin JSON):
  master_resume_path  str     vault/200-Profile/Master_Resume.md
  output_path         str     where to write resume-tailored.md (absolute)
  bullet_map          dict    { "<bullet_id>": "<rewritten text>" }
                              ids correspond to the {role_index}.{bullet_index}
                              numbering this script emits when it extracts.
  drop_ids            list    bullet ids to OMIT from the tailored resume
                              (typically those scored < threshold by bullet-rank)
  summary             str     (optional) replacement for the Summary section
  company             str     (used in frontmatter for traceability)
  role                str     (used in frontmatter)
  job_analysis_path   str     (used in frontmatter)
  injected_keywords   list    (optional) all JD keywords woven in (reporting only)

Outputs:
  data:
    output_path     str
    bullets_kept    int
    bullets_dropped int
    bullets_rewrit  int
    summary_replaced bool
"""
from __future__ import annotations

import datetime as _dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402

import yaml


# ---------------------------------------------------------------------------
# Master_Resume.md parser — splits into (frontmatter, header, sections)
# ---------------------------------------------------------------------------
_FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


def _split_frontmatter(text: str) -> tuple[dict, str]:
    m = _FM_RE.match(text)
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        fm = {}
    return fm, text[m.end():]


def _parse_resume(text: str) -> dict:
    """Lightweight section parser. Recognizes:
       # Title          (top header / name)
       ## Section       (Summary, Core Expertise, Experience, Education, Certifications)
       ### Role line    (inside Experience: '### Title — Company')
       *...*            (italic sub-line under role: location/dates)
       - bullet         (bullet under role)
    Returns: {title, contact_line, summary, core_expertise, roles[], education[], certs[]}
    """
    fm, body = _split_frontmatter(text)
    lines = body.splitlines()

    title = ""
    contact_line = ""
    summary_lines: list[str] = []
    core: list[str] = []
    roles: list[dict] = []
    education: list[str] = []
    certs: list[str] = []

    section = None       # "summary" | "core" | "experience" | "education" | "certs"
    cur_role: dict | None = None
    i = 0

    while i < len(lines):
        ln = lines[i].rstrip()
        s = ln.strip()

        # Title — first H1
        if not title and s.startswith("# ") and not s.startswith("## "):
            title = s[2:].strip()
            # Next non-empty non-heading line is the contact line.
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and not lines[j].strip().startswith("#"):
                contact_line = lines[j].strip()
                i = j + 1
                continue

        # Section headers (## Foo)
        if s.startswith("## "):
            label = s[3:].strip().lower()
            cur_role = None
            if   label.startswith("summary"):                   section = "summary"
            elif label.startswith("core ") or label == "core expertise": section = "core"
            elif label.startswith("experience") or label.startswith("work history"): section = "experience"
            elif label.startswith("education"):                 section = "education"
            elif label.startswith("certif"):                    section = "certs"
            else:                                               section = None
            i += 1
            continue

        # Role headers inside experience (### Title — Company)
        if section == "experience" and s.startswith("### "):
            cur_role = {
                "header_line": ln,           # full original line (preserved)
                "subtitle_line": "",         # *...* italic line if present
                "bullets": [],               # list of original bullet strings (without leading "- ")
            }
            roles.append(cur_role)
            # Look ahead for a single italic subtitle line
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                nxt = lines[j].strip()
                if nxt.startswith("*") and nxt.endswith("*") and len(nxt) > 2:
                    cur_role["subtitle_line"] = lines[j]
                    i = j + 1
                    continue
            i += 1
            continue

        # Bullets
        if s.startswith("- "):
            txt = s[2:].strip()
            if section == "core":
                core.append(txt)
            elif section == "experience" and cur_role is not None:
                cur_role["bullets"].append(txt)
            elif section == "education":
                education.append(txt)
            elif section == "certs":
                certs.append(txt)
            i += 1
            continue

        # Summary prose
        if section == "summary" and s:
            summary_lines.append(s)
            i += 1
            continue

        i += 1

    return {
        "frontmatter": fm,
        "title": title,
        "contact_line": contact_line,
        "summary": "\n\n".join(summary_lines).strip(),
        "core_expertise": core,
        "roles": roles,
        "education": education,
        "certifications": certs,
    }


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------
def _assemble(resume: dict, *, bullet_map: dict[str, str], drop_ids: set[str],
              summary: str | None) -> tuple[str, dict]:
    parts: list[str] = []
    bullets_kept = 0
    bullets_dropped = 0
    bullets_rewrit = 0

    if resume["title"]:
        parts.append(f"# {resume['title']}\n")
    if resume["contact_line"]:
        parts.append(resume["contact_line"] + "\n")

    # Summary
    final_summary = (summary or "").strip() or resume["summary"]
    if final_summary:
        parts.append("\n## Summary\n")
        parts.append(final_summary + "\n")

    # Core expertise (preserved as-is)
    if resume["core_expertise"]:
        parts.append("\n## Core Expertise\n")
        for c in resume["core_expertise"]:
            parts.append(f"- {c}")
        parts.append("")

    # Experience — apply rewrites/drops keyed by "<role_index>.<bullet_index>"
    if resume["roles"]:
        parts.append("\n## Experience\n")
        for ri, role in enumerate(resume["roles"]):
            kept_bullets: list[str] = []
            for bi, original in enumerate(role["bullets"]):
                bid = f"{ri}.{bi}"
                if bid in drop_ids:
                    bullets_dropped += 1
                    continue
                if bid in bullet_map and bullet_map[bid].strip():
                    kept_bullets.append(bullet_map[bid].strip())
                    bullets_rewrit += 1
                else:
                    kept_bullets.append(original)
                bullets_kept += 1
            if not kept_bullets:
                # Skip the entire role if all its bullets were dropped — avoids
                # leaving a dangling header with no content.
                continue
            parts.append(role["header_line"])
            if role["subtitle_line"]:
                parts.append(role["subtitle_line"])
            parts.append("")
            for b in kept_bullets:
                parts.append(f"- {b}")
            parts.append("")

    # Education / certs preserved
    if resume["education"]:
        parts.append("\n## Education\n")
        for e in resume["education"]:
            parts.append(f"- {e}")
        parts.append("")

    if resume["certifications"]:
        parts.append("\n## Certifications\n")
        for c in resume["certifications"]:
            parts.append(f"- {c}")
        parts.append("")

    return "\n".join(parts).rstrip() + "\n", {
        "bullets_kept": bullets_kept,
        "bullets_dropped": bullets_dropped,
        "bullets_rewrit": bullets_rewrit,
        "summary_replaced": bool(summary and summary.strip()),
    }


def _yaml_block(d: dict) -> str:
    return f"---\n{yaml.safe_dump(d, sort_keys=False, allow_unicode=True).strip()}\n---\n"


def main(params: dict) -> ScriptResult:
    master = (params or {}).get("master_resume_path")
    output = (params or {}).get("output_path")
    if not master or not output:
        return ScriptResult(success=False, message="missing master_resume_path or output_path")
    master_p = Path(master)
    if not master_p.is_file():
        return ScriptResult(success=False, message=f"master not found: {master_p}")

    bullet_map  = (params.get("bullet_map") or {})
    drop_ids    = set(params.get("drop_ids") or [])
    summary     = params.get("summary")
    company     = params.get("company") or ""
    role        = params.get("role") or ""
    ja_path     = params.get("job_analysis_path") or ""
    injected    = list(params.get("injected_keywords") or [])

    text = master_p.read_text(encoding="utf-8")
    resume = _parse_resume(text)

    body, stats = _assemble(resume, bullet_map=bullet_map,
                            drop_ids=drop_ids, summary=summary)

    fm = {
        "type": "tailored_resume",
        "schema_version": 1,
        "company": company,
        "role": role,
        "tailored_at": _dt.datetime.utcnow().isoformat() + "Z",
        "source_master": str(master_p),
        "job_analysis_path": ja_path,
        "bullets_kept": stats["bullets_kept"],
        "bullets_dropped": stats["bullets_dropped"],
        "bullets_rewritten": stats["bullets_rewrit"],
        "summary_replaced": stats["summary_replaced"],
        "injected_keywords": injected,
        "tags": ["resume", "tailored"],
    }
    final = _yaml_block(fm) + body

    out_p = Path(output)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_p.with_suffix(out_p.suffix + ".tmp")
    tmp.write_text(final, encoding="utf-8")
    try:
        tmp.replace(out_p)
    except OSError:
        out_p.write_text(final, encoding="utf-8")
        try: tmp.unlink(missing_ok=True)
        except OSError: pass

    return ScriptResult(
        success=True,
        message=f"tailored resume written ({stats['bullets_kept']} kept, "
                f"{stats['bullets_rewrit']} rewritten, {stats['bullets_dropped']} dropped)",
        output_path=str(out_p),
        data={
            "output_path": str(out_p),
            **stats,
        },
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
