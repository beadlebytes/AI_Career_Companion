"""Smoke tests for runtime.kernel — config loading + path resolution."""
from __future__ import annotations

from pathlib import Path

from runtime.kernel import load_kernel


def test_kernel_loads_and_paths_resolve():
    k = load_kernel()
    assert k.app.name
    assert k.app.version
    assert k.vault_dir().is_absolute()
    assert k.runs_dir().is_absolute()
    assert k.applications_dir().is_absolute()


def test_run_id_minting_unique():
    a = load_kernel().mint_run_id()
    b = load_kernel().mint_run_id()
    assert a != b
    assert a.startswith("run-")


def test_skill_tier_resolves_for_known_skills():
    k = load_kernel()
    assert k.skills.tier_for("parse-jd") == "none"
    assert k.skills.tier_for("jd-keywords") == "tier1"
    assert k.skills.tier_for("cover-letter") == "tier2"


def test_resolve_model_returns_none_for_deterministic_skills():
    k = load_kernel()
    assert k.resolve_model("parse-jd") is None


def test_resolve_model_picks_default_for_llm_skills():
    k = load_kernel()
    m = k.resolve_model("jd-keywords")
    assert m is not None
    assert m["tier"] == "tier1"
    assert m["spec"]["model_id"]
