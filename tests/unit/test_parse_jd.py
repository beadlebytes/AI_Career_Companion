"""Smoke tests for bin/parse_jd.py — the deterministic JD pre-pass.

Run with: pytest -q tests/unit/test_parse_jd.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "bin" / "parse_jd.py"
FIX = ROOT / "tests" / "fixtures" / "jds"


def _run(payload: dict) -> dict:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload), text=True, capture_output=True,
    )
    assert proc.returncode in (0, 1), proc.stderr
    return json.loads(proc.stdout.strip())


def test_extracts_company_role_from_canonical_fixture():
    jd = (FIX / "sample_identity_engineer.txt").read_text(encoding="utf-8")
    out = _run({"jd_text": jd, "source": "LinkedIn"})
    assert out["success"], out["message"]
    d = out["data"]
    assert "Acme Federal Credit Union" in d["company"]
    assert d["company_slug"].startswith("acme")
    assert "Identity Engineer" in d["role"]
    assert d["salary_listed"] is not None
    assert "$130,000" in d["salary_listed"]


def test_remote_classification_hybrid():
    jd = (FIX / "sample_identity_engineer.txt").read_text(encoding="utf-8")
    out = _run({"jd_text": jd})
    # Hybrid is detected; we treat hybrid as remote=False per parse_jd heuristics.
    assert out["data"]["remote"] is False


def test_underpaid_jd_still_parses_but_salary_low():
    jd = (FIX / "sample_underpaid.txt").read_text(encoding="utf-8")
    out = _run({"jd_text": jd})
    assert out["success"]
    assert out["data"]["salary_listed"] is not None
    assert "$70,000" in out["data"]["salary_listed"]


def test_empty_jd_fails_gracefully():
    out = _run({"jd_text": "  "})
    assert out["success"] is False
    assert "required" in out["message"].lower()
