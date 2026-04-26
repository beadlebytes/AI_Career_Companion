#!/usr/bin/env python3
"""bin/ats_keyword_score.py — Deterministic keyword-overlap ATS scorer.

Pure Python. No LLM. The Tier-0 baseline that the evaluate agent runs first;
the LLM-backed `ats-score` skill is only invoked when this script's verdict
is BORDERLINE or FAIL (saves ~60 % of ATS tokens — see blueprint §10).

Input (stdin JSON):
  {
    "resume_path":         "vault/300-Applications/<slug>/resume-tailored.md",
    "job_analysis_path":   "vault/300-Applications/<slug>/Job_Analysis.md",   # optional
    "jd_keywords":         { ...jd-keywords output... },                       # optional override
    "weights":             { "must_haves": 3, "hard_skills": 2, ... },        # optional override
    "pass_score":          85,    # optional override
    "borderline_score":    60     # optional override
  }

If `jd_keywords` is omitted, the script reads them from `job_analysis_path`'s
frontmatter (where `intake` writes them under `jd_keywords:`).

Output (ScriptResult.data):
  {
    "score":              0-100 (weighted overlap),
    "verdict":            "PASS" | "BORDERLINE" | "FAIL",
    "matched":            { "must_haves": [...], ..., "all": [...] },
    "missing":            { "must_haves": [...], ..., "all": [...] },
    "missing_high_prio":  [...],     # must_haves + certifications that didn't match
    "weights_used":       { ... },
    "totals":             { "matched_weight": float, "total_weight": float },
    "resume_token_count": int,
    "jd_keyword_count":   int,
  }
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402

# ---------------------------------------------------------------------------
# Tunables (overrideable per-call via stdin params)
# ---------------------------------------------------------------------------
DEFAULT_WEIGHTS: dict[str, float] = {
    "must_haves":        3.0,
    "certifications":    2.5,
    "hard_skills":       2.0,
    "tools":             2.0,
    "nice_to_haves":     1.0,
    "domain_keywords":   1.0,
    # `seniority_signals` and `soft_skills` intentionally NOT scored —
    # ATSes weight them weakly and false matches inflate the score.
}

DEFAULT_PASS = 85
DEFAULT_BORDERLINE = 60

# Light stopword list for token comparison (lowercased).
_STOPWORDS = frozenset({
    "a", "an", "the", "and", "or", "of", "in", "on", "at", "to", "for", "with",
    "by", "from", "as", "is", "be", "been", "being", "are", "was", "were",
    "this", "that", "these", "those", "it", "its", "we", "you", "your", "our",
    "i", "ll", "ve", "re", "s", "t", "d", "m", "etc",
})

_FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-/]*")


# ---------------------------------------------------------------------------
# Tokenization + matching
# ---------------------------------------------------------------------------
def _strip_frontmatter(md: str) -> str:
    return _FM_RE.sub("", md, count=1)


def _normalize(text: str) -> str:
    """Aggressive normalization for substring/keyword matching."""
    s = text.lower()
    # Treat punctuation that splits multi-word keywords as spaces, but keep
    # in-word characters (+, #, ., -, /) so "C++", "Node.js", "AZ-104" survive.
    s = re.sub(r"[^a-z0-9+#./\- ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _TOKEN_RE.findall(text) if t.lower() not in _STOPWORDS}


def _keyword_matches(kw: str, normalized_resume: str, resume_tokens: set[str]) -> bool:
    """Match a JD keyword against the resume.

    Strategy (in order, return on first hit):
      1. Exact substring of the *normalized* phrase. Catches "active directory",
         "entra id", "5+ years identity engineering" etc.
      2. All non-stopword tokens of the keyword present in resume_tokens.
         Catches "Active Directory" when the resume says "directory ... active".
      3. Bigram tokens. "Entra ID" -> needs both "entra" and "id" present.
    """
    norm_kw = _normalize(kw)
    if not norm_kw:
        return False
    if norm_kw in normalized_resume:
        return True
    kw_tokens = [t for t in _TOKEN_RE.findall(norm_kw) if t.lower() not in _STOPWORDS]
    if not kw_tokens:
        return False
    if all(t.lower() in resume_tokens for t in kw_tokens):
        return True
    return False


# ---------------------------------------------------------------------------
# JD keyword extraction
# ---------------------------------------------------------------------------
def _read_frontmatter(p: Path) -> dict:
    try:
        import yaml
    except ImportError:
        return {}
    text = p.read_text(encoding="utf-8")
    m = _FM_RE.match(text)
    if not m:
        return {}
    try:
        return yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        return {}


def _gather_categories(jd_keywords: dict) -> dict[str, list[str]]:
    """Extract the categories we score, defaulting empty if missing."""
    out: dict[str, list[str]] = {}
    for cat in DEFAULT_WEIGHTS:
        vals = jd_keywords.get(cat) or []
        if isinstance(vals, list):
            # Dedupe (case-insensitive) but preserve original casing for reporting.
            seen: dict[str, str] = {}
            for v in vals:
                if isinstance(v, str) and v.strip():
                    key = v.strip().lower()
                    if key not in seen:
                        seen[key] = v.strip()
            out[cat] = list(seen.values())
        else:
            out[cat] = []
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(params: dict) -> ScriptResult:
    resume_rel = params.get("resume_path")
    if not resume_rel:
        return ScriptResult(success=False, message="resume_path is required")
    resume_p = Path(resume_rel)
    if not resume_p.is_file():
        return ScriptResult(success=False, message=f"resume not found: {resume_p}")

    jd_keywords = params.get("jd_keywords")
    job_analysis_rel = params.get("job_analysis_path")
    if not jd_keywords and job_analysis_rel:
        ja_p = Path(job_analysis_rel)
        if not ja_p.is_file():
            return ScriptResult(success=False,
                                message=f"job_analysis not found: {ja_p}")
        ja_fm = _read_frontmatter(ja_p)
        jd_keywords = ja_fm.get("jd_keywords") or {}
    if not jd_keywords:
        return ScriptResult(
            success=False,
            message="jd_keywords missing — pass them inline or supply "
                    "job_analysis_path with jd_keywords frontmatter.",
        )

    weights = {**DEFAULT_WEIGHTS, **(params.get("weights") or {})}
    pass_score = float(params.get("pass_score", DEFAULT_PASS))
    borderline_score = float(params.get("borderline_score", DEFAULT_BORDERLINE))

    # ---- prepare resume corpus ------------------------------------------------
    resume_md = resume_rel and resume_p.read_text(encoding="utf-8") or ""
    resume_body = _strip_frontmatter(resume_md)
    norm_resume = _normalize(resume_body)
    resume_tokens = _tokens(resume_body)

    # ---- score each category --------------------------------------------------
    categories = _gather_categories(jd_keywords)
    matched: dict[str, list[str]] = {}
    missing: dict[str, list[str]] = {}
    matched_weight = 0.0
    total_weight = 0.0

    for cat, kws in categories.items():
        w = float(weights.get(cat, 0.0))
        cat_matched: list[str] = []
        cat_missing: list[str] = []
        for kw in kws:
            if _keyword_matches(kw, norm_resume, resume_tokens):
                cat_matched.append(kw)
                matched_weight += w
            else:
                cat_missing.append(kw)
            total_weight += w
        matched[cat] = cat_matched
        missing[cat] = cat_missing

    # All-keyword convenience lists.
    all_matched = sorted({kw for v in matched.values() for kw in v}, key=str.lower)
    all_missing = sorted({kw for v in missing.values() for kw in v}, key=str.lower)
    missing_high_prio = sorted(
        set(missing.get("must_haves", [])) | set(missing.get("certifications", [])),
        key=str.lower,
    )

    score = (matched_weight / total_weight * 100.0) if total_weight else 0.0
    score = round(score, 1)

    if score >= pass_score:
        verdict = "PASS"
    elif score >= borderline_score:
        verdict = "BORDERLINE"
    else:
        verdict = "FAIL"

    warnings: list[str] = []
    if not total_weight:
        warnings.append("no scorable keywords in jd_keywords — "
                        "score is degenerate (0/0).")
    if missing_high_prio:
        warnings.append(
            f"{len(missing_high_prio)} high-priority keyword(s) missing: "
            f"{', '.join(missing_high_prio[:5])}"
            + (" …" if len(missing_high_prio) > 5 else "")
        )

    summary_msg = (
        f"ATS keyword overlap: {score}/100 ({verdict}) — "
        f"{len(all_matched)}/{len(all_matched) + len(all_missing)} keywords matched"
    )

    return ScriptResult(
        success=True,
        message=summary_msg,
        warnings=warnings,
        data={
            "score": score,
            "verdict": verdict,
            "thresholds": {"pass": pass_score, "borderline": borderline_score},
            "matched": {**matched, "all": all_matched},
            "missing": {**missing, "all": all_missing},
            "missing_high_prio": missing_high_prio,
            "weights_used": weights,
            "totals": {
                "matched_weight": round(matched_weight, 3),
                "total_weight":   round(total_weight, 3),
            },
            "resume_token_count": len(resume_tokens),
            "jd_keyword_count": sum(len(v) for v in categories.values()),
        },
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
