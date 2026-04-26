#!/usr/bin/env python3
"""bin/parse_jd.py — Deterministic JD metadata extraction.

Pure-Python; no LLM. The "good enough" structured pass that gets us to
folder-init without paying for tokens. The Tier-1 jd-keywords skill runs
afterward to fill in nuance.

Input (stdin JSON):
  { "jd_text": "...", "source": "LinkedIn", "url": "https://..." }

Output: standard ScriptResult, with `data` containing:
  { company, role, company_slug, location, remote, salary_listed,
    contact_person, source, url, line_count, char_count, jd_text }
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# Allow running as `python bin/parse_jd.py`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script, slugify  # noqa: E402


# ---------------------------------------------------------------------------
# Heuristics — ordered from "high signal" to "guess".
# ---------------------------------------------------------------------------
_COMPANY_RE = [
    re.compile(r"(?im)^\s*(?:Company|Employer)\s*[:\-]\s*(.+)$"),
    re.compile(r"(?im)^\s*About\s+([A-Z][\w&.\- ]{2,60})\s*$"),
    re.compile(r"(?im)^([A-Z][\w&.\- ]{2,60})\s+is hiring"),
    re.compile(r"(?im)\bat\s+([A-Z][\w&.\-]{1,40}(?:\s+[A-Z][\w&.\-]{1,40}){0,3})\b"),
]

_ROLE_RE = [
    re.compile(r"(?im)^\s*(?:Job Title|Role|Position)\s*[:\-]\s*(.+)$"),
    re.compile(r"(?im)^#+\s*(.+?)\s*(?:at|@|—|-)\s*[A-Z]"),
    re.compile(r"(?im)^([A-Z][A-Za-z0-9 /\-]{4,80})\s*$"),
]

_LOCATION_RE = [
    re.compile(r"(?im)^\s*Location\s*[:\-]\s*(.+)$"),
    re.compile(r"(?i)\b((?:Remote|Hybrid|Onsite)(?:\s*-\s*[\w, ]+)?)"),
    re.compile(r"(?i)\b([A-Z][a-z]+,\s*[A-Z]{2})\b"),
]

_SALARY_RE = [
    re.compile(r"\$\s*(\d{2,3})[,]?(\d{3})\s*(?:-|to|—|–)\s*\$?\s*(\d{2,3})[,]?(\d{3})"),
    re.compile(r"(\d{2,3})[kK]\s*-\s*(\d{2,3})[kK]"),
]

_REMOTE_RE = re.compile(r"(?i)\b(remote|fully remote|work from home|wfh)\b")
_HYBRID_RE = re.compile(r"(?i)\b(hybrid)\b")


def _first_match(text: str, patterns) -> str | None:
    for p in patterns:
        m = p.search(text)
        if m:
            # last group with content
            groups = [g for g in m.groups() if g]
            if groups:
                return groups[-1].strip(" \t.-—–")
    return None


def _extract_salary(text: str) -> str | None:
    for p in _SALARY_RE:
        m = p.search(text)
        if not m: continue
        if "k" in m.group(0).lower() and "$" not in m.group(0):
            lo = int(m.group(1)) * 1000
            hi = int(m.group(2)) * 1000
        else:
            lo = int(m.group(1) + m.group(2))
            hi = int(m.group(3) + m.group(4))
        return f"${lo:,} - ${hi:,}"
    return None


def _classify_remote(text: str) -> bool | None:
    if _REMOTE_RE.search(text): return True
    if _HYBRID_RE.search(text): return False
    return None


def parse(params: dict) -> ScriptResult:
    text = (params.get("jd_text") or "").strip()
    if not text:
        return ScriptResult(success=False, message="jd_text is required")

    company  = _first_match(text, _COMPANY_RE) or "Unknown"
    role     = _first_match(text, _ROLE_RE)    or "Unknown Role"
    location = _first_match(text, _LOCATION_RE) or ""
    remote   = _classify_remote(text)
    salary   = _extract_salary(text)

    # Trim noise from heuristic captures
    role = re.sub(r"\s+", " ", role)[:80]
    company = re.sub(r"\s+", " ", company)[:60]

    data = {
        "company": company,
        "role": role,
        "company_slug": slugify(f"{company} {role}"),
        "location": location,
        "remote": remote,
        "salary_listed": salary,
        "contact_person": None,
        "source": params.get("source", "Unknown"),
        "url": params.get("url"),
        "line_count": text.count("\n") + 1,
        "char_count": len(text),
        "jd_text": text,
    }

    warnings: list[str] = []
    if company == "Unknown":     warnings.append("could not extract company — prompt user")
    if role == "Unknown Role":   warnings.append("could not extract role — prompt user")
    if not location:             warnings.append("no location detected")

    return ScriptResult(
        success=True,
        message=f"Parsed JD for {company} / {role}",
        data=data,
        warnings=warnings,
    )


if __name__ == "__main__":
    sys.exit(run_script(parse))
