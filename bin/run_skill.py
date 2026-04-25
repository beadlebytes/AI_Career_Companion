#!/usr/bin/env python3
"""bin/run_skill.py — generic SKILL.md launcher.

Reads skills/<name>/SKILL.md, builds a ModelCall, dispatches to the right
adapter, validates the response (optional JSON Schema), and persists a state
envelope under .runs/<run_id>/.

Stdin JSON params:
  skill_name   (required)  e.g. "jd-keywords"
  run_id       (required)  the caller's run id
  step         (required)  integer step number (00-99)
  inputs       (optional)  dict whose keys substitute into {{placeholders}}
  agent        (optional)  agent that invoked this skill (for envelope.agent)
  override_tier (optional) force-route to a specific tier (mostly for tests)

SKILL.md frontmatter contract:
  ---
  name: jd-keywords           # must match skill_name
  description: <one-liner>
  tier: tier1                 # tier1 | tier2 | none (none → script-only)
  output_format: json         # json | text
  output_schema: schema.json  # optional, relative to skills/<name>/
  max_tokens: 2048            # optional override of tier default
  temperature: 0.0            # optional override
  ---
  # SYSTEM
  <system prompt>

  # USER
  <user prompt with {{placeholders}}>

If `# SYSTEM` / `# USER` headings are absent, the whole body is the user prompt.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402


_SECTION_RE = re.compile(r"^#\s*(SYSTEM|USER)\s*$", re.IGNORECASE | re.MULTILINE)
_PLACEHOLDER_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_\.]+)\s*\}\}")


def _split_system_user(body: str) -> tuple[str, str]:
    """Split a SKILL.md body into (system, user). If no headings, all → user."""
    matches = list(_SECTION_RE.finditer(body))
    if not matches:
        return "", body.strip()
    sections = {}
    for i, m in enumerate(matches):
        label = m.group(1).upper()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        sections[label] = body[start:end].strip()
    return sections.get("SYSTEM", ""), sections.get("USER", "")


def _flatten(d: dict, prefix: str = "") -> dict:
    """Flatten nested dicts into dotted keys for placeholder substitution."""
    out = {}
    for k, v in d.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out.update(_flatten(v, key))
        else:
            out[key] = v
    return out


def _render(template: str, inputs: dict) -> tuple[str, list[str]]:
    """Substitute {{key}} placeholders. Return (rendered, missing_keys)."""
    flat = _flatten(inputs)
    missing: list[str] = []

    def repl(m):
        key = m.group(1)
        if key in flat:
            v = flat[key]
            return v if isinstance(v, str) else json.dumps(v)
        missing.append(key)
        return m.group(0)

    rendered = _PLACEHOLDER_RE.sub(repl, template)
    return rendered, missing


def _parse_skill(skill_path: Path) -> tuple[dict, str, str]:
    """Return (frontmatter, system_prompt, user_prompt)."""
    from runtime.state import read_frontmatter
    if not skill_path.is_file():
        raise ValueError(f"SKILL.md not found at {skill_path}")
    fm, body = read_frontmatter(skill_path)
    if not fm:
        raise ValueError(f"SKILL.md at {skill_path} has no frontmatter block.")
    system, user = _split_system_user(body)
    return fm, system, user


def _validate_json(payload, schema_path: Path) -> list[str]:
    """Return list of validation errors (empty if valid or jsonschema absent)."""
    try:
        import jsonschema
    except ImportError:
        return []
    if not schema_path.is_file():
        return [f"declared output_schema not found: {schema_path}"]
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        jsonschema.validate(instance=payload, schema=schema)
        return []
    except jsonschema.ValidationError as e:
        return [f"schema violation: {e.message} (path: {list(e.absolute_path)})"]
    except Exception as e:
        return [f"schema-check failed: {type(e).__name__}: {e}"]


def main(params: dict) -> ScriptResult:
    from runtime.kernel import load_kernel
    from runtime.state import StateEnvelope, write_step
    from runtime.adapters import get_adapter, AdapterError, ModelCall

    # ---- 1. validate params -------------------------------------------------
    skill_name = params.get("skill_name")
    run_id     = params.get("run_id")
    step       = params.get("step")
    if not skill_name:
        return ScriptResult(success=False, message="missing param: skill_name")
    if not run_id:
        return ScriptResult(success=False, message="missing param: run_id")
    if step is None:
        return ScriptResult(success=False, message="missing param: step")
    inputs = params.get("inputs") or {}
    agent  = params.get("agent")

    k = load_kernel()

    # ---- 2. locate + parse skill -------------------------------------------
    skill_dir = k.root / "skills" / skill_name
    skill_md  = skill_dir / "SKILL.md"
    fm, system_prompt, user_template = _parse_skill(skill_md)

    if fm.get("name") and fm["name"] != skill_name:
        return ScriptResult(
            success=False,
            message=f"frontmatter name {fm['name']!r} != skill_name {skill_name!r}",
        )

    declared_tier = fm.get("tier", "tier1")
    binding_tier  = k.skills.tier_for(skill_name)
    # Frontmatter is the source of truth; skills.yaml binding is a sanity check.
    tier = declared_tier
    output_format = fm.get("output_format", "text")
    schema_rel    = fm.get("output_schema")

    # ---- 3. render placeholders --------------------------------------------
    user_prompt, missing = _render(user_template, inputs)
    warnings = []
    if missing:
        warnings.append(
            f"unfilled placeholders: {sorted(set(missing))} — left literal in prompt"
        )

    # ---- 4. resolve adapter -------------------------------------------------
    if tier == "none":
        return ScriptResult(
            success=False,
            message=f"skill {skill_name!r} declared tier 'none' — no LLM call to make",
        )
    adapter = get_adapter(k, skill_name)
    if adapter is None:
        return ScriptResult(
            success=False,
            message=f"adapter resolution returned None for tier {tier!r}",
        )

    tier_settings = k.models.tier_settings(tier) or {}
    max_tokens = int(fm.get("max_tokens", tier_settings.get("max_tokens", 2048)))
    temperature = float(fm.get("temperature", tier_settings.get("temperature", 0.0)))
    response_format = fm.get(
        "response_format",
        "json" if output_format == "json" else tier_settings.get("response_format_default", "text"),
    )

    call = ModelCall(
        system=system_prompt,
        user=user_prompt,
        max_tokens=max_tokens,
        temperature=temperature,
        response_format=response_format,
        metadata={"skill": skill_name, "run_id": run_id, "step": step},
    )

    # ---- 5. dispatch --------------------------------------------------------
    started = time.time()
    env = StateEnvelope(
        run_id=run_id,
        step=int(step),
        skill=skill_name,
        agent=agent,
        schema=f"skill/{skill_name}/v1",
        status="running",
        tier=tier,
        model=adapter.model_id,
        inputs=inputs,
    )

    try:
        resp = adapter.call(call)
    except AdapterError as e:
        env.status = "error"
        env.errors.append(f"AdapterError: {e}")
        env.duration_ms = int((time.time() - started) * 1000)
        write_step(k.runs_dir(), env)
        return ScriptResult(success=False, message=str(e), data={"step_envelope": env.to_dict()})

    # ---- 6. parse + validate output ----------------------------------------
    parsed: object = resp.text
    parse_warnings: list[str] = []
    schema_errors: list[str] = []

    if output_format == "json":
        try:
            parsed = json.loads(resp.text)
        except json.JSONDecodeError as e:
            parse_warnings.append(f"json-parse-failed: {e.msg} at line {e.lineno}")
            parsed = {"_raw": resp.text}
        if schema_rel and isinstance(parsed, (dict, list)):
            schema_errors = _validate_json(parsed, skill_dir / schema_rel)

    # ---- 7. write envelope --------------------------------------------------
    env.status = "ok" if not schema_errors else "warn"
    env.cost_usd = float(resp.cost_usd)
    env.payload = {
        "output_format": output_format,
        "model_response": parsed,
        "tokens": {"input": resp.input_tokens, "output": resp.output_tokens},
        "finish_reason": resp.finish_reason,
    }
    env.warnings = warnings + parse_warnings + schema_errors
    env.duration_ms = int((time.time() - started) * 1000)
    out_path = write_step(k.runs_dir(), env)

    msg = f"{skill_name} ran via {adapter.name}/{adapter.model_id} (${resp.cost_usd:.4f})"
    if schema_errors:
        msg += f" — schema warnings: {len(schema_errors)}"

    return ScriptResult(
        success=True,
        message=msg,
        output_path=str(out_path),
        cost_usd=float(resp.cost_usd),
        warnings=env.warnings,
        data={
            "skill": skill_name,
            "tier": tier,
            "model": adapter.model_id,
            "payload": parsed,
            "tokens": {"input": resp.input_tokens, "output": resp.output_tokens},
            "step_envelope_path": str(out_path),
        },
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
